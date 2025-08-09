"""Core Data Models for Agent-Based Automation Systems.

이 모듈은 에이전트 기반 자동화 시스템에서 사용할 수 있는
범용적인 데이터 모델들을 정의합니다.

원본: K8s 지능형 운영 시스템의 OptimizationPlan, ExecutionStatus 등
적용 가능: 모든 도메인의 자동화 시스템
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


class ExecutionStatus(Enum):
    """실행 상태 열거형."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    CANCELLED = "cancelled"


class TaskType(Enum):
    """작업 유형 (도메인에 따라 수정 필요)."""

    # 범용 작업 유형
    ANALYSIS = "analysis"
    OPTIMIZATION = "optimization"
    DEPLOYMENT = "deployment"
    MONITORING = "monitoring"
    MAINTENANCE = "maintenance"
    GENERAL = "general"

    # K8s 전용 작업 유형 (K8s 도메인 호환성)
    OPERATIONS = "operations"  # TeamA - 성능 분석, 비용 최적화, 스케일링
    SECURITY = "security"  # TeamB - 보안 스캔, 컴플라이언스 검증
    MIXED = "mixed"  # 여러 팀 협업 필요


class Priority(Enum):
    """우선순위."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class ExecutionStep:
    """실행 계획의 개별 단계.

    모든 자동화 작업의 기본 단위가 되는 실행 단계를 정의합니다.
    각 단계는 독립적으로 실행, 검증, 롤백이 가능해야 합니다.
    """

    id: str
    description: str
    command: str
    expected_outcome: str
    validation: str
    rollback_command: Optional[str] = None
    timeout: int = 300  # 초 단위
    dependencies: List[str] = field(default_factory=list)
    status: ExecutionStatus = ExecutionStatus.PENDING
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3

    def __post_init__(self) -> None:
        """Set default ID if not provided."""
        if not self.id:
            self.id = str(uuid.uuid4())[:8]


@dataclass
class ExecutionPlan:
    """실행 계획.

    권장사항이나 작업 요청을 실행 가능한 단계들로 변환한 계획입니다.
    단계별 실행, 진행률 추적, 롤백 등의 기능을 제공합니다.
    """

    id: str
    name: str
    description: str
    task_type: TaskType
    steps: List[ExecutionStep]
    expected_outcome: Optional[Dict[str, Any]] = None
    risk_level: str = "medium"  # low, medium, high
    estimated_duration: int = 1800  # 초 단위 (30분 기본)
    created_at: datetime = field(default_factory=datetime.now)
    created_by: str = "system"
    status: ExecutionStatus = ExecutionStatus.PENDING
    progress: float = 0.0
    priority: Priority = Priority.MEDIUM
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Set default ID if not provided."""
        if not self.id:
            self.id = str(uuid.uuid4())[:8]


@dataclass
class AgentResponse:
    """에이전트 응답 표준 포맷.

    모든 에이전트가 일관된 형식으로 응답을 반환하도록 하는 표준 모델입니다.
    """

    status: str  # success, error, warning
    agent_name: str
    task_type: TaskType
    data: Dict[str, Any] = field(default_factory=dict)
    summary: str = ""
    recommendations: List[str] = field(default_factory=list)
    actions: List[Dict[str, Any]] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    execution_time: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class ToolResult:
    """도구 실행 결과.

    외부 도구나 API 호출 결과를 표준화하여 저장하는 모델입니다.
    """

    tool_name: str
    command: str
    status: str  # success, error, timeout
    output: Any = None
    error: Optional[str] = None
    exit_code: Optional[int] = None
    duration: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Recommendation:
    """권장사항.

    분석 결과를 바탕으로 생성되는 권장사항을 표준화한 모델입니다.
    """

    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    title: str = ""
    description: str = ""
    category: str = ""  # 도메인별로 정의 (예: cost, performance, security)
    priority: Priority = Priority.MEDIUM
    impact: str = "medium"  # low, medium, high
    effort: str = "medium"  # low, medium, high
    expected_benefit: str = ""
    commands: List[str] = field(default_factory=list)
    rollback_commands: List[str] = field(default_factory=list)
    prerequisites: List[str] = field(default_factory=list)
    risks: List[str] = field(default_factory=list)
    estimated_savings: Optional[Dict[str, Any]] = None
    tags: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)

    def to_execution_plan(self) -> ExecutionPlan:
        """권장사항을 실행 계획으로 변환."""
        steps = []
        for i, command in enumerate(self.commands):
            rollback = (
                self.rollback_commands[i]
                if i < len(self.rollback_commands)
                else None
            )
            step = ExecutionStep(
                id=f"rec_{self.id}_step_{i+1:02d}",
                description=f"Execute: {command}",
                command=command,
                expected_outcome=self.expected_benefit,
                validation="echo 'Step completed successfully'",
                rollback_command=rollback,
            )
            steps.append(step)

        return ExecutionPlan(
            id=f"plan_{self.id}",
            name=self.title or f"Recommendation {self.id}",
            description=self.description,
            task_type=TaskType.GENERAL,
            steps=steps,
            expected_outcome={
                "recommendation_id": self.id,
                "expected_benefit": self.expected_benefit,
            },
            risk_level=self.impact.lower(),
            priority=self.priority,
            tags=self.tags,
        )


class ExecutionContext:
    """실행 컨텍스트.

    실행 중인 계획의 상태와 메타데이터를 관리하는 클래스입니다.
    """

    def __init__(self, plan: ExecutionPlan):
        """Initialize execution context with plan."""
        self.plan = plan
        self.current_step_index = 0
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self.variables: Dict[str, Any] = {}
        self.logs: List[Dict[str, Any]] = []

    def get_current_step(self) -> Optional[ExecutionStep]:
        """현재 실행 중인 단계 반환."""
        if self.current_step_index < len(self.plan.steps):
            return self.plan.steps[self.current_step_index]
        return None

    def advance_step(self) -> bool:
        """다음 단계로 진행."""
        self.current_step_index += 1
        return self.current_step_index < len(self.plan.steps)

    def update_progress(self) -> None:
        """진행률 업데이트."""
        if not self.plan.steps:
            self.plan.progress = 0.0
            return

        completed_steps = sum(
            1 for step in self.plan.steps if step.status == ExecutionStatus.COMPLETED
        )
        self.plan.progress = (completed_steps / len(self.plan.steps)) * 100

    def add_log(self, level: str, message: str, **kwargs: Any) -> None:
        """로그 추가."""
        current_step = self.get_current_step()
        log_entry = {
            "timestamp": datetime.now(),
            "level": level,
            "message": message,
            "step_id": current_step.id if current_step else None,
            **kwargs,
        }
        self.logs.append(log_entry)


# 도메인별 확장 예시


@dataclass
class WebServiceRecommendation(Recommendation):
    """웹 서비스 최적화 권장사항 (확장 예시)."""

    service_name: str = ""
    current_response_time: float = 0.0
    target_response_time: float = 0.0
    current_throughput: int = 0
    target_throughput: int = 0


@dataclass
class InfrastructureRecommendation(Recommendation):
    """인프라 최적화 권장사항 (확장 예시)."""

    resource_type: str = ""  # cpu, memory, storage, network
    current_usage: float = 0.0
    recommended_size: str = ""
    cost_impact: Dict[str, float] = field(default_factory=dict)


# 유틸리티 함수들


def create_simple_plan(
    name: str, description: str, commands: List[str]
) -> ExecutionPlan:
    """간단한 실행 계획 생성 유틸리티."""
    steps = []
    for i, command in enumerate(commands):
        step = ExecutionStep(
            id=f"step_{i+1:02d}",
            description=f"Execute: {command}",
            command=command,
            expected_outcome="Command executed successfully",
            validation="echo 'Step completed'",
        )
        steps.append(step)

    return ExecutionPlan(
        id=str(uuid.uuid4())[:8],
        name=name,
        description=description,
        task_type=TaskType.GENERAL,
        steps=steps,
    )


def create_agent_response(
    agent_name: str,
    status: str = "success",
    data: Optional[Dict[str, Any]] = None,
    summary: str = "",
    recommendations: Optional[List[str]] = None,
    actions: Optional[List[Dict[str, Any]]] = None,
) -> AgentResponse:
    """표준 에이전트 응답 생성 유틸리티."""
    return AgentResponse(
        status=status,
        agent_name=agent_name,
        task_type=TaskType.GENERAL,
        data=data or {},
        summary=summary,
        recommendations=recommendations or [],
        actions=actions or [],
    )


def create_tool_result(
    tool_name: str,
    command: str,
    status: str,
    output: Any = None,
    error: Optional[str] = None,
    duration: float = 0.0,
) -> ToolResult:
    """도구 결과 생성 유틸리티."""
    return ToolResult(
        tool_name=tool_name,
        command=command,
        status=status,
        output=output,
        error=error,
        duration=duration,
    )