"""PEE Phase Executor - Individual Phase Execution Engine.

Extracted from 2,105-line monolith pee_cycle_manager.py for maintainability.
Handles Plan-Evaluate-Execute-Monitor-Retry phases with specialized logic.

Phase 6A: Clean Architecture refactoring for intelligent agent system.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from .cluster_state_models import ClusterState
from .evaluation_models import K8sPlan, PlanType, EvaluationResult, ApprovalStatus, RiskLevel
from .flash_llm_evaluator import FlashLLMEvaluator
from .mcp_state_collector import MCPStateCollector
from .pee_interfaces import PEEPhaseExecutor, PEEPlanGenerator, PEEErrorRetryManager
from .pee_models import PEECycleState, PEEPhase, ExecutionStatus


class DefaultPEEPhaseExecutor(PEEPhaseExecutor):
    """Default implementation of PEE Phase Executor.
    
    Handles the execution of individual phases in the PEE cycle:
    - Planning: Generate executable plans
    - Evaluation: Assess risks and approve plans  
    - Execution: Execute approved plans
    - Monitoring: Monitor execution results
    - Retry: Handle failures and retry logic
    """
    
    def __init__(
        self,
        plan_generator: PEEPlanGenerator,
        error_manager: PEEErrorRetryManager,
        state_collector: Optional[MCPStateCollector] = None,
        flash_evaluator: Optional[FlashLLMEvaluator] = None
    ):
        """Initialize Phase Executor with dependencies."""
        self.logger = logging.getLogger(__name__)
        self.plan_generator = plan_generator
        self.error_manager = error_manager
        self.state_collector = state_collector
        self.flash_evaluator = flash_evaluator
        
        # Phase execution statistics
        self.phase_stats = {
            PEEPhase.PLANNING: {"success": 0, "failure": 0, "avg_duration_ms": 0.0},
            PEEPhase.EVALUATING: {"success": 0, "failure": 0, "avg_duration_ms": 0.0},
            PEEPhase.EXECUTING: {"success": 0, "failure": 0, "avg_duration_ms": 0.0},
            PEEPhase.MONITORING: {"success": 0, "failure": 0, "avg_duration_ms": 0.0},
            PEEPhase.RETRYING: {"success": 0, "failure": 0, "avg_duration_ms": 0.0}
        }
    
    async def execute_plan_phase(
        self, 
        cycle_state: PEECycleState, 
        query: str, 
        context: Optional[Dict[str, Any]] = None
    ) -> None:
        """Execute the planning phase of PEE cycle.
        
        Creates an executable plan based on query analysis and cluster state.
        """
        phase_start = datetime.now()
        cycle_state.current_phase = PEEPhase.PLANNING
        
        try:
            self.logger.info(f"Starting planning phase for cycle {cycle_state.cycle_id}")
            
            # Get current cluster state
            if self.state_collector:
                cluster_state = await self.state_collector.collect_cluster_state()
            else:
                # Fallback to mock state for testing
                cluster_state = self._create_mock_cluster_state()
            
            # Generate plan using injected plan generator
            plan = await self.plan_generator.create_plan(
                query=query,
                cluster_state=cluster_state,
                context=context,
                plan_type=cycle_state.plan_type,
                emergency=False  # Will be passed from cycle state in future
            )
            
            cycle_state.plan = plan
            cycle_state.cluster_state = cluster_state
            
            # Update phase metrics
            duration_ms = (datetime.now() - phase_start).total_seconds() * 1000
            self._update_phase_stats(PEEPhase.PLANNING, duration_ms, True)
            
            self.logger.info(
                f"Planning phase completed for cycle {cycle_state.cycle_id} "
                f"in {duration_ms:.1f}ms - Plan: {plan.title}"
            )
            
        except Exception as e:
            duration_ms = (datetime.now() - phase_start).total_seconds() * 1000
            self._update_phase_stats(PEEPhase.PLANNING, duration_ms, False)
            
            cycle_state.error_message = f"Planning phase failed: {str(e)}"
            cycle_state.warnings.append(f"Plan generation error: {str(e)}")
            
            self.logger.error(f"Planning phase failed for cycle {cycle_state.cycle_id}: {str(e)}")
            raise
    
    async def execute_evaluate_phase(
        self, 
        cycle_state: PEECycleState, 
        emergency: bool = False
    ) -> None:
        """Execute the evaluation phase of PEE cycle.
        
        Evaluates the generated plan for risks, feasibility, and approval.
        """
        phase_start = datetime.now()
        cycle_state.current_phase = PEEPhase.EVALUATING
        
        try:
            if not cycle_state.plan:
                raise Exception("No plan available for evaluation")
            
            self.logger.info(f"Starting evaluation phase for cycle {cycle_state.cycle_id}")
            
            # Use Flash LLM for intelligent evaluation
            if self.flash_evaluator:
                evaluation = await self.flash_evaluator.evaluate_plan(
                    plan=cycle_state.plan,
                    cluster_state=cycle_state.cluster_state,
                    emergency=emergency
                )
            else:
                # Fallback evaluation for testing
                evaluation = self._create_fallback_evaluation(cycle_state.plan, emergency)
            
            cycle_state.evaluation = evaluation
            
            # Log evaluation result
            approval_status = "APPROVED" if evaluation.is_approved() else "REJECTED"
            duration_ms = (datetime.now() - phase_start).total_seconds() * 1000
            
            self.logger.info(
                f"Evaluation phase completed for cycle {cycle_state.cycle_id} "
                f"in {duration_ms:.1f}ms - Status: {approval_status}, "
                f"Risk: {evaluation.risk_level.value}, Score: {evaluation.overall_score:.1f}"
            )
            
            # Update phase metrics
            self._update_phase_stats(PEEPhase.EVALUATING, duration_ms, True)
            
        except Exception as e:
            duration_ms = (datetime.now() - phase_start).total_seconds() * 1000
            self._update_phase_stats(PEEPhase.EVALUATING, duration_ms, False)
            
            cycle_state.error_message = f"Evaluation phase failed: {str(e)}"
            cycle_state.warnings.append(f"Plan evaluation error: {str(e)}")
            
            self.logger.error(f"Evaluation phase failed for cycle {cycle_state.cycle_id}: {str(e)}")
            raise
    
    async def execute_execution_phase(self, cycle_state: PEECycleState) -> None:
        """Execute the execution phase of PEE cycle.
        
        Executes the approved plan step by step with monitoring.
        """
        phase_start = datetime.now()
        cycle_state.current_phase = PEEPhase.EXECUTION
        
        try:
            if not cycle_state.plan:
                raise Exception("No plan available for execution")
            
            if not cycle_state.evaluation or not cycle_state.evaluation.is_approved():
                raise Exception("Plan not approved for execution")
            
            self.logger.info(f"Starting execution phase for cycle {cycle_state.cycle_id}")
            
            # Execute plan steps
            execution_results = await self._execute_plan_steps(cycle_state.plan)
            cycle_state.execution_results = execution_results
            
            # Verify execution success
            success_verification = await self._verify_execution_success(
                cycle_state.plan, 
                execution_results,
                cycle_state.cluster_state
            )
            
            if success_verification["success"]:
                cycle_state.execution_status = ExecutionStatus.COMPLETED
                self.logger.info(f"Execution phase completed successfully for cycle {cycle_state.cycle_id}")
            else:
                cycle_state.execution_status = ExecutionStatus.FAILED
                cycle_state.warnings.append(f"Execution verification failed: {success_verification['reason']}")
                self.logger.warning(
                    f"Execution phase completed with issues for cycle {cycle_state.cycle_id}: "
                    f"{success_verification['reason']}"
                )
            
            duration_ms = (datetime.now() - phase_start).total_seconds() * 1000
            self._update_phase_stats(PEEPhase.EXECUTION, duration_ms, success_verification["success"])
            
        except Exception as e:
            duration_ms = (datetime.now() - phase_start).total_seconds() * 1000
            self._update_phase_stats(PEEPhase.EXECUTION, duration_ms, False)
            
            cycle_state.execution_status = ExecutionStatus.FAILED
            cycle_state.error_message = f"Execution phase failed: {str(e)}"
            
            self.logger.error(f"Execution phase failed for cycle {cycle_state.cycle_id}: {str(e)}")
            raise
    
    async def execute_monitoring_phase(self, cycle_state: PEECycleState) -> None:
        """Execute the monitoring phase of PEE cycle.
        
        Monitors execution results and verifies expected outcomes.
        """
        phase_start = datetime.now()
        cycle_state.current_phase = PEEPhase.MONITORING
        
        try:
            self.logger.info(f"Starting monitoring phase for cycle {cycle_state.cycle_id}")
            
            # Collect post-execution cluster state
            if self.state_collector:
                updated_cluster_state = await self.state_collector.collect_cluster_state()
                cycle_state.cluster_state = updated_cluster_state
            
            # Monitor execution effects
            monitoring_results = await self._monitor_execution_effects(
                cycle_state.plan,
                cycle_state.execution_results,
                cycle_state.cluster_state
            )
            
            # Check for any issues or unexpected side effects
            if monitoring_results.get("issues_detected"):
                cycle_state.warnings.extend(monitoring_results["issues"])
                self.logger.warning(
                    f"Monitoring detected issues for cycle {cycle_state.cycle_id}: "
                    f"{monitoring_results['issues']}"
                )
            
            # Update monitoring metrics
            duration_ms = (datetime.now() - phase_start).total_seconds() * 1000
            self._update_phase_stats(PEEPhase.MONITORING, duration_ms, True)
            
            self.logger.info(f"Monitoring phase completed for cycle {cycle_state.cycle_id}")
            
        except Exception as e:
            duration_ms = (datetime.now() - phase_start).total_seconds() * 1000
            self._update_phase_stats(PEEPhase.MONITORING, duration_ms, False)
            
            cycle_state.warnings.append(f"Monitoring phase error: {str(e)}")
            self.logger.error(f"Monitoring phase failed for cycle {cycle_state.cycle_id}: {str(e)}")
            # Don't raise - monitoring failures shouldn't stop the cycle
    
    async def execute_retry_phase(self, cycle_state: PEECycleState) -> None:
        """Execute the retry phase when failures occur.
        
        Handles failures with intelligent retry strategies and recovery.
        """
        phase_start = datetime.now()
        cycle_state.current_phase = PEEPhase.RETRYING
        
        try:
            self.logger.info(f"Starting retry phase for cycle {cycle_state.cycle_id}")
            
            # Classify error and determine retry strategy
            error_type, error_context = self.error_manager.classify_error(
                cycle_state.error_message or "Unknown error"
            )
            
            # Check circuit breaker
            if self.error_manager.is_circuit_breaker_open(error_type):
                raise Exception(f"Circuit breaker open for error type: {error_type}")
            
            # Select retry strategy
            retry_strategy = self.error_manager.select_retry_strategy(
                error_type=error_type,
                failed_phase=cycle_state.current_phase,
                retry_count=cycle_state.retry_count,
                cluster_state=cycle_state.cluster_state
            )
            
            # Calculate backoff delay
            backoff_delay = self.error_manager.calculate_backoff_delay(
                retry_count=cycle_state.retry_count,
                strategy=retry_strategy
            )
            
            # Apply retry delay
            if backoff_delay > 0:
                self.logger.info(f"Applying backoff delay: {backoff_delay:.1f}s")
                await asyncio.sleep(backoff_delay)
            
            # Update retry count and strategy
            cycle_state.retry_count += 1
            cycle_state.warnings.append(
                f"Retry {cycle_state.retry_count} using {retry_strategy} strategy"
            )
            
            # Update error statistics
            self.error_manager.update_error_stats(error_type, cycle_state.current_phase)
            
            duration_ms = (datetime.now() - phase_start).total_seconds() * 1000
            self._update_phase_stats(PEEPhase.RETRYING, duration_ms, True)
            
            self.logger.info(
                f"Retry phase completed for cycle {cycle_state.cycle_id} "
                f"- Retry {cycle_state.retry_count}, Strategy: {retry_strategy}"
            )
            
        except Exception as e:
            duration_ms = (datetime.now() - phase_start).total_seconds() * 1000
            self._update_phase_stats(PEEPhase.RETRYING, duration_ms, False)
            
            cycle_state.error_message = f"Retry phase failed: {str(e)}"
            self.logger.error(f"Retry phase failed for cycle {cycle_state.cycle_id}: {str(e)}")
            raise
    
    # Private helper methods
    
    async def _execute_plan_steps(self, plan: K8sPlan) -> List[Dict[str, Any]]:
        """Execute individual plan steps."""
        results = []
        
        for i, step in enumerate(plan.steps):
            step_start = datetime.now()
            
            try:
                # Simulate step execution (would be real kubectl/MCP calls in production)
                step_result = await self._execute_single_step(step, plan)
                step_result["step_index"] = i
                step_result["duration_ms"] = (datetime.now() - step_start).total_seconds() * 1000
                
                results.append(step_result)
                
                self.logger.debug(f"Step {i+1} completed: {step.get('description', 'Unknown step')}")
                
            except Exception as e:
                step_result = {
                    "step_index": i,
                    "status": "failed",
                    "error": str(e),
                    "duration_ms": (datetime.now() - step_start).total_seconds() * 1000
                }
                results.append(step_result)
                
                self.logger.error(f"Step {i+1} failed: {str(e)}")
                break
        
        return results
    
    async def _execute_single_step(self, step: Dict[str, Any], plan: K8sPlan) -> Dict[str, Any]:
        """Execute a single plan step (simulated for now)."""
        # Simulate execution delay based on step complexity
        await asyncio.sleep(0.1)  # Minimal delay for simulation
        
        return {
            "status": "success",
            "description": step.get("description", "Unknown step"),
            "command": step.get("command", ""),
            "output": "Step executed successfully (simulated)",
            "timestamp": datetime.now().isoformat()
        }
    
    async def _verify_execution_success(
        self,
        plan: K8sPlan,
        execution_results: List[Dict[str, Any]],
        cluster_state: ClusterState
    ) -> Dict[str, Any]:
        """Verify that plan execution achieved expected results."""
        failed_steps = [r for r in execution_results if r.get("status") != "success"]
        
        if failed_steps:
            return {
                "success": False,
                "reason": f"{len(failed_steps)} steps failed",
                "failed_steps": failed_steps
            }
        
        # Additional verification logic would go here
        # (checking cluster state changes, resource status, etc.)
        
        return {
            "success": True,
            "reason": "All steps completed successfully",
            "steps_completed": len(execution_results)
        }
    
    async def _monitor_execution_effects(
        self,
        plan: K8sPlan,
        execution_results: List[Dict[str, Any]],
        cluster_state: ClusterState
    ) -> Dict[str, Any]:
        """Monitor the effects of plan execution."""
        monitoring_result = {
            "issues_detected": False,
            "issues": [],
            "metrics": {}
        }
        
        # Basic monitoring logic (would be more sophisticated in production)
        failed_results = [r for r in execution_results if r.get("status") != "success"]
        
        if failed_results:
            monitoring_result["issues_detected"] = True
            monitoring_result["issues"].append(f"Found {len(failed_results)} failed execution steps")
        
        return monitoring_result
    
    def _create_mock_cluster_state(self) -> ClusterState:
        """Create mock cluster state for testing."""
        from .cluster_state_models import NodeInfo, PodInfo, NamespaceInfo, NodeStatus, PodPhase
        
        return ClusterState(
            cluster_id="mock-cluster",
            timestamp=datetime.now(),
            collection_duration_ms=50.0,
            nodes=[],
            pods=[],
            namespaces=[]
        )
    
    def _create_fallback_evaluation(self, plan: K8sPlan, emergency: bool) -> EvaluationResult:
        """Create fallback evaluation when Flash LLM is not available."""
        # Simple evaluation logic for testing
        risk_level = RiskLevel.LOW if not emergency else RiskLevel.MEDIUM
        approval_status = ApprovalStatus.APPROVED if len(plan.steps) <= 5 else ApprovalStatus.PENDING
        
        return EvaluationResult(
            evaluation_id=f"fallback_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            plan_id=plan.plan_id,
            overall_score=85.0,
            risk_level=risk_level,
            approval_status=approval_status,
            confidence_level=0.8,
            reasoning="Fallback evaluation - Flash LLM not available",
            conditions=["Monitor execution closely", "Review results manually"],
            improvements=["Enable Flash LLM for intelligent evaluation"],
            monitoring_requirements=["Basic monitoring enabled"]
        )
    
    def _update_phase_stats(self, phase: PEEPhase, duration_ms: float, success: bool) -> None:
        """Update phase execution statistics."""
        stats = self.phase_stats[phase]
        
        if success:
            stats["success"] += 1
        else:
            stats["failure"] += 1
        
        # Update average duration using exponential moving average
        if stats["avg_duration_ms"] == 0.0:
            stats["avg_duration_ms"] = duration_ms
        else:
            stats["avg_duration_ms"] = (stats["avg_duration_ms"] * 0.8) + (duration_ms * 0.2)
    
    def get_phase_statistics(self) -> Dict[str, Any]:
        """Get phase execution statistics."""
        return {
            "phase_stats": self.phase_stats.copy(),
            "total_executions": sum(
                stats["success"] + stats["failure"] 
                for stats in self.phase_stats.values()
            )
        }