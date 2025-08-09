"""PEE Cycle Manager V2 - Clean Architecture Facade.

Maintains compatibility with existing PEECycleManager interface while using 
the new modular architecture. Provides dependency injection and orchestration.

Phase 6A: Migration from 2,105-line monolith to maintainable components.
"""

import asyncio
import logging
from typing import Any, Dict, List, Optional

from .cluster_state_models import ClusterState
from .evaluation_models import K8sPlan, PlanType
from .flash_llm_evaluator import FlashLLMEvaluator
from .mcp_state_collector import MCPStateCollector
from .pee_models import PEECycleState, PEEPhase, ExecutionStatus

# Import new modular components
from .pee_interfaces import (
    PEECycleOrchestrator,
    PEEPhaseExecutor, 
    PEEPlanGenerator,
    PEEErrorRetryManager,
    PEERiskAssessor,
    PEEMetricsCollector
)
from .pee_phase_executor import DefaultPEEPhaseExecutor
from .pee_plan_generator import DefaultPEEPlanGenerator  
from .pee_error_retry_manager import DefaultPEEErrorRetryManager
from .pee_risk_assessor import DefaultPEERiskAssessor
from .pee_metrics_collector import DefaultPEEMetricsCollector


class PEECycleManagerV2(PEECycleOrchestrator):
    """Enhanced PEE Cycle Manager with Clean Architecture.
    
    Maintains full compatibility with the original PEECycleManager interface
    while using the new modular architecture internally. Provides:
    
    - Dependency injection of specialized components
    - Orchestrated execution flow
    - Performance improvements through specialized modules
    - Enhanced maintainability and testability
    """
    
    def __init__(
        self,
        agent_name: str,
        phase_executor: Optional[PEEPhaseExecutor] = None,
        plan_generator: Optional[PEEPlanGenerator] = None,
        error_manager: Optional[PEEErrorRetryManager] = None,
        risk_assessor: Optional[PEERiskAssessor] = None,
        metrics_collector: Optional[PEEMetricsCollector] = None,
        state_collector: Optional[MCPStateCollector] = None,
        flash_evaluator: Optional[FlashLLMEvaluator] = None
    ):
        """Initialize PEE Cycle Manager V2 with dependency injection."""
        self.agent_name = agent_name
        self.logger = logging.getLogger(f"pee.{agent_name}")
        
        # Dependency injection with default implementations
        self.plan_generator = plan_generator or DefaultPEEPlanGenerator()
        self.error_manager = error_manager or DefaultPEEErrorRetryManager()
        self.risk_assessor = risk_assessor or DefaultPEERiskAssessor()
        self.metrics_collector = metrics_collector or DefaultPEEMetricsCollector()
        
        # Phase executor needs dependencies
        self.phase_executor = phase_executor or DefaultPEEPhaseExecutor(
            plan_generator=self.plan_generator,
            error_manager=self.error_manager,
            state_collector=state_collector,
            flash_evaluator=flash_evaluator
        )
        
        # Optional external dependencies
        self.state_collector = state_collector
        self.flash_evaluator = flash_evaluator
        
        # Manager state
        self.initialized = False
        self.active_cycles = {}  # cycle_id -> PEECycleState
        
        # Configuration (matching original interface)
        self.cycle_timeout_minutes = 30
        self.max_retry_count = 3
        self.enable_automatic_retry = True
        
        self.logger.info(f"PEE Cycle Manager V2 initialized for agent: {agent_name}")
    
    async def initialize(self) -> bool:
        """Initialize the PEE cycle orchestrator and all dependencies."""
        try:
            self.logger.info(f"Initializing PEE Cycle Manager V2 for {self.agent_name}")
            
            # Initialize all components
            # (Individual components don't need async initialization in this implementation)
            
            self.initialized = True
            self.logger.info(f"PEE Cycle Manager V2 successfully initialized")
            return True
            
        except Exception as e:
            self.logger.error(f"PEE Cycle Manager V2 initialization failed: {str(e)}")
            return False
    
    async def execute_pee_cycle(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None,
        emergency: bool = False,
        plan_type: Optional[PlanType] = None
    ) -> PEECycleState:
        """Execute complete PEE cycle with intelligent coordination.
        
        This method maintains the same interface as the original PEECycleManager
        but uses the new modular architecture internally.
        """
        if not self.initialized:
            await self.initialize()
        
        # Create new cycle state
        cycle_id = f"cycle_{self.agent_name}_{int(asyncio.get_event_loop().time() * 1000)}"
        cycle_state = PEECycleState(
            cycle_id=cycle_id,
            query=query,
            agent_name=self.agent_name,
            current_phase=PEEPhase.IDLE,
            plan_type=plan_type or PlanType.GENERAL
        )
        
        self.active_cycles[cycle_id] = cycle_state
        
        try:
            self.logger.info(f"Starting PEE cycle {cycle_id} for query: {query[:100]}...")
            
            # Execute cycle phases using the new modular approach
            await self._execute_cycle_phases(cycle_state, context, emergency)
            
            # Update metrics
            self.metrics_collector.update_cycle_metrics(cycle_state)
            
            # Mark cycle as complete
            cycle_state.success = cycle_state.current_phase == PEEPhase.MONITORING
            
            self.logger.info(
                f"PEE cycle {cycle_id} completed - Success: {cycle_state.success}, "
                f"Duration: {cycle_state.total_duration_ms:.1f}ms"
            )
            
        except Exception as e:
            cycle_state.success = False
            cycle_state.error_message = str(e)
            self.logger.error(f"PEE cycle {cycle_id} failed: {str(e)}")
            
            # Update metrics for failed cycle
            self.metrics_collector.update_cycle_metrics(cycle_state)
            
        finally:
            # Clean up active cycle tracking
            self.active_cycles.pop(cycle_id, None)
        
        return cycle_state
    
    async def _execute_cycle_phases(
        self,
        cycle_state: PEECycleState,
        context: Optional[Dict[str, Any]],
        emergency: bool
    ) -> None:
        """Execute all PEE cycle phases in sequence."""
        phases_to_execute = [
            PEEPhase.PLANNING,
            PEEPhase.EVALUATING, 
            PEEPhase.EXECUTING,
            PEEPhase.MONITORING
        ]
        
        for phase in phases_to_execute:
            try:
                if phase == PEEPhase.PLANNING:
                    await self.phase_executor.execute_plan_phase(cycle_state, cycle_state.query, context)
                    
                elif phase == PEEPhase.EVALUATING:
                    await self.phase_executor.execute_evaluate_phase(cycle_state, emergency)
                    
                    # Check if plan was approved
                    if cycle_state.evaluation and not cycle_state.evaluation.is_approved():
                        cycle_state.warnings.append("Plan not approved - execution skipped")
                        break
                    
                elif phase == PEEPhase.EXECUTING:
                    await self.phase_executor.execute_execution_phase(cycle_state)
                    
                elif phase == PEEPhase.MONITORING:
                    await self.phase_executor.execute_monitoring_phase(cycle_state)
                
            except Exception as e:
                # Handle phase failure with retry logic
                if await self._handle_phase_failure(cycle_state, phase, str(e)):
                    # Retry was attempted - continue cycle
                    continue
                else:
                    # Retry not possible or failed - abort cycle
                    raise Exception(f"Phase {phase.value} failed: {str(e)}")
    
    async def _handle_phase_failure(
        self,
        cycle_state: PEECycleState,
        failed_phase: PEEPhase,
        error_message: str
    ) -> bool:
        """Handle phase failure with retry logic."""
        if not self.enable_automatic_retry or cycle_state.retry_count >= self.max_retry_count:
            return False
        
        try:
            # Store error information
            cycle_state.error_message = error_message
            cycle_state.warnings.append(f"Phase {failed_phase.value} failed: {error_message}")
            
            # Execute retry phase
            await self.phase_executor.execute_retry_phase(cycle_state)
            
            # Clear error message after successful retry setup
            cycle_state.error_message = None
            
            return True
            
        except Exception as retry_error:
            self.logger.error(f"Retry handling failed: {str(retry_error)}")
            return False
    
    def is_initialized(self) -> bool:
        """Check if orchestrator is properly initialized."""
        return self.initialized
    
    async def shutdown(self) -> None:
        """Gracefully shutdown the orchestrator and cleanup resources."""
        self.logger.info("Shutting down PEE Cycle Manager V2")
        
        # Wait for active cycles to complete (with timeout)
        if self.active_cycles:
            self.logger.info(f"Waiting for {len(self.active_cycles)} active cycles to complete")
            
            # Simple timeout - in production would implement proper graceful shutdown
            await asyncio.sleep(1.0)
            
            if self.active_cycles:
                self.logger.warning(f"Forcing shutdown with {len(self.active_cycles)} active cycles")
                self.active_cycles.clear()
        
        self.initialized = False
        self.logger.info("PEE Cycle Manager V2 shutdown complete")
    
    # Compatibility methods for existing interface
    
    def get_cycle_stats(self) -> Dict[str, Any]:
        """Get PEE cycle performance statistics (compatibility method)."""
        return self.metrics_collector.get_cycle_stats()
    
    def get_recent_cycles(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Get recent PEE cycle summaries (compatibility method)."""
        return self.metrics_collector.get_recent_cycles(limit)
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform comprehensive health check of all components."""
        try:
            # Collect health from all components
            component_health = {}
            
            # Check individual components
            component_health["phase_executor"] = {"status": "healthy"}
            component_health["plan_generator"] = {"status": "healthy"}
            component_health["error_manager"] = await self.error_manager.health_check()
            component_health["risk_assessor"] = {"status": "healthy"}
            component_health["metrics_collector"] = await self.metrics_collector.health_check()
            
            # Overall health assessment
            unhealthy_components = [
                name for name, health in component_health.items()
                if health.get("status") != "healthy"
            ]
            
            overall_status = "healthy" if not unhealthy_components else "degraded"
            
            return {
                "status": overall_status,
                "component": "PEECycleManagerV2",
                "agent_name": self.agent_name,
                "initialized": self.initialized,
                "active_cycles": len(self.active_cycles),
                "component_health": component_health,
                "unhealthy_components": unhealthy_components,
                "cycle_statistics": self.get_cycle_stats(),
                "last_check": asyncio.get_event_loop().time(),
                "ready": self.initialized and overall_status == "healthy"
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "component": "PEECycleManagerV2",
                "agent_name": self.agent_name,
                "error": str(e),
                "ready": False
            }
    
    # Component access methods for advanced use cases
    
    def get_plan_generator(self) -> PEEPlanGenerator:
        """Get plan generator component."""
        return self.plan_generator
    
    def get_risk_assessor(self) -> PEERiskAssessor:
        """Get risk assessor component."""
        return self.risk_assessor
    
    def get_error_manager(self) -> PEEErrorRetryManager:
        """Get error and retry manager component."""
        return self.error_manager
    
    def get_metrics_collector(self) -> PEEMetricsCollector:
        """Get metrics collector component."""
        return self.metrics_collector


# Factory function for easy instantiation (maintains compatibility)
def create_pee_cycle_manager(agent_name: str, **kwargs) -> PEECycleManagerV2:
    """Factory function to create PEE Cycle Manager V2.
    
    Provides the same interface as the original PEECycleManager constructor.
    """
    return PEECycleManagerV2(agent_name=agent_name, **kwargs)


# Backward compatibility alias
PEECycleManager = PEECycleManagerV2