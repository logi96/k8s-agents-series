"""PEE Cycle Interfaces - Clean Architecture for Intelligent Agent System.

Defines abstract interfaces for Plan-Evaluate-Execute cycle components.
Enables dependency injection, testability, and modular architecture.

Phase 6A: Refactoring 2,105-line monolith into maintainable components.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime

from .cluster_state_models import ClusterState
from .evaluation_models import K8sPlan, PlanType, EvaluationResult
from .pee_models import PEECycleState, PEEPhase


class PEEPhaseExecutor(ABC):
    """Abstract interface for PEE cycle phase execution.
    
    Responsible for executing individual phases of the Plan-Evaluate-Execute cycle.
    """
    
    @abstractmethod
    async def execute_plan_phase(
        self, 
        cycle_state: PEECycleState, 
        query: str, 
        context: Optional[Dict[str, Any]] = None
    ) -> None:
        """Execute the planning phase of PEE cycle."""
        pass
    
    @abstractmethod
    async def execute_evaluate_phase(
        self, 
        cycle_state: PEECycleState, 
        emergency: bool = False
    ) -> None:
        """Execute the evaluation phase of PEE cycle."""
        pass
    
    @abstractmethod
    async def execute_execution_phase(self, cycle_state: PEECycleState) -> None:
        """Execute the execution phase of PEE cycle."""
        pass
    
    @abstractmethod
    async def execute_monitoring_phase(self, cycle_state: PEECycleState) -> None:
        """Execute the monitoring phase of PEE cycle."""
        pass
    
    @abstractmethod
    async def execute_retry_phase(self, cycle_state: PEECycleState) -> None:
        """Execute the retry phase when failures occur."""
        pass


class PEEPlanGenerator(ABC):
    """Abstract interface for intelligent plan generation.
    
    Responsible for creating execution plans based on queries and cluster state.
    """
    
    @abstractmethod
    async def create_plan(
        self, 
        query: str,
        cluster_state: ClusterState,
        context: Optional[Dict[str, Any]] = None,
        plan_type: Optional[PlanType] = None,
        emergency: bool = False
    ) -> K8sPlan:
        """Generate executable plan for the given query and cluster state."""
        pass
    
    @abstractmethod
    async def generate_enhanced_steps(
        self,
        query: str,
        plan_type: PlanType,
        cluster_state: ClusterState,
        emergency: bool = False
    ) -> List[Dict[str, Any]]:
        """Generate detailed execution steps for the plan."""
        pass
    
    @abstractmethod
    def analyze_query_intent(
        self, 
        query: str
    ) -> Tuple[PlanType, Dict[str, Any]]:
        """Analyze query to determine intent and extract parameters."""
        pass
    
    @abstractmethod
    def calculate_execution_time(self, steps: List[Dict[str, Any]]) -> int:
        """Calculate estimated execution time for plan steps."""
        pass


class PEEErrorRetryManager(ABC):
    """Abstract interface for error handling and retry strategies.
    
    Responsible for error classification, retry logic, and failure recovery.
    """
    
    @abstractmethod
    def classify_error(self, error_message: str) -> Tuple[str, Dict[str, Any]]:
        """Classify error type and determine handling strategy."""
        pass
    
    @abstractmethod
    def calculate_backoff_delay(
        self, 
        retry_count: int, 
        strategy: str, 
        base_delay: int = 5
    ) -> float:
        """Calculate adaptive backoff delay for retries."""
        pass
    
    @abstractmethod
    def select_retry_strategy(
        self,
        error_type: str,
        failed_phase: PEEPhase,
        retry_count: int,
        cluster_state: ClusterState
    ) -> str:
        """Select optimal retry strategy based on error and context."""
        pass
    
    @abstractmethod
    def is_circuit_breaker_open(self, error_type: str) -> bool:
        """Check if circuit breaker is open for given error type."""
        pass
    
    @abstractmethod
    def update_error_stats(self, error_type: str, failed_phase: PEEPhase) -> None:
        """Update error statistics for monitoring and analysis."""
        pass


class PEERiskAssessor(ABC):
    """Abstract interface for risk assessment and safety validation.
    
    Responsible for evaluating execution risks and ensuring safe operations.
    """
    
    @abstractmethod
    async def assess_execution_risk(
        self,
        plan: K8sPlan,
        cluster_state: ClusterState,
        emergency: bool = False
    ) -> Dict[str, Any]:
        """Assess overall execution risk for the plan."""
        pass
    
    @abstractmethod
    async def assess_cluster_health_risk(
        self, 
        cluster_state: ClusterState
    ) -> Dict[str, Any]:
        """Assess cluster health-related risks."""
        pass
    
    @abstractmethod
    async def assess_resource_pressure_risk(
        self,
        cluster_state: ClusterState,
        plan: K8sPlan
    ) -> Dict[str, Any]:
        """Assess resource pressure and capacity risks."""
        pass
    
    @abstractmethod
    async def validate_rollback_feasibility(
        self,
        plan: K8sPlan,
        cluster_state: ClusterState
    ) -> Tuple[bool, str, List[str]]:
        """Validate if rollback is feasible for the plan."""
        pass
    
    @abstractmethod
    def assess_timing_risk(
        self,
        plan: K8sPlan,
        cluster_state: ClusterState
    ) -> Dict[str, Any]:
        """Assess timing-related risks (maintenance windows, etc.)."""
        pass


class PEEMetricsCollector(ABC):
    """Abstract interface for metrics collection and performance tracking.
    
    Responsible for collecting, aggregating, and reporting PEE cycle metrics.
    """
    
    @abstractmethod
    def update_cycle_metrics(self, cycle_state: PEECycleState) -> None:
        """Update metrics based on cycle execution."""
        pass
    
    @abstractmethod
    def record_phase_performance(
        self,
        phase: PEEPhase,
        duration_ms: float,
        success: bool,
        error_type: Optional[str] = None
    ) -> None:
        """Record performance metrics for individual phases."""
        pass
    
    @abstractmethod
    def record_retry_success(self, error_type: str, retry_strategy: str) -> None:
        """Record successful retry events."""
        pass
    
    @abstractmethod
    def get_cycle_stats(self) -> Dict[str, Any]:
        """Get comprehensive PEE cycle statistics."""
        pass
    
    @abstractmethod
    def get_recent_cycles(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Get recent cycle summaries."""
        pass
    
    @abstractmethod
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check of metrics system."""
        pass


class PEECycleOrchestrator(ABC):
    """Abstract interface for overall PEE cycle orchestration.
    
    Main coordinator that manages the entire PEE cycle using composed services.
    """
    
    @abstractmethod
    async def initialize(self) -> bool:
        """Initialize the PEE cycle orchestrator and all dependencies."""
        pass
    
    @abstractmethod
    async def execute_pee_cycle(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None,
        emergency: bool = False,
        plan_type: Optional[PlanType] = None
    ) -> PEECycleState:
        """Execute complete PEE cycle with intelligent coordination."""
        pass
    
    @abstractmethod
    def is_initialized(self) -> bool:
        """Check if orchestrator is properly initialized."""
        pass
    
    @abstractmethod
    async def shutdown(self) -> None:
        """Gracefully shutdown the orchestrator and cleanup resources."""
        pass


class PEECycleFactory(ABC):
    """Abstract factory for creating PEE cycle components.
    
    Enables dependency injection and testability.
    """
    
    @abstractmethod
    def create_phase_executor(self) -> PEEPhaseExecutor:
        """Create phase executor implementation."""
        pass
    
    @abstractmethod
    def create_plan_generator(self) -> PEEPlanGenerator:
        """Create plan generator implementation."""
        pass
    
    @abstractmethod
    def create_error_retry_manager(self) -> PEEErrorRetryManager:
        """Create error and retry manager implementation."""
        pass
    
    @abstractmethod
    def create_risk_assessor(self) -> PEERiskAssessor:
        """Create risk assessor implementation."""
        pass
    
    @abstractmethod
    def create_metrics_collector(self) -> PEEMetricsCollector:
        """Create metrics collector implementation."""
        pass
    
    @abstractmethod
    def create_orchestrator(
        self,
        phase_executor: PEEPhaseExecutor,
        plan_generator: PEEPlanGenerator,
        error_manager: PEEErrorRetryManager,
        risk_assessor: PEERiskAssessor,
        metrics_collector: PEEMetricsCollector
    ) -> PEECycleOrchestrator:
        """Create complete orchestrator with dependency injection."""
        pass


# Type aliases for cleaner code
PEEComponents = Tuple[
    PEEPhaseExecutor,
    PEEPlanGenerator, 
    PEEErrorRetryManager,
    PEERiskAssessor,
    PEEMetricsCollector
]

PEEConfiguration = Dict[str, Any]