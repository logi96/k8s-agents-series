"""PEE Core Models - Independent Model Definitions for Clean Architecture.

Contains core PEE cycle models that were extracted from pee_cycle_manager.py
to resolve circular dependencies and improve maintainability.

Phase 6B: Clean Architecture refactoring - separating concerns.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from .cluster_state_models import ClusterState
from .evaluation_models import EvaluationResult, K8sPlan, PlanType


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
    
    # Plan configuration
    plan_type: Optional[PlanType] = None
    
    # Timestamps
    start_time: datetime = field(default_factory=datetime.now)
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
    
    @property
    def execution_status(self) -> ExecutionStatus:
        """Get execution status based on current phase."""
        if self.current_phase == PEEPhase.IDLE:
            return ExecutionStatus.NOT_STARTED
        elif self.current_phase in [PEEPhase.PLANNING, PEEPhase.EVALUATING, PEEPhase.EXECUTING, PEEPhase.MONITORING]:
            return ExecutionStatus.IN_PROGRESS
        elif self.current_phase == PEEPhase.COMPLETED:
            return ExecutionStatus.COMPLETED
        elif self.current_phase == PEEPhase.FAILED:
            return ExecutionStatus.FAILED
        else:
            return ExecutionStatus.IN_PROGRESS
    
    @execution_status.setter
    def execution_status(self, status: ExecutionStatus) -> None:
        """Set execution status by updating current phase."""
        status_to_phase = {
            ExecutionStatus.NOT_STARTED: PEEPhase.IDLE,
            ExecutionStatus.IN_PROGRESS: PEEPhase.EXECUTING,
            ExecutionStatus.COMPLETED: PEEPhase.COMPLETED,
            ExecutionStatus.FAILED: PEEPhase.FAILED,
            ExecutionStatus.CANCELLED: PEEPhase.FAILED,
            ExecutionStatus.ROLLED_BACK: PEEPhase.FAILED
        }
        if status in status_to_phase:
            self.current_phase = status_to_phase[status]