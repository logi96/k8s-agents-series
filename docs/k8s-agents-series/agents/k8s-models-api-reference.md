# K8s Intelligent Operations System - API Reference

> **K8s 지능형 운영 시스템** - 데이터 모델 및 API 레퍼런스  
> 실제 구현된 클래스, 메서드, 데이터 모델의 완전한 API 문서

## 📖 문서 네비게이션

- [K8s Base Agent](01-master-orchestrator.md)
- [Operations Agent](02-ops-agent.md) 
- [Security Agent](03-security-agent.md)
- [Deployment Agent](04-deployment-agent.md)
- **[API Reference](k8s-models-api-reference.md)** ← 현재 문서

---

## 1. 데이터 모델 (K8s Models)

### 1.1 K8sTaskType (작업 유형)

```python
class K8sTaskType(Enum):
    """K8s 도메인 전용 작업 유형."""
    
    OPERATIONS = "operations"  # TeamA - 성능 분석, 비용 최적화, 스케일링
    SECURITY = "security"      # TeamB - 보안 스캔, 컴플라이언스 검증
    DEPLOYMENT = "deployment"  # TeamC - 배포, GitOps, 로그 분석
    MIXED = "mixed"           # 여러 팀 협업 필요
```

**사용 예시:**
```python
from agents.shared.k8s_models import K8sTaskType

# 작업 유형 확인
task_type = K8sTaskType.OPERATIONS
print(task_type.value)  # "operations"

# TaskType 변환
from agents.shared.k8s_models import k8s_task_to_base_task
base_task = k8s_task_to_base_task(K8sTaskType.SECURITY)
```

### 1.2 K8sResourceType (리소스 타입)

```python
class K8sResourceType(Enum):
    """K8s 리소스 타입."""
    
    POD = "pod"
    DEPLOYMENT = "deployment"
    SERVICE = "service"
    CONFIGMAP = "configmap"
    SECRET = "secret"
    NAMESPACE = "namespace"
    NODE = "node"
    PERSISTENT_VOLUME = "pv"
    INGRESS = "ingress"
```

### 1.3 K8sSeverity (심각도)

```python
class K8sSeverity(Enum):
    """K8s 이슈 심각도."""
    
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
```

### 1.4 K8sContext (작업 컨텍스트)

```python
@dataclass
class K8sContext:
    """K8s 작업 컨텍스트."""
    
    namespace: str | None = None
    cluster: str | None = None
    resource_type: K8sResourceType | None = None
    resource_name: str | None = None
    time_range: dict[str, str] | None = None
    labels: dict[str, str] = field(default_factory=dict)
    annotations: dict[str, str] = field(default_factory=dict)
```

**사용 예시:**
```python
from agents.shared.k8s_models import K8sContext, K8sResourceType

# 컨텍스트 생성
context = K8sContext(
    namespace="k8s-ops-dev",
    cluster="docker-desktop",
    resource_type=K8sResourceType.POD,
    resource_name="redis-test",
    labels={"app": "redis", "tier": "cache"}
)
```

### 1.5 K8sMetric (메트릭 데이터)

```python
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
    labels: dict[str, str] = field(default_factory=dict)
```

**사용 예시:**
```python
from agents.shared.k8s_models import K8sMetric, K8sResourceType
from datetime import datetime

# CPU 메트릭 생성
cpu_metric = K8sMetric(
    name="cpu_usage_percent",
    value=75.5,
    unit="percent",
    resource_type=K8sResourceType.POD,
    resource_name="redis-test",
    namespace="k8s-ops-dev",
    labels={"container": "redis"}
)
```

### 1.6 K8sAgentResponse (에이전트 응답)

```python
@dataclass
class K8sAgentResponse:
    """K8s 전용 에이전트 응답."""
    
    status: str  # success, error, warning
    agent_name: str
    task_type: K8sTaskType
    data: dict[str, Any] = field(default_factory=dict)
    summary: str = ""
    recommendations: list[str] = field(default_factory=list)
    actions: list[dict[str, Any]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    execution_time: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)
    
    # K8s 전용 필드
    k8s_context: K8sContext | None = None
    metrics: list[K8sMetric] = field(default_factory=list)
    resources_affected: list[dict[str, str]] = field(default_factory=list)
```

**응답 생성 유틸리티:**
```python
from agents.shared.k8s_models import create_k8s_agent_response

response = create_k8s_agent_response(
    agent_name="k8s-ops-agent",
    status="success",
    task_type=K8sTaskType.OPERATIONS,
    summary="CPU 사용률 분석 완료",
    data={"avg_cpu": 45.2, "max_cpu": 78.1},
    k8s_context=context,
    metrics=[cpu_metric]
)
```

---

## 2. K8sBaseAgent API

### 2.1 클래스 정의

```python
class K8sBaseAgent(BaseAgent):
    """K8s 전용 BaseAgent.
    
    모든 K8s 에이전트(TeamA, TeamB, TeamC)가 상속받는 기본 클래스입니다.
    K8s 도메인에 특화된 공통 기능과 표준 응답 형식을 제공합니다.
    """
```

### 2.2 초기화

```python
def __init__(self, name: str, capabilities: list[K8sTaskType]) -> None:
    """Initialize K8s BaseAgent with name and capabilities.
    
    Args:
        name: 에이전트 이름
        capabilities: K8s 작업 능력 목록
    """
```

**사용 예시:**
```python
from agents.shared.k8s_base_agent import K8sBaseAgent
from agents.shared.k8s_models import K8sTaskType

class MyK8sAgent(K8sBaseAgent):
    def __init__(self):
        super().__init__(
            name="my-k8s-agent",
            capabilities=[K8sTaskType.OPERATIONS, K8sTaskType.SECURITY]
        )
```

### 2.3 핵심 메서드

#### 2.3.1 process() - 추상 메서드

```python
@abstractmethod
async def process(
    self, query: str, context: dict[str, Any] | None = None
) -> AgentResponse:
    """K8s 쿼리 처리 (하위 클래스에서 구현).
    
    Args:
        query: 사용자의 자연어 쿼리
        context: K8s 컨텍스트 (namespace, cluster 등)
        
    Returns:
        AgentResponse: 표준화된 응답 (실제로는 K8sAgentResponse)
    """
```

#### 2.3.2 health_check() - 헬스체크

```python
async def health_check(self) -> K8sAgentResponse:
    """K8s 에이전트 헬스체크.
    
    Returns:
        K8sAgentResponse: 에이전트 상태 정보
    """
```

**사용 예시:**
```python
agent = MyK8sAgent()
health = await agent.health_check()
print(f"Agent status: {health.status}")
print(f"Capabilities: {health.data['capabilities']}")
```

#### 2.3.3 extract_k8s_context() - 컨텍스트 추출

```python
def extract_k8s_context(
    self, query: str, context: dict[str, Any] | None = None
) -> K8sContext:
    """쿼리에서 K8s 컨텍스트 추출.
    
    Args:
        query: 사용자 쿼리
        context: 추가 컨텍스트
        
    Returns:
        K8sContext: 추출된 K8s 컨텍스트
    """
```

**사용 예시:**
```python
# 쿼리에서 자동 컨텍스트 추출
query = "Show me pods in kube-system namespace"
context = agent.extract_k8s_context(query)
print(f"Extracted namespace: {context.namespace}")  # "kube-system"
```

#### 2.3.4 create_k8s_metric() - 메트릭 생성

```python
def create_k8s_metric(
    self,
    name: str,
    value: float,
    unit: str,
    resource_name: str,
    namespace: str | None = None,
) -> K8sMetric:
    """K8s 메트릭 생성 유틸리티."""
```

#### 2.3.5 validate_k8s_response() - 응답 검증

```python
def validate_k8s_response(self, response: K8sAgentResponse) -> bool:
    """K8s 응답 형식 검증.
    
    Args:
        response: 검증할 K8s 응답
        
    Returns:
        bool: 검증 성공 여부
    """
```

#### 2.3.6 handle_k8s_error() - 에러 처리

```python
async def handle_k8s_error(
    self,
    error: Exception,
    operation: str = "unknown",
    context: K8sContext | None = None,
) -> K8sAgentResponse:
    """K8s 에러 처리.
    
    Args:
        error: 발생한 예외
        operation: 수행 중이던 작업명
        context: K8s 컨텍스트
        
    Returns:
        K8sAgentResponse: 에러 응답
    """
```

### 2.4 유틸리티 메서드

```python
def can_handle_k8s_task(self, task_type: K8sTaskType) -> bool:
    """K8s 작업 처리 가능 여부 확인."""

def log_k8s_operation(
    self,
    operation: str,
    resource: str | None = None,
    namespace: str | None = None,
    status: str = "started",
    **kwargs: Any,
) -> None:
    """K8s 작업 로깅."""

def get_k8s_stats(self) -> dict[str, Any]:
    """K8s 에이전트 통계."""
```

---

## 3. K8sMasterOrchestrator API

### 3.1 클래스 정의

```python
class K8sMasterOrchestrator:
    """K8s 전용 마스터 오케스트레이터.
    
    K8s 도메인에 특화된 에이전트 오케스트레이션을 제공합니다.
    자연어 쿼리를 분석하여 TeamA(Operations), TeamB(Security), TeamC(Deployment)
    에이전트들로 적절히 라우팅합니다.
    """
```

### 3.2 초기화

```python
def __init__(self) -> None:
    """Initialize K8s Master Orchestrator."""
```

### 3.3 핵심 메서드

#### 3.3.1 register_agent() - 에이전트 등록

```python
def register_agent(self, agent: K8sBaseAgent, team: str = "TeamA") -> None:
    """K8s 에이전트 등록.
    
    Args:
        agent: 등록할 K8s 에이전트
        team: 소속 팀 (TeamA, TeamB, TeamC)
    """
```

#### 3.3.2 process() - 쿼리 처리

```python
async def process(
    self,
    query: str,
    context: dict[str, Any] | None = None,
    execute: bool = False,
    auto_approve: bool = False
) -> dict[str, Any]:
    """K8s 쿼리 처리.
    
    Args:
        query: 사용자의 자연어 K8s 쿼리
        context: K8s 컨텍스트 (namespace, cluster 등)
        execute: 권장사항 자동 실행 여부
        auto_approve: 실행 시 자동 승인 여부
        
    Returns:
        처리 결과 딕셔너리
    """
```

**사용 예시:**
```python
orchestrator = K8sMasterOrchestrator()

# 에이전트 등록
orchestrator.register_agent(ops_agent, "TeamA")
orchestrator.register_agent(security_agent, "TeamB")

# 쿼리 처리
result = await orchestrator.process(
    query="Analyze CPU usage in k8s-ops-dev namespace",
    context={"namespace": "k8s-ops-dev"}
)
```

#### 3.3.3 get_agent_by_capability() - 능력별 에이전트 조회

```python
def get_agent_by_capability(self, task_type: K8sTaskType) -> list[str]:
    """작업 유형별 에이전트 조회.
    
    Args:
        task_type: K8s 작업 유형
        
    Returns:
        list[str]: 해당 작업을 처리할 수 있는 에이전트 이름 목록
    """
```

#### 3.3.4 validate_setup() - 설정 검증

```python
def validate_setup(self) -> dict[str, Any]:
    """K8s 설정 검증.
    
    Returns:
        dict: 검증 결과
            - status: "success" | "warning" | "error"
            - checks: 개별 검사 결과
            - warnings: 경고 목록
            - errors: 에러 목록
    """
```

---

## 4. KubernetesMCPClient API

### 4.1 클래스 정의

```python
class KubernetesMCPClient:
    """Kubernetes MCP 서버 클라이언트.
    
    config/mcp-servers.json에 구성된 kubernetes-mcp-server와 통신하여
    K8s 클러스터 작업을 수행합니다.
    """
```

### 4.2 핵심 메서드

#### 4.2.1 test_connection() - 연결 테스트

```python
async def test_connection(self) -> dict[str, Any]:
    """MCP 서버 연결 테스트.
    
    Returns:
        dict: 연결 상태
            - status: "connected" | "failed"
            - server_path: MCP 서버 경로
            - available_tools: 사용 가능한 도구 목록
            - version: 서버 버전
    """
```

#### 4.2.2 list_pods() - Pod 목록 조회

```python
async def list_pods(self, namespace: str = "default") -> dict[str, Any]:
    """네임스페이스의 Pod 목록 조회.
    
    Args:
        namespace: 대상 네임스페이스
        
    Returns:
        dict: Pod 목록 결과
            - status: "success" | "error"
            - namespace: 네임스페이스
            - pods: Pod 목록
    """
```

#### 4.2.3 get_pod_logs() - Pod 로그 조회

```python
async def get_pod_logs(
    self, pod_name: str, namespace: str = "default", lines: int = 100
) -> dict[str, Any]:
    """Pod 로그 조회.
    
    Args:
        pod_name: Pod 이름
        namespace: 네임스페이스
        lines: 조회할 로그 라인 수
        
    Returns:
        dict: 로그 조회 결과
    """
```

#### 4.2.4 apply_manifest() - 매니페스트 적용

```python
async def apply_manifest(
    self, manifest_content: str, namespace: str = "default"
) -> dict[str, Any]:
    """K8s 매니페스트 적용.
    
    Args:
        manifest_content: YAML 매니페스트 내용
        namespace: 대상 네임스페이스
        
    Returns:
        dict: 적용 결과
    """
```

#### 4.2.5 get_cluster_info() - 클러스터 정보 조회

```python
async def get_cluster_info(self) -> dict[str, Any]:
    """클러스터 정보 조회.
    
    Returns:
        dict: 클러스터 정보
            - status: "success" | "error"
            - cluster_info: 노드 및 네임스페이스 정보
    """
```

---

## 5. 도메인 키워드 매핑

### 5.1 K8S_DOMAIN_KEYWORDS

```python
K8S_DOMAIN_KEYWORDS = {
    K8sTaskType.OPERATIONS: [
        # 성능 관련
        "CPU", "cpu", "메모리", "memory", "성능", "performance",
        "느려", "slow", "부하", "load", "사용률", "usage",
        # 비용 관련  
        "비용", "cost", "절약", "save", "최적화", "optimize",
        # 스케일링 관련
        "스케일", "scale", "확장", "expand", "축소", "shrink"
    ],
    K8sTaskType.SECURITY: [
        # 보안 스캔
        "취약점", "vulnerability", "CVE", "보안", "security",
        "스캔", "scan", "위험", "risk",
        # 컴플라이언스
        "정책", "policy", "규정", "compliance", "RBAC"
    ],
    K8sTaskType.DEPLOYMENT: [
        # 배포 관련
        "배포", "deploy", "deployment", "release", "릴리스",
        "롤백", "rollback", "롤아웃", "rollout",
        # GitOps
        "ArgoCD", "GitOps", "sync", "동기화",
        # 로그 분석
        "로그", "log", "에러", "error", "오류", "장애"
    ]
}
```

---

## 6. 사용 패턴 및 예시

### 6.1 기본 에이전트 구현

```python
from agents.shared.k8s_base_agent import K8sBaseAgent
from agents.shared.k8s_models import *
from agents.shared.mcp_client import get_mcp_manager_sync

class OperationsAgent(K8sBaseAgent):
    def __init__(self):
        super().__init__(
            name="k8s-ops-agent", 
            capabilities=[K8sTaskType.OPERATIONS]
        )
        
    async def process(self, query: str, context: dict[str, Any] | None = None):
        try:
            # 컨텍스트 추출
            k8s_context = self.extract_k8s_context(query, context)
            
            # MCP 클라이언트로 실제 작업 수행
            mcp_manager = get_mcp_manager_sync()
            k8s_client = mcp_manager.get_kubernetes_client()
            
            # Pod 목록 조회
            pods_result = await k8s_client.list_pods(k8s_context.namespace)
            
            if pods_result["status"] == "success":
                pods = pods_result["pods"]
                
                # 메트릭 생성
                pod_count_metric = self.create_k8s_metric(
                    name="pod_count",
                    value=len(pods),
                    unit="count",
                    resource_name="cluster",
                    namespace=k8s_context.namespace
                )
                
                return create_k8s_agent_response(
                    agent_name=self.name,
                    status="success",
                    task_type=K8sTaskType.OPERATIONS,
                    summary=f"Found {len(pods)} pods in {k8s_context.namespace}",
                    data={"pods": pods, "total_count": len(pods)},
                    k8s_context=k8s_context,
                    metrics=[pod_count_metric]
                )
            else:
                return await self.handle_k8s_error(
                    Exception(pods_result.get("error", "Unknown error")),
                    operation="list_pods",
                    context=k8s_context
                )
                
        except Exception as e:
            return await self.handle_k8s_error(e, "process_query", k8s_context)
```

### 6.2 오케스트레이터 사용

```python
from agents.shared.k8s_master_orchestrator import K8sMasterOrchestrator

async def main():
    # 오케스트레이터 초기화
    orchestrator = K8sMasterOrchestrator()
    
    # 에이전트들 등록
    ops_agent = OperationsAgent()
    orchestrator.register_agent(ops_agent, "TeamA")
    
    # 설정 검증
    validation = orchestrator.validate_setup()
    if validation["status"] == "error":
        print(f"Setup errors: {validation['errors']}")
        return
    
    # 쿼리 처리
    result = await orchestrator.process(
        query="k8s-ops-dev 네임스페이스의 Pod 성능을 분석해줘",
        context={"namespace": "k8s-ops-dev"}
    )
    
    print(f"Result: {result['status']}")
    print(f"Agent used: {result.get('agent_used')}")
```

---

## 문서 메타데이터

- **작성일**: 2025-08-04
- **버전**: v1.0 (실제 구현 기반)
- **검증 상태**: 모든 API가 실제 구현과 일치
- **대상 독자**: K8s 에이전트 개발자, API 사용자
- **예상 읽기 시간**: 25분

---