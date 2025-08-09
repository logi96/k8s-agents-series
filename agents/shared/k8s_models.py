"""K8s Intelligent Operations System - Data Models.

K8s 도메인에 특화된 데이터 모델들을 정의합니다.
BaseAgent와 함께 TeamB/TeamC가 사용할 핵심 컴포넌트입니다.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from .data_models import Recommendation, TaskType


class K8sTaskType(Enum):
    """K8s 도메인 전용 작업 유형."""

    OPERATIONS = "operations"  # TeamA - 성능 분석, 비용 최적화, 스케일링
    SECURITY = "security"  # TeamB - 보안 스캔, 컴플라이언스 검증
    DEPLOYMENT = "deployment"  # TeamC - 배포, GitOps, 로그 분석
    GITOPS = "gitops"  # GitOps workflow management
    ROLLBACK = "rollback"  # Rollback strategies and execution
    LOG_ANALYSIS = "log_analysis"  # Log analysis and troubleshooting
    MONITORING = "monitoring"  # Monitoring and health checks
    
    # TeamB Security 전용 세분화된 작업 유형
    COMPLIANCE = "compliance"  # 컴플라이언스 검증 (CIS, NSA, PCI-DSS)
    VULNERABILITY_MANAGEMENT = "vulnerability_management"  # CVE 스캔 및 취약점 관리
    POLICY_MANAGEMENT = "policy_management"  # 보안 정책 관리 및 배포
    
    MIXED = "mixed"  # 여러 팀 협업 필요


# K8sTaskType ↔ TaskType 매핑 함수들
def k8s_task_to_base_task(k8s_task: K8sTaskType) -> TaskType:
    """K8sTaskType을 TaskType으로 변환."""
    mapping = {
        K8sTaskType.OPERATIONS: TaskType.OPERATIONS,
        K8sTaskType.SECURITY: TaskType.SECURITY,
        K8sTaskType.DEPLOYMENT: TaskType.DEPLOYMENT,
        K8sTaskType.GITOPS: TaskType.DEPLOYMENT,
        K8sTaskType.ROLLBACK: TaskType.MAINTENANCE,
        K8sTaskType.LOG_ANALYSIS: TaskType.ANALYSIS,
        K8sTaskType.MONITORING: TaskType.MONITORING,
        # TeamB Security 세분화된 작업 유형 매핑
        K8sTaskType.COMPLIANCE: TaskType.SECURITY,
        K8sTaskType.VULNERABILITY_MANAGEMENT: TaskType.SECURITY,
        K8sTaskType.POLICY_MANAGEMENT: TaskType.SECURITY,
        K8sTaskType.MIXED: TaskType.MIXED,
    }
    return mapping[k8s_task]


def base_task_to_k8s_task(base_task: TaskType) -> Optional[K8sTaskType]:
    """TaskType을 K8sTaskType으로 변환 (K8s 관련만)."""
    mapping = {
        TaskType.OPERATIONS: K8sTaskType.OPERATIONS,
        TaskType.SECURITY: K8sTaskType.SECURITY,
        TaskType.DEPLOYMENT: K8sTaskType.DEPLOYMENT,  # Default for deployment tasks
        TaskType.ANALYSIS: K8sTaskType.LOG_ANALYSIS,
        TaskType.MONITORING: K8sTaskType.MONITORING,
        TaskType.MAINTENANCE: K8sTaskType.ROLLBACK,
        TaskType.MIXED: K8sTaskType.MIXED,
    }
    return mapping.get(base_task)


class K8sResourceType(Enum):
    """K8s 리소스 타입."""

    POD = "pod"
    DEPLOYMENT = "deployment"
    SERVICE = "service"
    CONFIGMAP = "configmap"
    SECRET = "secret"  # noqa: S105 # Kubernetes resource type, not a password
    NAMESPACE = "namespace"
    NODE = "node"
    PERSISTENT_VOLUME = "pv"
    INGRESS = "ingress"


class K8sSeverity(Enum):
    """K8s 이슈 심각도."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class K8sContext:
    """K8s 작업 컨텍스트."""

    namespace: Optional[str] = None
    cluster: Optional[str] = None
    resource_type: Optional[K8sResourceType] = None
    resource_name: Optional[str] = None
    time_range: Optional[Dict[str, str]] = None
    labels: Dict[str, str] = field(default_factory=dict)
    annotations: Dict[str, str] = field(default_factory=dict)


@dataclass
class K8sMetric:
    """K8s 메트릭 데이터."""

    name: str
    value: float
    unit: str
    resource_type: K8sResourceType
    resource_name: str
    namespace: str
    timestamp: datetime = field(default_factory=datetime.now)
    labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class K8sAgentResponse:
    """K8s 전용 에이전트 응답."""

    status: str  # success, error, warning
    agent_name: str
    task_type: K8sTaskType
    data: Dict[str, Any] = field(default_factory=dict)
    summary: str = ""
    recommendations: List[str] = field(default_factory=list)
    actions: List[Dict[str, Any]] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    execution_time: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)

    # K8s 전용 필드
    k8s_context: Optional[K8sContext] = None
    metrics: List[K8sMetric] = field(default_factory=list)
    resources_affected: List[Dict[str, str]] = field(default_factory=list)


@dataclass
class K8sRecommendation(Recommendation):
    """K8s 전용 권장사항."""

    resource_type: Optional[K8sResourceType] = None
    namespace: Optional[str] = None
    cluster: Optional[str] = None
    severity: K8sSeverity = K8sSeverity.MEDIUM
    kubectl_commands: List[str] = field(default_factory=list)
    manifest_changes: List[Dict[str, Any]] = field(default_factory=list)
    estimated_impact: Dict[str, Any] = field(default_factory=dict)


@dataclass
class K8sVulnerability:
    """보안 취약점 정보 (TeamB 전용)."""

    cve_id: str
    severity: K8sSeverity
    image: str
    package: str
    version: str
    fixed_version: Optional[str] = None
    description: str = ""
    namespace: str = ""
    pod_name: str = ""


@dataclass
class K8sDeployment:
    """배포 정보 (TeamC 전용)."""

    name: str
    namespace: str
    image: str
    replicas: int
    status: str
    creation_time: datetime
    last_updated: datetime
    strategy: str = "RollingUpdate"
    labels: Dict[str, str] = field(default_factory=dict)
    annotations: Dict[str, str] = field(default_factory=dict)


@dataclass
class K8sLogAnalysis:
    """로그 분석 결과 (TeamC 전용)."""

    namespace: str
    pod_name: str
    container: str
    error_count: int
    warning_count: int
    critical_errors: List[str] = field(default_factory=list)
    patterns: List[Dict[str, Any]] = field(default_factory=list)
    time_range: Dict[str, str] = field(default_factory=dict)


def create_k8s_agent_response(
    agent_name: str,
    status: str = "success",
    task_type: K8sTaskType = K8sTaskType.OPERATIONS,
    summary: str = "",
    data: Optional[Dict[str, Any]] = None,
    k8s_context: Optional[K8sContext] = None,
    recommendations: Optional[List[str]] = None,
    actions: Optional[List[Dict[str, Any]]] = None,
    metrics: Optional[List[K8sMetric]] = None,
    resources_affected: Optional[List[Dict[str, str]]] = None,
) -> K8sAgentResponse:
    """K8s 에이전트 응답 생성 유틸리티."""
    return K8sAgentResponse(
        status=status,
        agent_name=agent_name,
        task_type=task_type,
        summary=summary,
        data=data or {},
        k8s_context=k8s_context,
        recommendations=recommendations or [],
        actions=actions or [],
        metrics=metrics or [],
        resources_affected=resources_affected or [],
        timestamp=datetime.now(),
    )


# K8s 도메인 키워드 매핑
K8S_DOMAIN_KEYWORDS = {
    K8sTaskType.OPERATIONS: [
        # 성능 관련
        "CPU",
        "cpu",
        "메모리",
        "memory",
        "성능",
        "performance",
        "느려",
        "slow",
        "부하",
        "load",
        "사용률",
        "usage",
        "리소스",
        "resource",
        "용량",
        "capacity",
        # 비용 관련
        "비용",
        "cost",
        "절약",
        "save",
        "최적화",
        "optimize",
        "유휴",
        "idle",
        "낭비",
        "waste",
        "효율",
        "efficiency",
        # 스케일링 관련
        "스케일",
        "scale",
        "확장",
        "expand",
        "축소",
        "shrink",
        "오토스케일링",
        "autoscaling",
        "HPA",
        "VPA",
        "replicas",
        "레플리카",
    ],
    K8sTaskType.SECURITY: [
        # 보안 스캔
        "취약점",
        "vulnerability",
        "CVE",
        "보안",
        "security",
        "스캔",
        "scan",
        "위험",
        "risk",
        "공격",
        "attack",
        # 컴플라이언스
        "정책",
        "policy",
        "규정",
        "compliance",
        "RBAC",
        "권한",
        "permission",
        "인증",
        "authentication",
        "인가",
        "authorization",
        # 이미지 보안
        "이미지",
        "image",
        "컨테이너",
        "container",
        "registry",
        "레지스트리",
    ],
    K8sTaskType.DEPLOYMENT: [
        # 배포 관련
        "배포",
        "deploy",
        "deployment",
        "release",
        "릴리스",
        "출시",
        "롤백",
        "rollback",
        "롤아웃",
        "rollout",
        # GitOps
        "ArgoCD",
        "GitOps",
        "sync",
        "동기화",
        "git",
        "repository",
        "레포지토리",
        # 로그 분석
        "로그",
        "log",
        "에러",
        "error",
        "오류",
        "장애",
        "failure",
        "문제",
        "issue",
        "디버그",
        "debug",
        "모니터링",
        "monitoring",
    ],
    # TeamB Security 세분화된 작업 유형 키워드
    K8sTaskType.COMPLIANCE: [
        # 컴플라이언스 전용
        "컴플라이언스",
        "compliance",
        "규정",
        "regulation",
        "표준",
        "standard",
        "CIS",
        "NSA",
        "MITRE",
        "PCI-DSS",
        "SOC2",
        "GDPR",
        "HIPAA",
        "감사",
        "audit",
        "인증서",
        "certificate",
        "준수",
        "adherence",
    ],
    K8sTaskType.VULNERABILITY_MANAGEMENT: [
        # 취약점 관리 전용
        "CVE",
        "취약점",
        "vulnerability",
        "패치",
        "patch",
        "업데이트",
        "update",
        "보안패치",
        "security patch",
        "CVSS",
        "스코어",
        "score",
        "심각도",
        "severity",
        "위험도",
        "risk level",
        "스캔",
        "scan",
        "검색",
        "search",
    ],
    K8sTaskType.POLICY_MANAGEMENT: [
        # 정책 관리 전용
        "정책",
        "policy",
        "규칙",
        "rule",
        "PSP",
        "Pod Security Policy",
        "네트워크 정책",
        "network policy",
        "RBAC",
        "역할",
        "role",
        "권한",
        "permission",
        "바인딩",
        "binding",
        "서비스계정",
        "service account",
        "클러스터 역할",
        "cluster role",
    ],
}