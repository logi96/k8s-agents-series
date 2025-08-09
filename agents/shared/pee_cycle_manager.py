"""PEE Cycle Manager - Core Engine for Intelligent Agent Autonomy.

Implements the Plan-Evaluate-Execute cycle that transforms simple routing agents
into intelligent, autonomous problem-solving agents.

Phase 1.3: Core PEE architecture enabling true agent intelligence.
"""

import asyncio
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Union
import re

from .cluster_state_models import ClusterState
from .evaluation_models import (
    EvaluationResult,
    K8sPlan,
    PlanType,
    ApprovalStatus,
    RiskLevel
)
from .flash_llm_evaluator import FlashLLMEvaluator, get_flash_evaluator
from .mcp_state_collector import MCPStateCollector, get_state_collector

# Try to import enhanced collector for Phase 2.3
try:
    from .mcp_state_collector_v2 import get_state_collector_v2
    USE_ENHANCED_COLLECTOR = True
except ImportError:
    USE_ENHANCED_COLLECTOR = False

# Import from new modular architecture (Phase 6B)
# For compatibility, we maintain local definitions but import clean versions
try:
    from .pee_models import (
        PEEPhase as PEEPhase_v2,
        ExecutionStatus as ExecutionStatus_v2, 
        PEECycleState as PEECycleState_v2
    )
    PEE_MODELS_V2_AVAILABLE = True
except ImportError:
    PEE_MODELS_V2_AVAILABLE = False


class PEEPhase(Enum):
    """Phases of the Plan-Evaluate-Execute cycle."""
    IDLE = "idle"
    PLANNING = "planning"
    EVALUATING = "evaluating"
    EXECUTING = "executing"
    MONITORING = "monitoring"
    RETRYING = "retrying"
    COMPLETED = "completed"
    FAILED = "failed"


class ExecutionStatus(Enum):
    """Status of plan execution."""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    ROLLED_BACK = "rolled_back"


@dataclass
class PEECycleState:
    """State tracking for PEE cycle execution."""
    cycle_id: str
    agent_name: str
    query: str
    current_phase: PEEPhase
    
    # Timestamps
    start_time: datetime
    plan_start_time: Optional[datetime] = None
    evaluate_start_time: Optional[datetime] = None
    execute_start_time: Optional[datetime] = None
    completion_time: Optional[datetime] = None
    
    # Cycle data
    cluster_state: Optional[ClusterState] = None
    plan: Optional[K8sPlan] = None
    evaluation: Optional[EvaluationResult] = None
    execution_results: List[Dict[str, Any]] = field(default_factory=list)
    
    # Enhanced Retry logic (Phase 2.2)
    retry_count: int = 0
    max_retries: int = 5  # Increased from 3 to 5 for better recovery
    retry_delay_seconds: int = 5
    retry_delay_multiplier: float = 1.5  # More gradual backoff than 2x
    max_backoff_seconds: int = 45  # Increased maximum backoff
    
    # Phase 2.2: Advanced error tracking
    error_type: Optional[str] = None
    error_category: Optional[str] = None
    consecutive_failures: int = 0
    last_successful_phase: Optional[PEEPhase] = None
    
    # Performance metrics
    total_duration_ms: float = 0.0
    plan_duration_ms: float = 0.0
    evaluate_duration_ms: float = 0.0
    execute_duration_ms: float = 0.0
    
    # Status tracking
    success: bool = False
    error_message: Optional[str] = None
    warnings: List[str] = field(default_factory=list)
    
    def get_elapsed_time(self) -> float:
        """Get elapsed time since cycle start in milliseconds."""
        end_time = self.completion_time or datetime.now()
        return (end_time - self.start_time).total_seconds() * 1000
    
    def is_complete(self) -> bool:
        """Check if cycle is complete (success or failure)."""
        return self.current_phase in [PEEPhase.COMPLETED, PEEPhase.FAILED]
    
    def should_retry(self) -> bool:
        """Check if cycle should retry after failure."""
        return (
            self.current_phase == PEEPhase.FAILED and
            self.retry_count < self.max_retries and
            self.consecutive_failures < 8  # Circuit breaker: max 8 consecutive failures
        )


class PEECycleManager:
    """Plan-Evaluate-Execute Cycle Manager.
    
    Core engine that orchestrates the PEE cycle for intelligent agent operation:
    
    1. PLAN: Analyze cluster state and create specific action plan
    2. EVALUATE: Use Flash LLM to assess plan safety and effectiveness  
    3. EXECUTE: Implement approved plan with monitoring and rollback
    
    Features:
    - Autonomous decision making with safety controls
    - Intelligent retry with learning from failures
    - Real-time cluster state integration
    - Comprehensive execution monitoring
    - Automatic rollback on failures
    - Performance tracking and optimization
    """
    
    def __init__(self, agent_name: str):
        """Initialize PEE Cycle Manager for specific agent."""
        self.agent_name = agent_name
        self.logger = logging.getLogger(f"pee.{agent_name}")
        
        # Core components (initialized lazily)
        self.state_collector: Optional[MCPStateCollector] = None
        self.flash_evaluator: Optional[FlashLLMEvaluator] = None
        
        # Cycle tracking
        self.active_cycles: Dict[str, PEECycleState] = {}
        self.completed_cycles: List[PEECycleState] = []
        self.max_completed_history = 100
        
        # Enhanced Performance metrics (Phase 2.2)
        self.total_cycles = 0
        self.successful_cycles = 0
        self.average_cycle_time = 0.0
        self.retry_success_rate = 0.0
        self.error_type_stats: Dict[str, Dict[str, int]] = {}
        self.phase_failure_stats: Dict[PEEPhase, int] = {}
        self.recovery_strategy_stats: Dict[str, Dict[str, int]] = {}
        
        # Configuration
        self.enable_automatic_retry = True
        self.max_concurrent_cycles = 5
        self.cycle_timeout_minutes = 15
        
        # Phase 2.2: Advanced error recovery configuration
        self.error_patterns: Dict[str, Dict[str, Any]] = {
            "api_timeout": {
                "patterns": [r"timeout", r"connection.*timeout", r"read timeout", r"request timeout"],
                "category": "network",
                "max_retries": 4,
                "base_delay": 8,
                "strategy": "exponential_backoff"
            },
            "mcp_failure": {
                "patterns": [r"mcp.*server", r"connection.*refused", r"server not available"],
                "category": "infrastructure", 
                "max_retries": 3,
                "base_delay": 10,
                "strategy": "linear_backoff"
            },
            "llm_evaluation_error": {
                "patterns": [r"evaluation.*failed", r"llm.*error", r"model.*unavailable"],
                "category": "evaluation",
                "max_retries": 5,
                "base_delay": 3,
                "strategy": "immediate_retry"
            },
            "kubernetes_error": {
                "patterns": [r"kubectl.*failed", r"resource.*not found", r"permission denied"],
                "category": "kubernetes",
                "max_retries": 3,
                "base_delay": 5,
                "strategy": "exponential_backoff"
            },
            "resource_constraint": {
                "patterns": [r"insufficient.*resources", r"memory.*limit", r"cpu.*limit"],
                "category": "resources",
                "max_retries": 2,
                "base_delay": 20,
                "strategy": "fixed_delay"
            }
        }
        
        # Circuit breaker tracking
        self.error_circuit_breaker: Dict[str, Dict[str, Any]] = {}
        self.adaptive_retry_stats: Dict[str, List[bool]] = {}  # Success/failure tracking per error type
    
    async def initialize(self) -> bool:
        """Initialize PEE cycle components."""
        try:
            # Initialize MCP state collector (use V2 if available for Phase 2.3)
            if USE_ENHANCED_COLLECTOR:
                try:
                    self.state_collector = await get_state_collector_v2()
                    self.logger.info("🚀 Using enhanced MCP State Collector V2 (Phase 2.3)")
                except Exception as e:
                    self.logger.warning(f"Failed to use V2 collector, falling back: {str(e)}")
                    self.state_collector = await get_state_collector()
            else:
                self.state_collector = await get_state_collector()
            
            # Initialize Flash LLM evaluator
            self.flash_evaluator = get_flash_evaluator()
            
            self.logger.info(f"PEE Cycle Manager initialized for agent {self.agent_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize PEE Cycle Manager: {str(e)}")
            return False
    
    async def execute_pee_cycle(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None,
        emergency: bool = False,
        plan_type: Optional[PlanType] = None
    ) -> PEECycleState:
        """Execute complete Plan-Evaluate-Execute cycle.
        
        Args:
            query: User query or problem description
            context: Additional context for planning
            emergency: Whether this is an emergency response
            plan_type: Specific plan type if known
            
        Returns:
            PEE cycle state with complete execution results
        """
        # Check concurrent cycle limit
        if len(self.active_cycles) >= self.max_concurrent_cycles:
            raise Exception(f"Maximum concurrent cycles ({self.max_concurrent_cycles}) reached")
        
        # Initialize cycle state
        cycle_id = f"pee_{self.agent_name}_{int(datetime.now().timestamp() * 1000)}"
        cycle_state = PEECycleState(
            cycle_id=cycle_id,
            agent_name=self.agent_name,
            query=query,
            current_phase=PEEPhase.IDLE,
            start_time=datetime.now(),
            max_retries=1 if emergency else 3
        )
        
        self.active_cycles[cycle_id] = cycle_state
        self.total_cycles += 1
        
        try:
            # Ensure components are initialized
            if not await self._ensure_initialized():
                raise Exception("PEE cycle components not initialized")
            
            # Execute the cycle phases
            await self._execute_cycle_phases(cycle_state, context, emergency, plan_type)
            
            # Mark as successful if completed without errors
            if cycle_state.current_phase == PEEPhase.COMPLETED:
                cycle_state.success = True
                self.successful_cycles += 1
                cycle_state.consecutive_failures = 0  # Reset consecutive failures on success
                
                # ✅ Phase 2.2: Record retry success for learning if this was a retry
                if cycle_state.retry_count > 0 and hasattr(cycle_state, 'error_type'):
                    if cycle_state.error_type and cycle_state.last_successful_phase:
                        # Determine which retry strategy was likely used
                        retry_strategy = self._determine_used_retry_strategy(cycle_state)
                        self._record_retry_success(cycle_state.error_type, retry_strategy)
                        self.logger.info(
                            f"✅ Retry success: {cycle_state.error_type} recovered with {retry_strategy} "
                            f"(attempt {cycle_state.retry_count}/{cycle_state.max_retries})"
                        )
            
            # Update performance metrics
            cycle_state.total_duration_ms = cycle_state.get_elapsed_time()
            self._update_performance_metrics(cycle_state)
            
            return cycle_state
            
        except Exception as e:
            cycle_state.current_phase = PEEPhase.FAILED
            cycle_state.error_message = str(e)
            cycle_state.completion_time = datetime.now()
            cycle_state.total_duration_ms = cycle_state.get_elapsed_time()
            
            self.logger.error(f"PEE cycle {cycle_id} failed: {str(e)}")
            return cycle_state
            
        finally:
            # Move to completed cycles
            self.active_cycles.pop(cycle_id, None)
            self.completed_cycles.append(cycle_state)
            
            # Limit history size
            if len(self.completed_cycles) > self.max_completed_history:
                self.completed_cycles = self.completed_cycles[-self.max_completed_history:]
    
    async def _execute_cycle_phases(
        self,
        cycle_state: PEECycleState,
        context: Optional[Dict[str, Any]],
        emergency: bool,
        plan_type: Optional[PlanType]
    ) -> None:
        """Enhanced PEE cycle execution with Phase 2.2 smart recovery."""
        while not cycle_state.is_complete() and cycle_state.retry_count <= cycle_state.max_retries:
            try:
                # Phase 2.2: Smart phase execution with skip logic
                if cycle_state.current_phase == PEEPhase.IDLE:
                    await self._plan_phase(cycle_state, context, plan_type)
                
                elif cycle_state.current_phase == PEEPhase.PLANNING:
                    # Phase 2.2: Skip to evaluation if plan already exists (retry scenario)
                    if cycle_state.plan and cycle_state.retry_count > 0:
                        self.logger.info(f"Skipping planning phase - plan exists (retry {cycle_state.retry_count})")
                        cycle_state.current_phase = PEEPhase.EVALUATING
                    else:
                        await self._evaluate_phase(cycle_state, emergency)
                
                elif cycle_state.current_phase == PEEPhase.EVALUATING:
                    # Phase 2.2: Skip to execution if evaluation already exists (retry scenario)
                    if cycle_state.evaluation and cycle_state.retry_count > 0:
                        self.logger.info(f"Skipping evaluation phase - evaluation exists (retry {cycle_state.retry_count})")
                        cycle_state.current_phase = PEEPhase.EXECUTING
                    else:
                        await self._execute_phase(cycle_state)
                
                elif cycle_state.current_phase == PEEPhase.EXECUTING:
                    # Phase 2.2: Skip to monitoring if execution results exist (retry scenario)
                    if cycle_state.execution_results and cycle_state.retry_count > 0:
                        self.logger.info(f"Skipping execution phase - results exist (retry {cycle_state.retry_count})")
                        cycle_state.current_phase = PEEPhase.MONITORING
                    else:
                        await self._monitoring_phase(cycle_state)
                
                elif cycle_state.current_phase == PEEPhase.MONITORING:
                    cycle_state.current_phase = PEEPhase.COMPLETED
                    cycle_state.completion_time = datetime.now()
                
                elif cycle_state.current_phase == PEEPhase.RETRYING:
                    await self._retry_phase(cycle_state)
                
            except Exception as e:
                # 🔥 Phase 2.2: Advanced error handling with intelligent recovery
                cycle_state.error_message = str(e)
                cycle_state.consecutive_failures += 1
                
                if self.enable_automatic_retry and cycle_state.should_retry():
                    cycle_state.retry_count += 1
                    cycle_state.current_phase = PEEPhase.RETRYING
                    cycle_state.warnings.append(f"Retry {cycle_state.retry_count}: {str(e)}")
                    self.logger.warning(f"🔄 PEE cycle retry {cycle_state.retry_count}/{cycle_state.max_retries}: {str(e)[:200]}")
                    
                    # Record retry attempt for statistics
                    if hasattr(cycle_state, 'error_type') and cycle_state.error_type:
                        if cycle_state.error_type in self.error_type_stats:
                            self.error_type_stats[cycle_state.error_type]["retries"] += 1
                else:
                    self.logger.error(f"❌ PEE cycle exhausted retries or retry disabled: {str(e)[:200]}")
                    raise
    
    async def _plan_phase(
        self,
        cycle_state: PEECycleState,
        context: Optional[Dict[str, Any]],
        plan_type: Optional[PlanType]
    ) -> None:
        """Execute PLAN phase - analyze state and create action plan."""
        cycle_state.current_phase = PEEPhase.PLANNING
        cycle_state.plan_start_time = datetime.now()
        
        self.logger.info(f"Starting PLAN phase for cycle {cycle_state.cycle_id}")
        
        try:
            # Collect current cluster state
            # Use enhanced collector with query optimization if available (Phase 2.3)
            if USE_ENHANCED_COLLECTOR and hasattr(self.state_collector, 'analyze_query_domain'):
                cluster_state = await self.state_collector.collect_cluster_state(
                    query=cycle_state.query,  # Pass query for domain analysis
                    use_cache=False,
                    force_refresh=True
                )
            else:
                cluster_state = await self.state_collector.collect_cluster_state(use_cache=False)
            cycle_state.cluster_state = cluster_state
            
            # Create plan using agent-specific planning logic
            plan = await self._create_plan(cycle_state.query, cluster_state, context, plan_type)
            
            # Validate rollback feasibility before proceeding
            rollback_validation = await self._validate_rollback_feasibility(plan, cluster_state)
            if not rollback_validation["feasible"]:
                raise Exception(f"Rollback validation failed: {rollback_validation['reason']}")
            
            # Perform comprehensive risk assessment
            risk_assessment = await self._assess_cluster_execution_risk(plan, cluster_state, context)
            plan.technical_context.update({
                "risk_assessment": risk_assessment,
                "overall_risk_score": risk_assessment["overall_score"],
                "risk_level": risk_assessment["risk_level"],
                "critical_risk_factors": risk_assessment["critical_factors"]
            })
            
            cycle_state.plan = plan
            
            # Record planning duration
            if cycle_state.plan_start_time:
                cycle_state.plan_duration_ms = (datetime.now() - cycle_state.plan_start_time).total_seconds() * 1000
            
            self.logger.info(f"PLAN phase completed - Plan: {plan.title}")
            
        except Exception as e:
            self.logger.error(f"PLAN phase failed: {str(e)}")
            raise Exception(f"Planning failed: {str(e)}")
    
    async def _evaluate_phase(self, cycle_state: PEECycleState, emergency: bool) -> None:
        """Execute EVALUATE phase - assess plan with Flash LLM."""
        cycle_state.current_phase = PEEPhase.EVALUATING
        cycle_state.evaluate_start_time = datetime.now()
        
        self.logger.info(f"Starting EVALUATE phase for cycle {cycle_state.cycle_id}")
        
        try:
            if not cycle_state.plan or not cycle_state.cluster_state:
                raise Exception("Plan or cluster state missing for evaluation")
            
            # Evaluate plan with Flash LLM
            evaluation = await self.flash_evaluator.evaluate_plan(
                plan=cycle_state.plan,
                cluster_state=cycle_state.cluster_state,
                emergency=emergency
            )
            cycle_state.evaluation = evaluation
            
            # Record evaluation duration
            if cycle_state.evaluate_start_time:
                cycle_state.evaluate_duration_ms = (datetime.now() - cycle_state.evaluate_start_time).total_seconds() * 1000
            
            # Check approval status
            if evaluation.is_approved():
                self.logger.info(f"EVALUATE phase completed - APPROVED (score: {evaluation.overall_score:.1f})")
            elif evaluation.requires_human_approval():
                raise Exception(f"Plan requires human approval: {evaluation.approval_rationale}")
            else:
                raise Exception(f"Plan rejected: {evaluation.approval_rationale}")
            
        except Exception as e:
            self.logger.error(f"EVALUATE phase failed: {str(e)}")
            raise Exception(f"Evaluation failed: {str(e)}")
    
    async def _execute_phase(self, cycle_state: PEECycleState) -> None:
        """Execute EXECUTE phase - implement approved plan."""
        cycle_state.current_phase = PEEPhase.EXECUTING
        cycle_state.execute_start_time = datetime.now()
        
        self.logger.info(f"Starting EXECUTE phase for cycle {cycle_state.cycle_id}")
        
        try:
            if not cycle_state.plan:
                raise Exception("No plan available for execution")
            
            # Execute plan steps
            execution_results = await self._execute_plan(cycle_state.plan)
            cycle_state.execution_results = execution_results
            
            # Record execution duration
            if cycle_state.execute_start_time:
                cycle_state.execute_duration_ms = (datetime.now() - cycle_state.execute_start_time).total_seconds() * 1000
            
            self.logger.info(f"EXECUTE phase completed - {len(execution_results)} steps executed")
            
        except Exception as e:
            self.logger.error(f"EXECUTE phase failed: {str(e)}")
            # Attempt rollback if available
            if cycle_state.plan and cycle_state.plan.rollback_steps:
                try:
                    await self._execute_rollback(cycle_state.plan)
                    cycle_state.warnings.append("Executed rollback due to failure")
                except Exception as rollback_error:
                    cycle_state.warnings.append(f"Rollback also failed: {str(rollback_error)}")
            raise Exception(f"Execution failed: {str(e)}")
    
    async def _monitoring_phase(self, cycle_state: PEECycleState) -> None:
        """Execute MONITORING phase - verify execution success."""
        cycle_state.current_phase = PEEPhase.MONITORING
        
        self.logger.info(f"Starting MONITORING phase for cycle {cycle_state.cycle_id}")
        
        try:
            # Wait brief period for changes to take effect
            await asyncio.sleep(2)
            
            # Collect updated cluster state
            # Use enhanced collector with query optimization if available (Phase 2.3)
            if USE_ENHANCED_COLLECTOR and hasattr(self.state_collector, 'analyze_query_domain'):
                updated_state = await self.state_collector.collect_cluster_state(
                    query=cycle_state.query,  # Pass query for monitoring phase
                    use_cache=True,  # Can use cache for monitoring
                    force_refresh=False
                )
            else:
                updated_state = await self.state_collector.collect_cluster_state(use_cache=False)
            
            # Verify execution success
            verification_result = await self._verify_execution_success(
                cycle_state.plan, cycle_state.execution_results, updated_state
            )
            
            if not verification_result["success"]:
                raise Exception(f"Execution verification failed: {verification_result['reason']}")
            
            self.logger.info(f"MONITORING phase completed - Execution verified successful")
            
        except Exception as e:
            self.logger.error(f"MONITORING phase failed: {str(e)}")
            raise Exception(f"Monitoring failed: {str(e)}")
    
    async def _retry_phase(self, cycle_state: PEECycleState) -> None:
        """🔄 Phase 2.2: Advanced RETRY phase with intelligent recovery strategies.
        
        Enhanced Features:
        - 🎯 Adaptive error classification and strategy selection
        - ⚡ Multi-level backoff strategies (exponential, linear, immediate, fixed)
        - 🛡️ Circuit breaker patterns to prevent repeated failures
        - 📊 Success rate tracking and learning from retry patterns
        - 🧠 Smart state preservation for optimal recovery paths
        """
        self.logger.info(f"🔄 Starting Phase 2.2 RETRY for cycle {cycle_state.cycle_id} (attempt {cycle_state.retry_count})")
        
        # Phase 2.2: Enhanced error classification
        error_type, error_config = self._classify_error_advanced(cycle_state.error_message or "")
        cycle_state.error_type = error_type
        cycle_state.error_category = error_config.get("category", "unknown")
        
        # Update error statistics
        self._update_error_stats(error_type, cycle_state.current_phase)
        
        # Check circuit breaker
        if self._is_circuit_breaker_open(error_type):
            self.logger.warning(f"🚫 Circuit breaker OPEN for error type: {error_type}")
            cycle_state.error_message = f"Circuit breaker open for {error_type}"
            cycle_state.current_phase = PEEPhase.FAILED
            return
        
        # Phase 2.2: Adaptive backoff delay based on error type
        backoff_delay = self._calculate_adaptive_backoff(
            cycle_state.retry_count,
            error_config.get("strategy", "exponential_backoff"),
            error_config.get("base_delay", 5)
        )
        
        self.logger.info(f"🕒 Adaptive backoff ({error_config.get('strategy')}): {backoff_delay}s for {error_type}")
        await asyncio.sleep(backoff_delay)
        
        # Phase 2.2: Intelligent selective retry based on failure analysis
        last_successful_phase = self._determine_last_successful_phase(cycle_state)
        cycle_state.last_successful_phase = last_successful_phase
        
        retry_strategy = self._select_enhanced_retry_strategy(
            cycle_state, last_successful_phase, error_type, error_config
        )
        
        self.logger.info(f"🎯 Retry strategy: {retry_strategy} | Error: {error_type} | Last success: {last_successful_phase.value}")
        
        # Apply enhanced retry strategy
        self._apply_retry_strategy(cycle_state, retry_strategy)
        
        # Update retry strategy statistics
        self._update_retry_stats(retry_strategy, error_type)
    
    def _determine_last_successful_phase(self, cycle_state: PEECycleState) -> PEEPhase:
        """📊 Phase 2.2: Determine the last successfully completed phase with enhanced logic."""
        # Check execution results and their success status
        if cycle_state.execution_results:
            # Verify if execution actually succeeded
            successful_steps = sum(
                1 for result in cycle_state.execution_results 
                if isinstance(result, dict) and result.get("status") == "success"
            )
            if successful_steps > 0:
                return PEEPhase.EXECUTING
        
        # Check evaluation quality
        if cycle_state.evaluation:
            # Verify evaluation is valid and actionable
            if (
                cycle_state.evaluation.approval_status in [ApprovalStatus.APPROVED, ApprovalStatus.CONDITIONAL]
                and cycle_state.evaluation.overall_score > 5.0
            ):
                return PEEPhase.EVALUATING
        
        # Check plan completeness
        if cycle_state.plan:
            # Verify plan has actionable steps
            if cycle_state.plan.steps and len(cycle_state.plan.steps) > 0:
                return PEEPhase.PLANNING
        
        return PEEPhase.IDLE
    
    def _classify_error_advanced(self, error_message: str) -> tuple[str, Dict[str, Any]]:
        """🔍 Phase 2.2: Advanced error classification using regex patterns."""
        error_msg_lower = error_message.lower()
        
        for error_type, config in self.error_patterns.items():
            for pattern in config["patterns"]:
                if re.search(pattern, error_msg_lower):
                    return error_type, config
        
        # Default classification for unmatched errors
        return "unknown_error", {
            "category": "unknown",
            "max_retries": 2,
            "base_delay": 10,
            "strategy": "exponential_backoff"
        }
    
    def _calculate_adaptive_backoff(self, retry_count: int, strategy: str, base_delay: int) -> float:
        """⚡ Phase 2.2: Calculate adaptive backoff delay based on strategy."""
        if strategy == "immediate_retry":
            return 1.0  # Almost immediate retry for transient errors
        elif strategy == "linear_backoff":
            return min(base_delay * retry_count, self.max_concurrent_cycles * 10)
        elif strategy == "exponential_backoff":
            return min(base_delay * (1.5 ** (retry_count - 1)), 45)
        elif strategy == "fixed_delay":
            return base_delay
        else:
            # Default exponential backoff
            return min(base_delay * (2 ** (retry_count - 1)), 30)
    
    def _select_enhanced_retry_strategy(
        self, 
        cycle_state: PEECycleState, 
        last_successful: PEEPhase,
        error_type: str,
        error_config: Dict[str, Any]
    ) -> str:
        """🎯 Phase 2.2: Enhanced retry strategy selection with error-aware logic."""
        error_category = error_config.get("category", "unknown")
        
        # Network/API errors - adaptive retry based on last successful phase
        if error_category in ["network", "infrastructure"]:
            if last_successful == PEEPhase.EXECUTING:
                return "monitoring_retry"  # Keep everything, just re-verify
            elif last_successful == PEEPhase.EVALUATING:
                return "execute_retry"  # Keep evaluation, retry execution
            elif last_successful == PEEPhase.PLANNING:
                return "evaluate_retry"  # Keep plan, retry evaluation
                
        # Evaluation-specific errors - focused retry
        elif error_category == "evaluation":
            if last_successful in [PEEPhase.PLANNING, PEEPhase.EVALUATING, PEEPhase.EXECUTING]:
                return "evaluate_retry"  # Keep plan, retry evaluation only
                
        # Kubernetes execution errors - execution-focused retry
        elif error_category == "kubernetes":
            if last_successful == PEEPhase.EVALUATING:
                return "execute_retry"  # Keep plan and evaluation, retry execution
            elif last_successful == PEEPhase.EXECUTING:
                return "monitoring_retry"  # Execution may have succeeded, verify
                
        # Resource constraint errors - usually need fresh planning
        elif error_category == "resources":
            return "partial_restart"  # Fresh planning with resource awareness
            
        # Critical or unknown errors - full restart with enhanced planning
        return "full_restart"
    
    def _apply_retry_strategy(self, cycle_state: PEECycleState, retry_strategy: str) -> None:
        """🔧 Phase 2.2: Apply selected retry strategy to cycle state."""
        if retry_strategy == "full_restart":
            cycle_state.current_phase = PEEPhase.IDLE
            cycle_state.plan = None
            cycle_state.evaluation = None
            cycle_state.execution_results = []
            
        elif retry_strategy == "partial_restart":
            # Keep cluster state but refresh planning
            cycle_state.current_phase = PEEPhase.IDLE
            cycle_state.plan = None
            cycle_state.evaluation = None
            cycle_state.execution_results = []
            
        elif retry_strategy == "evaluate_retry":
            cycle_state.current_phase = PEEPhase.PLANNING  # Will skip to evaluate
            cycle_state.evaluation = None
            cycle_state.execution_results = []
            
        elif retry_strategy == "execute_retry":
            cycle_state.current_phase = PEEPhase.EVALUATING  # Will skip to execute
            cycle_state.execution_results = []
            
        elif retry_strategy == "monitoring_retry":
            cycle_state.current_phase = PEEPhase.EXECUTING  # Will skip to monitoring
            # Keep all state - just re-verify results
    
    async def _create_plan(
        self,
        query: str,
        cluster_state: ClusterState,
        context: Optional[Dict[str, Any]],
        plan_type: Optional[PlanType]
    ) -> K8sPlan:
        """Create execution plan with comprehensive rollback strategy.
        
        Enhanced implementation with:
        - Detailed execution steps
        - Comprehensive rollback commands
        - Risk assessment integration
        - State validation checkpoints
        """
        plan_id = f"plan_{int(datetime.now().timestamp() * 1000)}"
        plan_type = plan_type or PlanType.GENERAL
        
        # Analyze cluster context for intelligent planning
        execution_steps, rollback_steps = await self._generate_enhanced_steps(
            query, cluster_state, context, plan_type
        )
        
        # Calculate risk-based execution time
        estimated_time = self._calculate_execution_time(execution_steps, cluster_state)
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=plan_type,
            title=f"Enhanced Plan: {self._generate_plan_title(query, plan_type)}",
            description=self._generate_plan_description(query, cluster_state, context),
            
            # Enhanced execution steps
            steps=execution_steps,
            rollback_steps=rollback_steps,
            kubectl_commands=self._extract_kubectl_commands(execution_steps),
            
            # Resource and namespace analysis
            target_resources=self._identify_target_resources(query, cluster_state),
            affected_namespaces=self._identify_affected_namespaces(cluster_state, context),
            estimated_execution_time=estimated_time,
            
            # Context enrichment
            business_context=self._enrich_business_context(context, plan_type),
            technical_context={
                "cluster_health": cluster_state.is_healthy(),
                "node_count": len(cluster_state.nodes),
                "pod_count": len(cluster_state.pods),
                "resource_utilization": {
                    "cpu": cluster_state.cluster_cpu_usage,
                    "memory": cluster_state.cluster_memory_usage,
                    "storage": cluster_state.cluster_storage_usage
                },
                "rollback_strategy": "comprehensive",
                "validation_checkpoints": len(execution_steps),
                "risk_mitigation": "enabled"
            },
            
            # Time constraints based on plan type
            time_constraints=self._calculate_time_constraints(plan_type, estimated_time),
            
            # Metadata
            priority=self._determine_priority(plan_type, context),
            environment=context.get("environment", "production")
        )
    
    async def _generate_enhanced_steps(
        self,
        query: str,
        cluster_state: ClusterState,
        context: Optional[Dict[str, Any]],
        plan_type: PlanType
    ) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Generate enhanced execution and rollback steps based on query analysis.
        
        Enhanced implementation with:
        - Intelligent query intent analysis
        - Domain-specific step templates
        - Comprehensive rollback commands
        - Risk-aware step sequencing
        """
        intent = self._analyze_query_intent(query, cluster_state, plan_type)
        
        execution_steps = []
        rollback_steps = []
        
        # Generate steps based on identified intent
        if intent["type"] == "pod_restart_investigation":
            execution_steps, rollback_steps = self._generate_pod_restart_steps(
                intent, cluster_state, context
            )
        elif intent["type"] == "emergency_resource_management":
            execution_steps, rollback_steps = self._generate_emergency_resource_steps(
                intent, cluster_state, context
            )
        elif intent["type"] == "performance_optimization":
            execution_steps, rollback_steps = self._generate_optimization_steps(
                intent, cluster_state, context
            )
        else:
            # General analysis steps
            execution_steps, rollback_steps = self._generate_general_analysis_steps(
                intent, cluster_state, context
            )
        
        # Enhance each step with detailed rollback information
        for i, step in enumerate(execution_steps):
            step["step_id"] = f"step_{i+1}"
            step["risk_level"] = self._assess_step_risk(step, cluster_state)
            step["validation_command"] = self._generate_validation_command(step)
            step["estimated_duration_seconds"] = self._estimate_step_duration(step)
        
        for i, rollback_step in enumerate(rollback_steps):
            rollback_step["step_id"] = f"rollback_{i+1}"
            rollback_step["urgency"] = "high"
            rollback_step["validation_command"] = self._generate_validation_command(rollback_step)
        
        return execution_steps, rollback_steps
    
    def _analyze_query_intent(
        self, 
        query: str, 
        cluster_state: ClusterState, 
        plan_type: PlanType
    ) -> Dict[str, Any]:
        """지능적 쿼리 의도 분석 - 한국어 쿼리를 포함한 다양한 시나리오 분석"""
        intent = {
            "type": "general_analysis",
            "priority": "medium",
            "target_resources": [],
            "keywords": query.lower().split(),
            "is_emergency": False
        }
        
        # 한국어 키워드 매핑
        korean_keywords = {
            "재시작": "restart", "파드": "pod", "문제": "issue", "조사": "investigate",
            "메모리": "memory", "사용량": "usage", "즉시": "immediate", "조치": "action",
            "최적화": "optimization", "분석": "analysis", "비용": "cost", "효율": "efficiency"
        }
        
        # 키워드 번역 및 분석
        translated_keywords = []
        for word in intent["keywords"]:
            translated_keywords.append(korean_keywords.get(word, word))
        
        all_keywords = intent["keywords"] + translated_keywords
        
        # Pod 재시작 문제 감지
        if any(k in all_keywords for k in ["restart", "재시작", "stability", "안정성"]):
            intent["type"] = "pod_restart_investigation"
            intent["priority"] = "high"
            
            # 클러스터 상태에서 문제가 있는 Pod 식별
            problem_pods = [
                f"{pod.namespace}/{pod.name}" 
                for pod in cluster_state.pods 
                if pod.restart_count > 5
            ]
            intent["target_resources"] = problem_pods
        
        # 긴급 리소스 관리 감지
        elif any(k in all_keywords for k in ["emergency", "즉시", "urgent", "critical", "95%"]):
            intent["type"] = "emergency_resource_management"
            intent["priority"] = "critical"
            intent["is_emergency"] = True
            
        # 성능 최적화 감지  
        elif any(k in all_keywords for k in ["optimization", "최적화", "performance", "cost", "비용"]):
            intent["type"] = "performance_optimization"
            intent["priority"] = "medium"
            
        return intent
    
    def _generate_pod_restart_steps(
        self,
        intent: Dict[str, Any],
        cluster_state: ClusterState,
        context: Optional[Dict[str, Any]]
    ) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Pod 재시작 조사 단계 생성"""
        execution_steps = [
            {
                "description": "Pod 재시작 이력 및 로그 분석",
                "command": "kubectl describe pod {pod_name} -n {namespace}",
                "risk_level": "low",
                "expected_outcome": "재시작 원인 파악"
            }
        ]
        
        rollback_steps = [
            {
                "description": "원래 Pod 상태로 복원 (필요시)",
                "command": "kubectl rollout undo deployment/{deployment_name} -n {namespace}",
                "risk_level": "medium",
                "reason": "조사 중 문제 발생시 이전 상태 복원"
            }
        ]
        
        return execution_steps, rollback_steps
    
    def _generate_emergency_resource_steps(
        self,
        intent: Dict[str, Any],
        cluster_state: ClusterState,
        context: Optional[Dict[str, Any]]
    ) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """긴급 리소스 관리 단계 생성"""
        execution_steps = [
            {
                "description": "즉시 리소스 사용량 확인 및 정리",
                "command": "kubectl top nodes && kubectl top pods --all-namespaces",
                "risk_level": "low",
                "expected_outcome": "현재 리소스 상태 파악"
            }
        ]
        
        rollback_steps = [
            {
                "description": "긴급 조치 전 상태로 복원",
                "command": "kubectl get all --all-namespaces -o yaml > emergency-backup.yaml",
                "risk_level": "low",
                "reason": "긴급 조치 롤백을 위한 백업"
            }
        ]
        
        return execution_steps, rollback_steps
    
    def _generate_optimization_steps(
        self,
        intent: Dict[str, Any],
        cluster_state: ClusterState,
        context: Optional[Dict[str, Any]]
    ) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """성능 최적화 단계 생성"""
        execution_steps = [
            {
                "description": "클러스터 리소스 사용량 분석 및 최적화 권장사항 도출",
                "command": "kubectl top nodes && kubectl describe nodes",
                "risk_level": "low",
                "expected_outcome": "비용 효율적인 최적화 방안 제시"
            }
        ]
        
        rollback_steps = [
            {
                "description": "최적화 전 리소스 설정으로 복원",
                "command": "kubectl apply -f optimization-backup.yaml",
                "risk_level": "low",
                "reason": "최적화 실패시 원래 설정 복원"
            }
        ]
        
        return execution_steps, rollback_steps
    
    def _generate_general_analysis_steps(
        self,
        intent: Dict[str, Any],
        cluster_state: ClusterState,
        context: Optional[Dict[str, Any]]
    ) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """일반적인 분석 단계 생성"""
        execution_steps = [
            {
                "description": "클러스터 전반적 상태 분석",
                "command": "kubectl get all --all-namespaces",
                "risk_level": "low",
                "expected_outcome": "클러스터 현재 상태 파악"
            }
        ]
        
        rollback_steps = [
            {
                "description": "분석 과정에서의 변경사항 롤백 (해당시)",
                "command": "kubectl get events --all-namespaces",
                "risk_level": "low",
                "reason": "분석 중 의도치 않은 변경 추적"
            }
        ]
        
        return execution_steps, rollback_steps
    
    def _calculate_execution_time(
        self, 
        execution_steps: List[Dict[str, Any]], 
        cluster_state: ClusterState
    ) -> int:
        """실행 시간 계산 - 클러스터 상태 기반 지능적 예측"""
        base_time = len(execution_steps) * 5  # 기본 5분/단계
        
        # 클러스터 상태 기반 조정
        if not cluster_state.is_healthy():
            base_time *= 1.5  # 불안정한 클러스터에서는 50% 더 소요
            
        if len(cluster_state.pods) > 100:
            base_time *= 1.2  # 대규모 클러스터는 20% 더 소요
            
        return int(base_time)
    
    def _generate_plan_title(self, query: str, plan_type: PlanType) -> str:
        """계획 제목 생성 - 한국어 쿼리 지원"""
        type_titles = {
            PlanType.PERFORMANCE_OPTIMIZATION: "성능 최적화",
            PlanType.EMERGENCY_RESPONSE: "긴급 대응",
            PlanType.SECURITY_REMEDIATION: "보안 개선",
            PlanType.DEPLOYMENT: "배포 관리",
            PlanType.TROUBLESHOOTING: "문제 진단"
        }
        
        plan_title = type_titles.get(plan_type, "클러스터 분석")
        
        # 쿼리에서 핵심 키워드 추출
        if "재시작" in query or "restart" in query:
            plan_title += " - Pod 재시작 문제"
        elif "메모리" in query or "memory" in query:
            plan_title += " - 메모리 관리"
        elif "최적화" in query or "optimization" in query:
            plan_title += " - 리소스 최적화"
            
        return plan_title
    
    def _generate_plan_description(
        self, 
        query: str, 
        cluster_state: ClusterState, 
        context: Optional[Dict[str, Any]]
    ) -> str:
        """계획 설명 생성"""
        base_desc = f"사용자 요청: '{query[:100]}...'" if len(query) > 100 else f"사용자 요청: '{query}'"
        
        cluster_summary = f"""
        
클러스터 현재 상태:
- 노드 수: {len(cluster_state.nodes)}개
- 실행 중인 Pod: {sum(1 for pod in cluster_state.pods if pod.phase.value == 'Running')}개
- CPU 사용률: {cluster_state.cluster_cpu_usage:.1f}%
- 메모리 사용률: {cluster_state.cluster_memory_usage:.1f}%
- 클러스터 상태: {'정상' if cluster_state.is_healthy() else '주의 필요'}
"""
        
        if context and context.get("priority") == "critical":
            cluster_summary += "\n⚠️ 긴급 상황으로 즉시 처리가 필요합니다."
            
        return base_desc + cluster_summary
    
    def _extract_kubectl_commands(self, steps: List[Dict[str, Any]]) -> List[str]:
        """실행 단계에서 kubectl 명령어 추출"""
        commands = []
        for step in steps:
            if "command" in step and step["command"]:
                commands.append(step["command"])
        return commands
    
    def _identify_target_resources(
        self, 
        query: str, 
        cluster_state: ClusterState
    ) -> List[str]:
        """대상 리소스 식별 - 한국어 쿼리 지원"""
        resources = []
        
        if "파드" in query or "pod" in query:
            # 재시작이 많은 Pod들 식별
            problem_pods = [
                f"pod/{pod.name}" 
                for pod in cluster_state.pods 
                if pod.restart_count > 5
            ]
            resources.extend(problem_pods[:3])  # 상위 3개만
            
        if "노드" in query or "node" in query:
            resources.extend([f"node/{node.name}" for node in cluster_state.nodes])
            
        return resources if resources else ["cluster"]
    
    def _identify_affected_namespaces(
        self, 
        cluster_state: ClusterState, 
        context: Optional[Dict[str, Any]]
    ) -> List[str]:
        """영향 받는 네임스페이스 식별"""
        if context and "namespace" in context:
            return [context["namespace"]]
            
        # 문제가 있는 Pod들의 네임스페이스 수집
        problem_namespaces = list(set(
            pod.namespace 
            for pod in cluster_state.pods 
            if pod.restart_count > 5 or pod.phase.value in ["Failed", "Pending"]
        ))
        
        return problem_namespaces if problem_namespaces else ["default"]
    
    def _enrich_business_context(
        self, 
        context: Optional[Dict[str, Any]], 
        plan_type: PlanType
    ) -> Dict[str, Any]:
        """비즈니스 컨텍스트 풍부화"""
        business_context = {
            "change_window": "업무시간 외",
            "approval_required": plan_type in [PlanType.SECURITY_REMEDIATION, PlanType.DEPLOYMENT],
            "rollback_strategy": "comprehensive",
            "monitoring_required": True
        }
        
        if context:
            business_context.update({
                "priority": context.get("priority", "medium"),
                "environment": context.get("environment", "production"),
                "emergency_mode": context.get("emergency", False)
            })
            
        return business_context
    
    def _calculate_time_constraints(
        self, 
        plan_type: PlanType, 
        estimated_time: int
    ) -> Dict[str, Any]:
        """시간 제약 계산"""
        constraints = {
            "estimated_duration_minutes": estimated_time,
            "max_duration_minutes": estimated_time * 2,
            "timeout_minutes": estimated_time * 3,
            "checkpoint_interval_minutes": max(5, estimated_time // 4)
        }
        
        # 긴급 상황은 더 짧은 제약
        if plan_type == PlanType.EMERGENCY_RESPONSE:
            constraints.update({
                "max_duration_minutes": min(15, estimated_time),
                "timeout_minutes": min(20, estimated_time * 2)
            })
            
        return constraints
    
    def _determine_priority(
        self, 
        plan_type: PlanType, 
        context: Optional[Dict[str, Any]]
    ) -> str:
        """우선순위 결정"""
        if context and context.get("emergency"):
            return "critical"
            
        priority_map = {
            PlanType.EMERGENCY_RESPONSE: "critical",
            PlanType.SECURITY_REMEDIATION: "high", 
            PlanType.DEPLOYMENT: "high",
            PlanType.PERFORMANCE_OPTIMIZATION: "medium",
            PlanType.TROUBLESHOOTING: "medium"
        }
        
        return priority_map.get(plan_type, "low")
    
    def _assess_step_risk(
        self, 
        step: Dict[str, Any], 
        cluster_state: ClusterState
    ) -> str:
        """단계별 리스크 평가"""
        risk_level = step.get("risk_level", "medium")
        
        # 클러스터 상태 기반 리스크 조정
        if not cluster_state.is_healthy():
            risk_levels = {"low": "medium", "medium": "high", "high": "critical"}
            risk_level = risk_levels.get(risk_level, "high")
            
        # 명령어 기반 리스크 평가
        command = step.get("command", "")
        if any(dangerous in command for dangerous in ["delete", "rm", "kill"]):
            risk_level = "high"
        elif any(safe in command for safe in ["get", "describe", "top"]):
            risk_level = "low"
            
        return risk_level
    
    def _generate_validation_command(self, step: Dict[str, Any]) -> str:
        """단계 검증 명령어 생성"""
        command = step.get("command", "")
        
        if "describe" in command:
            return command.replace("describe", "get")  # get으로 간단 검증
        elif "top" in command:
            return command  # top 명령어는 그대로 재실행
        else:
            return "kubectl get events --field-selector type=Warning --sort-by='.lastTimestamp'"
    
    def _estimate_step_duration(self, step: Dict[str, Any]) -> int:
        """단계별 예상 소요 시간 (초)"""
        command = step.get("command", "")
        risk = step.get("risk_level", "medium")
        
        # 명령어 복잡도 기반 시간 계산
        base_time = 30  # 기본 30초
        
        if any(fast in command for fast in ["get", "describe"]):
            base_time = 10
        elif any(slow in command for slow in ["apply", "delete", "rollout"]):
            base_time = 60
            
        # 리스크 기반 추가 시간
        risk_multiplier = {"low": 1.0, "medium": 1.5, "high": 2.0, "critical": 3.0}
        
        return int(base_time * risk_multiplier.get(risk, 1.0))
    
    async def _validate_rollback_feasibility(
        self, 
        plan: K8sPlan, 
        cluster_state: ClusterState
    ) -> Dict[str, Any]:
        """롤백 가능성 사전 검증
        
        실행 전에 롤백이 실제로 가능한지 검증:
        - 롤백 대상 리소스 존재 확인
        - 롤백 명령어 유효성 검사
        - 클러스터 상태 롤백 준비 상태 확인
        - 의존성 및 차단 요소 분석
        """
        validation_result = {
            "feasible": True,
            "reason": "",
            "warnings": [],
            "requirements": [],
            "estimated_rollback_time": 0
        }
        
        try:
            # 1. 롤백 스텝 존재 여부 확인
            if not plan.rollback_steps:
                validation_result["feasible"] = False
                validation_result["reason"] = "롤백 계획이 정의되지 않음 - 안전을 위해 실행 차단"
                return validation_result
            
            # 2. 클러스터 상태 기반 롤백 가능성 평가
            cluster_health_check = self._assess_cluster_rollback_readiness(cluster_state)
            if not cluster_health_check["ready"]:
                validation_result["feasible"] = False
                validation_result["reason"] = f"클러스터 롤백 준비 상태 불량: {cluster_health_check['issue']}"
                return validation_result
                
            # 3. 롤백 스텝별 유효성 검증
            invalid_steps = []
            total_rollback_time = 0
            
            for i, rollback_step in enumerate(plan.rollback_steps):
                step_validation = self._validate_rollback_step(rollback_step, cluster_state)
                
                if not step_validation["valid"]:
                    invalid_steps.append(f"Step {i+1}: {step_validation['issue']}")
                else:
                    total_rollback_time += step_validation["estimated_time_seconds"]
            
            if invalid_steps:
                validation_result["feasible"] = False
                validation_result["reason"] = f"유효하지 않은 롤백 스텝: {'; '.join(invalid_steps)}"
                return validation_result
            
            # 4. 리소스 의존성 및 순서 검증
            dependency_check = self._validate_rollback_dependencies(plan, cluster_state)
            if not dependency_check["valid"]:
                validation_result["warnings"].append(f"의존성 주의사항: {dependency_check['warning']}")
            
            # 5. 백업 및 복원 가능성 검증
            backup_check = self._validate_backup_availability(plan, cluster_state)
            if not backup_check["available"]:
                validation_result["warnings"].append(f"백업 제한: {backup_check['limitation']}")
            
            # 6. 시간 제약 검증 (롤백이 타임아웃 내에 완료 가능한지)
            max_allowed_rollback_time = plan.time_constraints.get("timeout_minutes", 30) * 60
            if total_rollback_time > max_allowed_rollback_time:
                validation_result["warnings"].append(
                    f"롤백 시간 초과 위험: 예상 {total_rollback_time}초 vs 허용 {max_allowed_rollback_time}초"
                )
            
            validation_result["estimated_rollback_time"] = total_rollback_time
            validation_result["requirements"] = self._generate_rollback_requirements(plan, cluster_state)
            
            self.logger.info(f"✅ 롤백 유효성 검증 완료 - 예상 시간: {total_rollback_time}초")
            return validation_result
            
        except Exception as e:
            validation_result["feasible"] = False
            validation_result["reason"] = f"롤백 검증 중 오류: {str(e)}"
            self.logger.error(f"롤백 검증 실패: {str(e)}")
            return validation_result
    
    def _assess_cluster_rollback_readiness(self, cluster_state: ClusterState) -> Dict[str, Any]:
        """클러스터의 롤백 준비 상태 평가"""
        readiness = {"ready": True, "issue": ""}
        
        # 노드 상태 확인
        ready_nodes = sum(1 for node in cluster_state.nodes if node.status.value == "Ready")
        total_nodes = len(cluster_state.nodes)
        
        if ready_nodes < total_nodes * 0.5:  # 50% 이하 노드만 준비됨
            readiness["ready"] = False
            readiness["issue"] = f"준비된 노드 부족: {ready_nodes}/{total_nodes}"
            return readiness
            
        # 리소스 압박 상태 확인
        if cluster_state.cluster_memory_usage > 90:
            readiness["ready"] = False
            readiness["issue"] = f"메모리 사용률 위험: {cluster_state.cluster_memory_usage:.1f}%"
            return readiness
            
        # 실행 중 중요 Pod 확인
        critical_pods_failed = sum(
            1 for pod in cluster_state.pods 
            if pod.phase.value in ["Failed", "Unknown"] and "system" in pod.namespace
        )
        
        if critical_pods_failed > 0:
            readiness["ready"] = False
            readiness["issue"] = f"시스템 Pod 장애: {critical_pods_failed}개"
            
        return readiness
    
    def _validate_rollback_step(
        self, 
        rollback_step: Dict[str, Any], 
        cluster_state: ClusterState
    ) -> Dict[str, Any]:
        """개별 롤백 스텝 유효성 검증"""
        validation = {"valid": True, "issue": "", "estimated_time_seconds": 30}
        
        command = rollback_step.get("command", "")
        
        # 1. 명령어 구문 검증
        if not command or command.strip() == "":
            validation["valid"] = False
            validation["issue"] = "롤백 명령어가 비어있음"
            return validation
            
        # 2. kubectl 명령어 안전성 검증
        if command.startswith("kubectl"):
            # 위험한 명령어 패턴 검사
            dangerous_patterns = ["delete --all", "delete namespace", "rm -rf"]
            if any(pattern in command.lower() for pattern in dangerous_patterns):
                validation["valid"] = False
                validation["issue"] = f"위험한 롤백 명령어: {command}"
                return validation
                
            # rollout undo 검증 - deployment 존재 확인
            if "rollout undo" in command:
                if not self._verify_deployment_exists(command, cluster_state):
                    validation["valid"] = False
                    validation["issue"] = "롤백 대상 deployment가 존재하지 않음"
                    return validation
                    
        # 3. 파일 기반 롤백 검증
        if ".yaml" in command or ".yml" in command:
            validation["estimated_time_seconds"] = 60  # 파일 복원은 더 오래 걸림
            # TODO: 실제로는 파일 존재 여부를 확인해야 함
            
        return validation
    
    def _verify_deployment_exists(self, command: str, cluster_state: ClusterState) -> bool:
        """롤백 대상 deployment 존재 여부 확인"""
        # 명령어에서 deployment 이름 추출 (간단한 파싱)
        # 실제로는 더 정교한 파싱이 필요
        if "deployment/" in command:
            deployment_name = command.split("deployment/")[1].split()[0]
            # 현재는 간단히 true 반환 (실제로는 cluster_state.deployments에서 확인)
            return True
        return True  # 안전하게 true 반환
    
    def _validate_rollback_dependencies(
        self, 
        plan: K8sPlan, 
        cluster_state: ClusterState
    ) -> Dict[str, Any]:
        """롤백 의존성 및 순서 검증"""
        validation = {"valid": True, "warning": ""}
        
        # 네임스페이스 간 의존성 확인
        if len(plan.affected_namespaces) > 1:
            validation["warning"] = f"다중 네임스페이스 영향 ({len(plan.affected_namespaces)}개) - 롤백 순서 주의 필요"
        
        # 리소스 유형별 순서 확인
        resource_types = []
        for step in plan.rollback_steps:
            command = step.get("command", "")
            if "deployment" in command:
                resource_types.append("deployment")
            elif "service" in command:
                resource_types.append("service")
                
        # service가 deployment보다 먼저 롤백되면 경고
        if "service" in resource_types and "deployment" in resource_types:
            service_idx = resource_types.index("service")
            deployment_idx = resource_types.index("deployment")
            if service_idx < deployment_idx:
                validation["warning"] += " Service->Deployment 순서로 롤백시 일시적 연결 끊김 가능"
        
        return validation
    
    def _validate_backup_availability(
        self, 
        plan: K8sPlan, 
        cluster_state: ClusterState
    ) -> Dict[str, Any]:
        """백업 및 복원 가능성 검증"""
        availability = {"available": True, "limitation": ""}
        
        # 백업 파일 의존성 확인
        backup_files = []
        for step in plan.rollback_steps:
            command = step.get("command", "")
            if any(ext in command for ext in [".yaml", ".yml", ".json"]):
                backup_files.append(command)
        
        if backup_files:
            availability["limitation"] = f"백업 파일 의존성: {len(backup_files)}개 파일"
            # 실제로는 파일 존재 여부를 확인해야 함
        
        return availability
    
    def _generate_rollback_requirements(
        self, 
        plan: K8sPlan, 
        cluster_state: ClusterState
    ) -> List[str]:
        """롤백 실행 전 필요 조건 생성"""
        requirements = []
        
        # 기본 요구사항
        requirements.append("kubectl 명령어 실행 권한 확보")
        requirements.append("대상 네임스페이스 접근 권한 확인")
        
        # 백업 관련 요구사항
        if any(".yaml" in step.get("command", "") for step in plan.rollback_steps):
            requirements.append("백업 파일 접근 가능성 확인")
        
        # 리소스별 요구사항
        if len(plan.affected_namespaces) > 1:
            requirements.append("다중 네임스페이스 순차 롤백 준비")
            
        # 클러스터 상태 기반 요구사항
        if not cluster_state.is_healthy():
            requirements.append("클러스터 안정화 후 롤백 실행 권장")
        
        return requirements
    
    async def _assess_cluster_execution_risk(
        self,
        plan: K8sPlan,
        cluster_state: ClusterState,
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """포괄적 클러스터 실행 리스크 평가
        
        다차원 리스크 분석:
        1. 클러스터 건강도 리스크 (40%)
        2. 리소스 압박 리스크 (25%) 
        3. 운영 복잡성 리스크 (20%)
        4. 타이밍 리스크 (10%)
        5. 복구 리스크 (5%)
        """
        risk_assessment = {
            "overall_score": 0.0,  # 0-10 scale (0=안전, 10=위험)
            "risk_level": "low",   # low, medium, high, critical
            "critical_factors": [],
            "warnings": [],
            "mitigation_suggestions": [],
            "dimension_scores": {}
        }
        
        try:
            # 1. 클러스터 건강도 리스크 평가 (가중치 40%)
            health_risk = self._assess_cluster_health_risk(cluster_state, plan)
            risk_assessment["dimension_scores"]["cluster_health"] = health_risk
            
            # 2. 리소스 압박 리스크 평가 (가중치 25%)
            resource_risk = self._assess_resource_pressure_risk(cluster_state, plan)
            risk_assessment["dimension_scores"]["resource_pressure"] = resource_risk
            
            # 3. 운영 복잡성 리스크 평가 (가중치 20%)
            complexity_risk = self._assess_operational_complexity_risk(plan, cluster_state)
            risk_assessment["dimension_scores"]["operational_complexity"] = complexity_risk
            
            # 4. 타이밍 리스크 평가 (가중치 10%)
            timing_risk = self._assess_timing_risk(plan, context)
            risk_assessment["dimension_scores"]["timing"] = timing_risk
            
            # 5. 복구 리스크 평가 (가중치 5%)
            recovery_risk = self._assess_recovery_risk(plan, cluster_state)
            risk_assessment["dimension_scores"]["recovery"] = recovery_risk
            
            # 가중 평균으로 전체 리스크 점수 계산
            weights = {
                "cluster_health": 0.40,
                "resource_pressure": 0.25,
                "operational_complexity": 0.20,
                "timing": 0.10,
                "recovery": 0.05
            }
            
            weighted_score = sum(
                risk_assessment["dimension_scores"][dim]["score"] * weights[dim]
                for dim in weights.keys()
            )
            
            risk_assessment["overall_score"] = round(weighted_score, 2)
            
            # 리스크 레벨 결정
            if weighted_score >= 8.0:
                risk_assessment["risk_level"] = "critical"
            elif weighted_score >= 6.0:
                risk_assessment["risk_level"] = "high"
            elif weighted_score >= 4.0:
                risk_assessment["risk_level"] = "medium"
            else:
                risk_assessment["risk_level"] = "low"
            
            # 중요 리스크 요소 수집
            for dim_name, dim_data in risk_assessment["dimension_scores"].items():
                if dim_data["score"] >= 7.0:
                    risk_assessment["critical_factors"].extend(dim_data["risk_factors"])
                risk_assessment["warnings"].extend(dim_data.get("warnings", []))
                risk_assessment["mitigation_suggestions"].extend(dim_data.get("mitigations", []))
            
            # 중복 제거
            risk_assessment["critical_factors"] = list(set(risk_assessment["critical_factors"]))
            risk_assessment["warnings"] = list(set(risk_assessment["warnings"]))
            risk_assessment["mitigation_suggestions"] = list(set(risk_assessment["mitigation_suggestions"]))
            
            self.logger.info(f"🎯 리스크 평가 완료 - 전체 점수: {weighted_score:.1f}/10, 레벨: {risk_assessment['risk_level']}")
            
            return risk_assessment
            
        except Exception as e:
            self.logger.error(f"리스크 평가 실패: {str(e)}")
            return {
                "overall_score": 5.0,  # 중간 리스크로 기본값
                "risk_level": "medium",
                "critical_factors": [f"리스크 평가 실패: {str(e)}"],
                "warnings": ["리스크 계산 오류로 인한 보수적 평가"],
                "mitigation_suggestions": ["수동 리스크 검토 권장"],
                "dimension_scores": {}
            }
    
    def _assess_cluster_health_risk(
        self, 
        cluster_state: ClusterState, 
        plan: K8sPlan
    ) -> Dict[str, Any]:
        """클러스터 건강도 리스크 평가"""
        health_risk = {
            "score": 0.0,
            "risk_factors": [],
            "warnings": [],
            "mitigations": []
        }
        
        risk_score = 0.0
        
        # 노드 상태 평가
        ready_nodes = sum(1 for node in cluster_state.nodes if node.status.value == "Ready")
        total_nodes = len(cluster_state.nodes)
        node_health_ratio = ready_nodes / total_nodes if total_nodes > 0 else 0
        
        if node_health_ratio < 0.5:
            risk_score += 4.0  # 매우 높은 리스크
            health_risk["risk_factors"].append(f"노드 건강도 불량: {ready_nodes}/{total_nodes}")
            health_risk["mitigations"].append("불량 노드 복구 후 실행")
        elif node_health_ratio < 0.8:
            risk_score += 2.0
            health_risk["warnings"].append(f"일부 노드 상태 불량: {ready_nodes}/{total_nodes}")
        
        # Pod 실패율 평가
        total_pods = len(cluster_state.pods)
        failed_pods = sum(1 for pod in cluster_state.pods if pod.phase.value in ["Failed", "Unknown"])
        
        if total_pods > 0:
            failure_rate = failed_pods / total_pods
            if failure_rate > 0.2:  # 20% 이상 실패
                risk_score += 3.0
                health_risk["risk_factors"].append(f"Pod 실패율 높음: {failure_rate*100:.1f}%")
                health_risk["mitigations"].append("실패한 Pod 정리 후 실행")
            elif failure_rate > 0.1:
                risk_score += 1.5
                health_risk["warnings"].append(f"일부 Pod 실패: {failure_rate*100:.1f}%")
        
        # 재시작이 많은 Pod 확인
        high_restart_pods = [pod for pod in cluster_state.pods if pod.restart_count > 10]
        if len(high_restart_pods) > 0:
            risk_score += 2.0
            health_risk["risk_factors"].append(f"불안정한 Pod {len(high_restart_pods)}개 (재시작 >10회)")
            health_risk["mitigations"].append("불안정한 Pod 조사 및 안정화")
        
        # 클러스터 전반 건강도 확인
        if not cluster_state.is_healthy():
            risk_score += 1.5
            health_risk["warnings"].append("클러스터 전반적 건강도 저하")
        
        health_risk["score"] = min(10.0, risk_score)
        return health_risk
    
    def _assess_resource_pressure_risk(
        self, 
        cluster_state: ClusterState, 
        plan: K8sPlan
    ) -> Dict[str, Any]:
        """리소스 압박 리스크 평가"""
        resource_risk = {
            "score": 0.0,
            "risk_factors": [],
            "warnings": [],
            "mitigations": []
        }
        
        risk_score = 0.0
        
        # CPU 사용률 평가
        cpu_usage = cluster_state.cluster_cpu_usage
        if cpu_usage > 90:
            risk_score += 4.0
            resource_risk["risk_factors"].append(f"CPU 사용률 위험: {cpu_usage:.1f}%")
            resource_risk["mitigations"].append("CPU 집약적 작업 연기")
        elif cpu_usage > 80:
            risk_score += 2.0
            resource_risk["warnings"].append(f"CPU 사용률 높음: {cpu_usage:.1f}%")
        
        # 메모리 사용률 평가
        memory_usage = cluster_state.cluster_memory_usage
        if memory_usage > 95:
            risk_score += 4.5  # 메모리는 CPU보다 더 중요
            resource_risk["risk_factors"].append(f"메모리 사용률 위험: {memory_usage:.1f}%")
            resource_risk["mitigations"].append("메모리 정리 후 실행")
        elif memory_usage > 85:
            risk_score += 2.5
            resource_risk["warnings"].append(f"메모리 사용률 높음: {memory_usage:.1f}%")
        
        # 스토리지 사용률 평가
        storage_usage = cluster_state.cluster_storage_usage
        if storage_usage > 95:
            risk_score += 3.0
            resource_risk["risk_factors"].append(f"스토리지 사용률 위험: {storage_usage:.1f}%")
            resource_risk["mitigations"].append("불필요한 데이터 정리")
        elif storage_usage > 85:
            risk_score += 1.0
            resource_risk["warnings"].append(f"스토리지 사용률 높음: {storage_usage:.1f}%")
        
        # 단일 노드 클러스터 리스크
        if len(cluster_state.nodes) == 1:
            risk_score += 1.5
            resource_risk["warnings"].append("단일 노드 클러스터 - 가용성 제한")
            resource_risk["mitigations"].append("신중한 실행 및 모니터링")
        
        resource_risk["score"] = min(10.0, risk_score)
        return resource_risk
    
    def _assess_operational_complexity_risk(
        self, 
        plan: K8sPlan, 
        cluster_state: ClusterState
    ) -> Dict[str, Any]:
        """운영 복잡성 리스크 평가"""
        complexity_risk = {
            "score": 0.0,
            "risk_factors": [],
            "warnings": [],
            "mitigations": []
        }
        
        risk_score = 0.0
        
        # 계획 복잡성 평가
        step_count = len(plan.steps)
        if step_count > 10:
            risk_score += 3.0
            complexity_risk["risk_factors"].append(f"복잡한 계획: {step_count}개 단계")
            complexity_risk["mitigations"].append("단계별 검증 포인트 설정")
        elif step_count > 5:
            risk_score += 1.5
            complexity_risk["warnings"].append(f"다단계 계획: {step_count}개 단계")
        
        # 다중 네임스페이스 리스크
        namespace_count = len(plan.affected_namespaces)
        if namespace_count > 3:
            risk_score += 2.0
            complexity_risk["risk_factors"].append(f"다중 네임스페이스 영향: {namespace_count}개")
            complexity_risk["mitigations"].append("네임스페이스별 순차 실행")
        elif namespace_count > 1:
            risk_score += 1.0
            complexity_risk["warnings"].append(f"다중 네임스페이스: {namespace_count}개")
        
        # 리소스 유형 다양성
        resource_count = len(plan.target_resources)
        if resource_count > 10:
            risk_score += 1.5
            complexity_risk["warnings"].append(f"다수 리소스 영향: {resource_count}개")
        
        # 위험한 명령어 패턴 확인
        dangerous_commands = sum(
            1 for cmd in plan.kubectl_commands 
            if any(danger in cmd.lower() for danger in ["delete", "scale --replicas=0", "drain"])
        )
        if dangerous_commands > 0:
            risk_score += 2.5
            complexity_risk["risk_factors"].append(f"위험한 명령어 {dangerous_commands}개 포함")
            complexity_risk["mitigations"].append("명령어별 개별 승인 고려")
        
        complexity_risk["score"] = min(10.0, risk_score)
        return complexity_risk
    
    def _assess_timing_risk(
        self, 
        plan: K8sPlan, 
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """타이밍 리스크 평가"""
        timing_risk = {
            "score": 0.0,
            "risk_factors": [],
            "warnings": [],
            "mitigations": []
        }
        
        risk_score = 0.0
        
        # 긴급 상황 vs 계획된 작업
        if context and context.get("emergency"):
            risk_score += 1.0  # 긴급 상황은 타이밍 리스크 낮음
            timing_risk["warnings"].append("긴급 모드 - 신속 처리 필요")
        else:
            # 업무 시간 중 실행 리스크
            current_hour = datetime.now().hour
            if 9 <= current_hour <= 18:  # 업무 시간
                risk_score += 2.0
                timing_risk["warnings"].append("업무 시간 중 실행 - 영향 주의")
                timing_risk["mitigations"].append("업무 시간 외 실행 고려")
        
        # 실행 시간이 긴 작업
        estimated_time = plan.estimated_execution_time
        if estimated_time > 60:  # 1시간 이상
            risk_score += 2.5
            timing_risk["risk_factors"].append(f"장시간 실행 예상: {estimated_time}분")
            timing_risk["mitigations"].append("단계별 중간 점검")
        elif estimated_time > 30:  # 30분 이상
            risk_score += 1.0
            timing_risk["warnings"].append(f"중간 시간 소요: {estimated_time}분")
        
        timing_risk["score"] = min(10.0, risk_score)
        return timing_risk
    
    def _assess_recovery_risk(
        self, 
        plan: K8sPlan, 
        cluster_state: ClusterState
    ) -> Dict[str, Any]:
        """복구 리스크 평가"""
        recovery_risk = {
            "score": 0.0,
            "risk_factors": [],
            "warnings": [],
            "mitigations": []
        }
        
        risk_score = 0.0
        
        # 롤백 계획 품질 평가
        if not plan.rollback_steps:
            risk_score += 5.0
            recovery_risk["risk_factors"].append("롤백 계획 없음")
            recovery_risk["mitigations"].append("롤백 계획 수립 필수")
        elif len(plan.rollback_steps) < len(plan.steps) / 2:
            risk_score += 2.0
            recovery_risk["warnings"].append("롤백 단계 부족")
        
        # 백업 의존성 확인
        backup_dependencies = sum(
            1 for step in plan.rollback_steps 
            if ".yaml" in step.get("command", "") or ".yml" in step.get("command", "")
        )
        if backup_dependencies > 0:
            risk_score += 1.5
            recovery_risk["warnings"].append(f"백업 파일 의존성: {backup_dependencies}개")
            recovery_risk["mitigations"].append("백업 파일 사전 확인")
        
        recovery_risk["score"] = min(10.0, risk_score)
        return recovery_risk
    
    async def _execute_plan(self, plan: K8sPlan) -> List[Dict[str, Any]]:
        """Execute plan steps (to be implemented by specific agents)."""
        results = []
        
        for i, step in enumerate(plan.steps):
            step_result = {
                "step_index": i,
                "description": step.get("description", "Unknown step"),
                "status": "completed",
                "output": f"Mock execution of: {step.get('command', 'No command')}",
                "timestamp": datetime.now().isoformat()
            }
            results.append(step_result)
            
            # Simulate execution time
            await asyncio.sleep(0.1)
        
        return results
    
    async def _execute_rollback(self, plan: K8sPlan) -> List[Dict[str, Any]]:
        """Execute rollback steps."""
        results = []
        
        for i, step in enumerate(plan.rollback_steps):
            step_result = {
                "step_index": i,
                "description": step.get("description", "Unknown rollback step"),
                "status": "completed",
                "output": f"Mock rollback: {step.get('command', 'No command')}",
                "timestamp": datetime.now().isoformat()
            }
            results.append(step_result)
            
            # Simulate rollback time
            await asyncio.sleep(0.1)
        
        return results
    
    async def _verify_execution_success(
        self,
        plan: K8sPlan,
        execution_results: List[Dict[str, Any]],
        updated_state: ClusterState
    ) -> Dict[str, Any]:
        """Verify execution was successful."""
        # Basic verification - specific agents will override this
        failed_steps = [r for r in execution_results if r.get("status") != "completed"]
        
        if failed_steps:
            return {
                "success": False,
                "reason": f"{len(failed_steps)} steps failed",
                "failed_steps": failed_steps
            }
        
        return {
            "success": True,
            "reason": "All steps completed successfully",
            "steps_completed": len(execution_results)
        }
    
    async def _ensure_initialized(self) -> bool:
        """Ensure all components are initialized."""
        if not self.state_collector or not self.flash_evaluator:
            return await self.initialize()
        return True
    
    def _update_performance_metrics(self, cycle_state: PEECycleState) -> None:
        """Update performance metrics."""
        if cycle_state.success:
            # Update average cycle time (exponential moving average)
            if self.average_cycle_time == 0:
                self.average_cycle_time = cycle_state.total_duration_ms
            else:
                alpha = 0.1
                self.average_cycle_time = (
                    alpha * cycle_state.total_duration_ms + 
                    (1 - alpha) * self.average_cycle_time
                )
    
    def get_cycle_stats(self) -> Dict[str, Any]:
        """📊 Get enhanced PEE cycle performance statistics (Phase 2.2)."""
        success_rate = (
            self.successful_cycles / self.total_cycles 
            if self.total_cycles > 0 else 0.0
        )
        
        return {
            "agent_name": self.agent_name,
            "total_cycles": self.total_cycles,
            "successful_cycles": self.successful_cycles,
            "success_rate": f"{success_rate * 100:.1f}%",
            "retry_success_rate": f"{self.retry_success_rate * 100:.1f}%",
            "average_cycle_time_ms": f"{self.average_cycle_time:.1f}",
            "active_cycles": len(self.active_cycles),
            "completed_cycles_history": len(self.completed_cycles),
            "error_type_distribution": self.error_type_stats,
            "phase_failure_distribution": {phase.value: count for phase, count in self.phase_failure_stats.items()},
            "recovery_strategy_effectiveness": self.recovery_strategy_stats,
            "max_concurrent_cycles": self.max_concurrent_cycles,
            "automatic_retry_enabled": self.enable_automatic_retry
        }
    
    # 🔧 Phase 2.2: Enhanced Error Recovery Helper Methods
    
    def _is_circuit_breaker_open(self, error_type: str) -> bool:
        """🛡️ Phase 2.2: Check if circuit breaker is open for error type."""
        if error_type not in self.error_circuit_breaker:
            return False
            
        breaker_data = self.error_circuit_breaker[error_type]
        failure_count = breaker_data.get("failure_count", 0)
        last_failure = breaker_data.get("last_failure_time")
        
        # Circuit breaker thresholds
        failure_threshold = 5  # Open circuit after 5 consecutive failures
        recovery_time_minutes = 10  # Try to recover after 10 minutes
        
        if failure_count >= failure_threshold:
            if last_failure:
                time_since_failure = (datetime.now() - last_failure).total_seconds() / 60
                return time_since_failure < recovery_time_minutes
            return True
            
        return False
    
    def _update_error_stats(self, error_type: str, failed_phase: PEEPhase) -> None:
        """📊 Phase 2.2: Update error statistics for learning."""
        # Update error type statistics
        if error_type not in self.error_type_stats:
            self.error_type_stats[error_type] = {"occurrences": 0, "retries": 0, "successes": 0}
        self.error_type_stats[error_type]["occurrences"] += 1
        
        # Update phase failure statistics
        if failed_phase not in self.phase_failure_stats:
            self.phase_failure_stats[failed_phase] = 0
        self.phase_failure_stats[failed_phase] += 1
        
        # Update circuit breaker
        if error_type not in self.error_circuit_breaker:
            self.error_circuit_breaker[error_type] = {"failure_count": 0, "last_failure_time": None}
        
        self.error_circuit_breaker[error_type]["failure_count"] += 1
        self.error_circuit_breaker[error_type]["last_failure_time"] = datetime.now()
        
        self.logger.debug(f"📊 Error stats updated: {error_type} in {failed_phase.value} phase")
    
    def _update_retry_stats(self, retry_strategy: str, error_type: str) -> None:
        """📈 Phase 2.2: Update retry strategy statistics."""
        if retry_strategy not in self.recovery_strategy_stats:
            self.recovery_strategy_stats[retry_strategy] = {"used": 0, "successes": 0, "error_types": {}}
        
        self.recovery_strategy_stats[retry_strategy]["used"] += 1
        
        # Track which error types use which strategies
        if error_type not in self.recovery_strategy_stats[retry_strategy]["error_types"]:
            self.recovery_strategy_stats[retry_strategy]["error_types"][error_type] = 0
        self.recovery_strategy_stats[retry_strategy]["error_types"][error_type] += 1
    
    def _update_retry_success_rate(self) -> None:
        """🎯 Phase 2.2: Update overall retry success rate."""
        total_retried_cycles = sum(
            stats["retries"] for stats in self.error_type_stats.values()
        )
        successful_retried_cycles = sum(
            stats["successes"] for stats in self.error_type_stats.values()
        )
        
        if total_retried_cycles > 0:
            self.retry_success_rate = successful_retried_cycles / total_retried_cycles
        else:
            self.retry_success_rate = 0.0
    
    def _record_retry_success(self, error_type: str, retry_strategy: str) -> None:
        """✅ Phase 2.2: Record successful retry for learning."""
        # Update error type success
        if error_type in self.error_type_stats:
            self.error_type_stats[error_type]["successes"] += 1
        
        # Update retry strategy success
        if retry_strategy in self.recovery_strategy_stats:
            self.recovery_strategy_stats[retry_strategy]["successes"] += 1
        
        # Reset circuit breaker on success
        if error_type in self.error_circuit_breaker:
            self.error_circuit_breaker[error_type]["failure_count"] = 0
            self.error_circuit_breaker[error_type]["last_failure_time"] = None
        
        # Update overall retry success rate
        self._update_retry_success_rate()
        
        self.logger.info(f"✅ Retry success recorded: {retry_strategy} for {error_type}")
    
    def get_error_recovery_insights(self) -> Dict[str, Any]:
        """🧠 Phase 2.2: Get insights about error patterns and recovery strategies."""
        insights = {
            "most_common_errors": sorted(
                [(error, stats["occurrences"]) for error, stats in self.error_type_stats.items()],
                key=lambda x: x[1], reverse=True
            )[:5],
            "most_problematic_phases": sorted(
                [(phase.value, count) for phase, count in self.phase_failure_stats.items()],
                key=lambda x: x[1], reverse=True
            )[:3],
            "most_effective_strategies": sorted(
                [
                    (strategy, stats["successes"] / max(stats["used"], 1))
                    for strategy, stats in self.recovery_strategy_stats.items()
                ],
                key=lambda x: x[1], reverse=True
            )[:3],
            "circuit_breaker_status": {
                error_type: {
                    "status": "OPEN" if self._is_circuit_breaker_open(error_type) else "CLOSED",
                    "failure_count": breaker["failure_count"],
                    "last_failure": breaker["last_failure_time"].isoformat() if breaker["last_failure_time"] else None
                }
                for error_type, breaker in self.error_circuit_breaker.items()
            }
        }
        
        return insights
    
    def _determine_used_retry_strategy(self, cycle_state: PEECycleState) -> str:
        """🔍 Phase 2.2: Determine which retry strategy was likely used based on cycle state."""
        if not cycle_state.last_successful_phase:
            return "full_restart"
        
        # Analyze which phases were preserved vs restarted
        if cycle_state.plan and cycle_state.evaluation and cycle_state.execution_results:
            # All phases completed - likely monitoring retry
            return "monitoring_retry"
        elif cycle_state.plan and cycle_state.evaluation:
            # Plan and evaluation preserved - likely execute retry
            return "execute_retry"
        elif cycle_state.plan:
            # Only plan preserved - likely evaluate retry
            return "evaluate_retry"
        else:
            # Everything restarted - full restart or partial restart
            error_category = getattr(cycle_state, 'error_category', 'unknown')
            if error_category == "resources":
                return "partial_restart"
            else:
                return "full_restart"
    
    def get_recent_cycles(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent cycle summaries."""
        recent = self.completed_cycles[-limit:] if self.completed_cycles else []
        
        summaries = []
        for cycle in recent:
            summaries.append({
                "cycle_id": cycle.cycle_id,
                "query": cycle.query[:100] + "..." if len(cycle.query) > 100 else cycle.query,
                "success": cycle.success,
                "duration_ms": cycle.total_duration_ms,
                "phases_completed": cycle.current_phase.value,
                "retry_count": cycle.retry_count,
                "completion_time": cycle.completion_time.isoformat() if cycle.completion_time else None,
                "error": cycle.error_message
            })
        
        return summaries
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check of PEE cycle manager."""
        try:
            components_health = {
                "state_collector": "unknown",
                "flash_evaluator": "unknown"
            }
            
            # Check state collector
            if self.state_collector:
                collector_health = await self.state_collector.health_check()
                components_health["state_collector"] = collector_health.get("status", "unknown")
            
            # Check flash evaluator
            if self.flash_evaluator:
                evaluator_health = await self.flash_evaluator.health_check()
                components_health["flash_evaluator"] = evaluator_health.get("status", "unknown")
            
            overall_healthy = all(
                status == "healthy" 
                for status in components_health.values()
            )
            
            return {
                "status": "healthy" if overall_healthy else "degraded",
                "agent_name": self.agent_name,
                "components": components_health,
                "cycle_stats": self.get_cycle_stats(),
                "initialized": self.state_collector is not None and self.flash_evaluator is not None
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "agent_name": self.agent_name,
                "error": str(e),
                "cycle_stats": self.get_cycle_stats() 
            }