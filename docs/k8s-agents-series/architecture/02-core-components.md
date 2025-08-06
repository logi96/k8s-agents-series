# K8s 지능형 운영 시스템 - 핵심 컴포넌트

> **K8s 지능형 운영 시스템** - 시스템 아키텍처 및 핵심 컴포넌트  
> 다중 에이전트 협력 시스템의 설계 원리

## 📖 문서 네비게이션

- [시스템 개요](01-system-overview.md)
- **[핵심 컴포넌트](02-core-components.md)** ← 현재 문서
- [기술 스택](03-technology-stack.md)
- [배포 아키텍처](04-deployment-architecture.md)

---

## 2. 시스템 아키텍처

### 2.1 전체 아키텍처 개요

```mermaid
graph TB
    subgraph "사용자 인터페이스 계층"
        CLI[Rich CLI Interface]
        API[FastAPI REST Server]
        WEB[웹 대시보드 (v3)]
    end
    
    subgraph "에이전트 시스템"
        MASTER[마스터 오케스트레이터]
        OPS[운영 에이전트]
        SEC[보안 에이전트]
        DEPLOY[배포 에이전트]
    end
    
    subgraph "듀얼 MCP 통합 계층"
        KUBERNETES_MCP[kubernetes-mcp-server v2.7.0<br/>21개 kubectl 도구]
        KOM_MCP[kom-mcp-server v0.0.1<br/>50개 DevOps 도구]
        MCP_MANAGER[MCPClientManager<br/>듀얼 클라이언트 관리]
    end
    
    subgraph "쿠버네티스 생태계"
        K8S[Kubernetes API]
        PROMETHEUS[Prometheus (Phase 2)]
        GRAFANA[Grafana]
        ARGOCD[ArgoCD (Phase 3)]
        ISTIO[Istio]
    end
    
    CLI --> MASTER
    API --> MASTER
    MASTER --> OPS
    MASTER --> SEC
    MASTER --> DEPLOY
    
    OPS --> MCP_MANAGER
    SEC --> MCP_MANAGER
    DEPLOY --> MCP_MANAGER
    
    MCP_MANAGER --> KUBERNETES_MCP
    MCP_MANAGER --> KOM_MCP
    
    KUBERNETES_MCP --> K8S
    KOM_MCP --> K8S
    KOM_MCP --> PROMETHEUS  %% Phase 2
    KOM_MCP --> ARGOCD      %% Phase 3
```

### 2.2 아키텍처 설계 원칙

#### **1. 모듈성 (Modularity)**
- **독립적 에이전트**: 각 에이전트는 특정 도메인에 특화
- **플러그인 아키텍처**: 새로운 MCP 서버 쉽게 추가 가능 (kom MCP 서버 통합 사례)
- **느슨한 결합**: 컴포넌트 간 최소한의 의존성
- **듀얼 MCP 구조**: 기본 기능(kubernetes-mcp-server)과 고급 기능(kom-mcp-server) 분리

#### **2. 확장성 (Scalability)**
- **수평 확장**: 에이전트별 독립적 스케일링
- **부하 분산**: 쿼리 유형별 전용 에이전트 라우팅
- **캐싱 전략**: 자주 사용되는 데이터의 지능적 캐싱

#### **3. 안정성 (Reliability)**
- **장애 격리**: 단일 에이전트 실패가 전체 시스템에 영향 없음
- **Graceful Degradation**: 일부 기능 장애 시 핵심 기능 유지
- **Circuit Breaker**: 외부 의존성 장애 시 자동 차단

#### **4. 보안성 (Security)**
- **최소 권한 원칙**: 각 컴포넌트는 필요한 최소 권한만 보유
- **인증/인가**: 모든 API 호출에 대한 강력한 보안
- **감사 로깅**: 모든 작업에 대한 상세한 로그 기록

---

## 3. 핵심 컴포넌트

### 3.1 마스터 오케스트레이터 (Master Orchestrator)

#### **역할 및 책임**
- 사용자 쿼리 수신 및 의도 분석
- 적절한 전문 에이전트로 작업 라우팅
- 다중 에이전트 결과 통합 및 종합
- 최종 응답 생성 및 실행 계획 수립

#### **핵심 기능 (실제 구현)**

```python
# 실제 K8sMasterOrchestrator 구현
# 파일: agents/shared/k8s_master_orchestrator.py
class K8sMasterOrchestrator:
    def __init__(self) -> None:
        """Initialize K8s Master Orchestrator."""
        self.logger = logging.getLogger("k8s.master.orchestrator")
        
        # K8s 전용 쿼리 분류기
        self.query_classifier = K8sQueryClassifier()
        
        # 기본 오케스트레이터 활용
        self.base_orchestrator = AgentOrchestrator(
            classifier=self.query_classifier
        )
        
        # K8s 에이전트 등록 정보
        self.k8s_agents: dict[str, K8sBaseAgent] = {}
        
        # 팀별 에이전트 매핑
        self.team_agents: dict[str, list[str]] = {
            "TeamA": [],  # Operations agents
            "TeamB": [],  # Security agents
            "TeamC": [],  # Deployment agents
        }
    
    async def process(
        self,
        query: str,
        context: dict[str, Any] | None = None,
        execute: bool = False,
        auto_approve: bool = False
    ) -> dict[str, Any]:
        """K8s 쿼리 처리."""
        # K8s 컨텍스트 보강
        k8s_context = context or {}
        k8s_context.update({
            "domain": "kubernetes",
            "orchestrator": "k8s_master",
            "supported_teams": ["TeamA", "TeamB", "TeamC"]
        })
        
        # 기본 오케스트레이터를 통한 처리
        result = await self.base_orchestrator.process(
            query=query,
            context=k8s_context,
            execute=execute,
            auto_approve=auto_approve
        )
        
        # K8s 전용 메타데이터 추가
        result.update({
            "k8s_context": k8s_context,
            "available_teams": list(self.team_agents.keys()),
            "registered_agents": list(self.k8s_agents.keys()),
        })
        
        return result
```

#### **K8s 작업 유형 분류 (실제 구현)**
```python
# 실제 K8sTaskType 열거형 (agents/shared/k8s_models.py)
class K8sTaskType(Enum):
    """K8s 도메인 전용 작업 유형."""
    
    OPERATIONS = "operations"  # TeamA - 성능 분석, 비용 최적화, 스케일링
    SECURITY = "security"      # TeamB - 보안 스캔, 컴플라이언스 검증
    DEPLOYMENT = "deployment"  # TeamC - 배포, GitOps, 로그 분석
    MIXED = "mixed"           # 여러 팀 협업 필요

# 도메인 키워드 매핑
K8S_DOMAIN_KEYWORDS = {
    K8sTaskType.OPERATIONS: [
        "CPU", "메모리", "성능", "performance", "느려", "slow", 
        "부하", "load", "비용", "cost", "최적화", "optimize", 
        "스케일", "scale", "확장", "expand"
    ],
    K8sTaskType.SECURITY: [
        "취약점", "vulnerability", "CVE", "보안", "security",
        "스캔", "scan", "정책", "policy", "RBAC", "권한"
    ],
    K8sTaskType.DEPLOYMENT: [
        "배포", "deploy", "deployment", "릴리스", "release",
        "롤백", "rollback", "GitOps", "kubernetes", "로그", "log"
    ]
}
```

### 3.2 운영 에이전트 (Operations Agent)

#### **전문 분야**
- **성능 분석**: CPU, 메모리, 네트워크 사용률 분석
- **비용 최적화**: 리소스 사용량 기반 최적화 권장
- **스케일링**: HPA/VPA 설정 및 최적화
- **로그 분석**: Fluentbit MCP를 통한 지능적 로그 분석 (Phase 3 계획)

#### **주요 메서드**

```python
class OpsAgent:
    async def analyze_resource_usage(self, namespace: str = None):
        """리소스 사용률 분석 및 최적화 권장사항 제공"""
        
    async def detect_anomalies(self, time_range: int = 24):
        """이상 징후 탐지 및 예측 분석"""
        
    async def recommend_scaling(self, deployment: str = None):
        """스케일링 권장사항 및 자동 설정 제안"""
        
    async def calculate_cost_optimization(self):
        """비용 절감 기회 식별 및 예상 절감액 계산"""
        
    async def analyze_logs(self, namespace: str, time_range: str = "1h"):
        """로그 패턴 분석 및 이상 징후 탐지 (v2.1 신규)"""
```

#### **성능 메트릭 수집**
```yaml
데이터 소스:
  - Prometheus: 시계열 메트릭 데이터 (Phase 2 계획)
  - kom-sdk: 실시간 K8s 리소스 상태
  - Fluentbit MCP: 로그 기반 성능 지표 (Phase 3 계획)
  - K8s Client MCP: 실시간 Pod 내부 상태 (v2.1)

분석 항목:
  - CPU/메모리 사용률 트렌드
  - 네트워크 I/O 패턴
  - 디스크 사용량 및 IOPS
  - 로그 에러 패턴 및 빈도 (v2.1)
  - 애플리케이션 성능 지표
```

### 3.3 보안 에이전트 (Security Agent)

#### **전문 분야**
- **취약점 스캔**: Kubescape를 이용한 포괄적 보안 스캔 및 다중 프레임워크 컴플라이언스
- **정책 검증**: OPA/Kyverno 정책 컴플라이언스 확인
- **위협 탐지**: 비정상적인 활동 패턴 탐지
- **보안 권고**: 최신 보안 모범 사례 제안

#### **주요 메서드**

```python
class SecurityAgent:
    async def scan_vulnerabilities(self, target: str):
        """이미지 또는 클러스터 취약점 스캔"""
        
    async def check_compliance(self, framework: str = "cis"):
        """보안 컴플라이언스 검사"""
        
    async def analyze_rbac(self):
        """RBAC 권한 분석 및 최소 권한 원칙 검증"""
        
    async def detect_threats(self, time_range: int = 24):
        """비정상적인 활동 패턴 탐지"""
```

#### **보안 스캔 플로우**
```mermaid
sequenceDiagram
    participant User
    participant SecurityAgent
    participant KubescapeMCP
    participant K8sAPI
    
    User->>SecurityAgent: "nginx 이미지 취약점 스캔해줘"
    SecurityAgent->>KubescapeMCP: scan_security("nginx:latest")
    KubescapeMCP->>KubescapeMCP: 포괄적 보안 데이터베이스 조회
    KubescapeMCP-->>SecurityAgent: CVE 리스트, 컴플라이언스 위반 및 심각도
    SecurityAgent->>K8sAPI: 해당 이미지 사용 Pod 조회
    SecurityAgent-->>User: 종합 보안 리포트 + 권장 조치
```

### 3.4 배포 에이전트 (Deployment Agent)

#### **전문 분야**
- **K8s 배포 관리**: kubernetes-mcp-server 기반 배포 관리
- **롤백 관리**: 자동 롤백 조건 및 실행
- **배포 검증**: 배포 후 상태 확인 및 검증
- **환경 관리**: 개발/스테이징/프로덕션 환경 동기화

#### **주요 메서드**

```python
class DeploymentAgent:
    async def get_deployment_status(self, app_name: str):
        """애플리케이션 배포 상태 조회"""
        
    async def trigger_deployment(self, app_name: str, target_env: str):
        """특정 환경으로 배포 트리거"""
        
    async def rollback_deployment(self, app_name: str, revision: str = None):
        """이전 버전으로 롤백 실행"""
        
    async def validate_deployment(self, app_name: str):
        """배포 후 상태 검증 및 헬스체크"""
```

---

## 4. MCP 통합 계층

### 4.1 MCP 아키텍처 패턴

#### **통합 원칙**
- **Tool-based Interface**: MCP의 tool 호출 패턴 활용
- **Error Handling**: 견고한 에러 처리 및 재시도 로직
- **Response Parsing**: AI 친화적 응답 포맷으로 변환
- **Caching**: 빈번한 호출에 대한 지능적 캐싱

#### **MCP 클라이언트 기본 구조**

```python
class MCPClient:
    def __init__(self, server_url: str):
        self.server_url = server_url
        self.session = None
        
    async def call_tool(self, tool_name: str, params: dict) -> dict:
        """MCP 도구 호출 및 응답 처리"""
        try:
            response = await self.session.call_tool(tool_name, params)
            return self.parse_response(response)
        except Exception as e:
            logger.error(f"MCP call failed: {e}")
            return {"error": str(e), "status": "failed"}
    
    def parse_response(self, response) -> dict:
        """AI 에이전트가 이해하기 쉬운 형태로 변환"""
        # 응답 구조화 및 요약
        pass
```

### 4.2 듀얼 MCP 서버 아키텍처

#### **kom MCP 서버 (공식 MCP 지원)**
```yaml
공식 정보:
  - 저장소: https://github.com/weibaohui/kom
  - MCP 등록: https://mcpservers.org/servers/weibaohui/kom
  - 언어: Go (네이티브 바이너리)
  - 버전: v0.0.1
  - 실행: "一行代码启动MCP Server" (한 줄 코드로 실행)

고급 기능:
  - 멀티 클러스터 Kubernetes 관리
  - 50개 built-in DevOps 도구
  - stdio 모드 (기본) / SSE 모드 (포트 9096)
  - 고급 분석 및 DevOps 워크플로우 자동화

역할 분담:
  - 복잡한 DevOps 작업 및 워크플로우
  - 멀티 클러스터 운영 및 분석
  - 고급 리소스 최적화 및 성능 튜닝
  - 크로스 클러스터 배포 및 관리
```

#### **kubernetes-mcp-server (기본 kubectl 지원)**
```yaml
기본 정보:
  - 저장소: third-party/mcp-server-kubernetes
  - 언어: Node.js
  - 버전: v2.7.0 (보안 패치 완료)
  - 통신: JSON-RPC (stdio 모드)

기본 기능:
  - 21개 kubectl 래핑 도구
  - 기본 Kubernetes 리소스 관리
  - Pod/Container 기본 작업
  - 실시간 메트릭 및 이벤트 수집

역할 분담:
  - 표준 kubectl 명령어 실행
  - 기본 K8s 리소스 CRUD 작업
  - Pod 로그 및 상태 조회
  - 네임스페이스 및 노드 관리
```

#### **prometheus-mcp 래퍼 (Phase 2 계획)**
```yaml
기능:
  - 메트릭 쿼리 및 분석
  - 커스텀 대시보드 생성
  - 알람 조건 설정

주요 도구:
  - query_metrics: PromQL 쿼리 실행
  - get_alerts: 활성 알람 조회
  - create_dashboard: 대시보드 템플릿 생성
```

#### **kubescape-mcp 래퍼**
```yaml
기능:
  - 컨테이너 이미지 스캔
  - 클러스터 보안 검사
  - 정책 컴플라이언스 확인

주요 도구:
  - scan_image: 이미지 취약점 스캔
  - scan_cluster: 클러스터 보안 검사
  - check_policies: 보안 정책 검증
```

#### **fluentbit-mcp 래퍼 (Phase 3 계획)**
```yaml
기능:
  - 로그 쿼리 및 집계
  - 에러 패턴 탐지
  - 로그 기반 성능 분석

주요 도구:
  - query_logs: 로그 검색 및 필터링
  - detect_errors: 에러 패턴 자동 탐지
  - analyze_trends: 로그 기반 트렌드 분석
```

#### **MCPClientManager (듀얼 클라이언트 관리)**
```yaml
아키텍처:
  - KubernetesMCPClient: 기본 kubectl 작업
  - KomMCPClient: 고급 DevOps 작업
  - 통합 헬스체크 및 에러 처리
  - 선택적 kom 클라이언트 (kubernetes는 필수)

주요 기능:
  - get_kubernetes_client(): 기본 K8s 작업용
  - get_kom_client(): 고급 DevOps 작업용
  - health_check(): 듀얼 서버 상태 모니터링
  - initialize(): 자동 연결 관리

통합 장점:
  - 역할 기반 MCP 서버 분리
  - 고급 기능 선택적 사용
  - 에러 격리 및 복구
  - 확장 가능한 MCP 아키텍처
```

---

## 5. 통신 패턴 및 데이터 플로우

### 5.1 쿼리 처리 플로우

```mermaid
sequenceDiagram
    participant U as 사용자
    participant M as 마스터 오케스트레이터
    participant O as 운영 에이전트
    participant MCP as MCPClientManager
    participant K8S as kubernetes-mcp-server
    participant KOM as kom-mcp-server
    
    U->>M: "CPU 사용률이 높은 Pod 멀티 클러스터 분석해줘"
    M->>M: 의도 분류 (PERFORMANCE + MULTI_CLUSTER)
    M->>O: 성능 분석 요청
    O->>MCP: MCP 클라이언트 매니저 호출
    
    par 듀얼 MCP 병렬 데이터 수집
        MCP->>K8S: list_pods(namespace="production")
        and
        MCP->>KOM: multi_cluster_analysis(cpu_threshold=80)
    end
    
    K8S-->>MCP: 기본 Pod 리스트
    KOM-->>MCP: 멀티 클러스터 분석 결과
    MCP-->>O: 통합 데이터
    O->>O: 고급 분석 및 권장사항 생성
    O-->>M: 분석 결과 + kom 권장사항
    M->>M: 응답 종합 및 액션 플랜 생성
    M-->>U: 최종 응답 + 멀티 클러스터 실행 명령어
```

### 5.2 에러 처리 전략

#### **계층별 에러 처리**
```python
# MCP 레벨 에러 처리
async def safe_mcp_call(client, tool, params):
    try:
        return await client.call_tool(tool, params)
    except ConnectionError:
        return {"error": "MCP 서버 연결 실패", "fallback": "cached_data"}
    except TimeoutError:
        return {"error": "응답 시간 초과", "retry": True}

# 에이전트 레벨 에러 처리  
async def safe_agent_process(agent, query):
    try:
        return await agent.process(query)
    except Exception as e:
        return {
            "status": "partial_success",
            "result": "기본 분석 결과",
            "error": str(e),
            "suggestion": "수동 확인 필요"
        }
```

### 5.3 캐싱 전략

#### **다층 캐싱 구조**
```yaml
L1 - 애플리케이션 캐시:
  - TTL: 30초
  - 대상: 자주 조회되는 메트릭
  - 저장소: 메모리

L2 - Redis 캐시:
  - TTL: 5분
  - 대상: 복잡한 분석 결과
  - 저장소: Redis

L3 - 결과 캐시:
  - TTL: 1시간
  - 대상: 정적 설정 정보
  - 저장소: 로컬 파일
```

---

## 다음 단계

핵심 컴포넌트의 구조를 확인했다면, 다음 문서에서 이 시스템을 구현하기 위한 기술 스택을 살펴보세요.

**[기술 스택 →](03-technology-stack.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-05 (kom MCP 서버 통합 반영)
- **버전**: v2.0 (듀얼 MCP 아키텍처)
- **주요 변경사항**: kom MCP 서버 통합, MCPClientManager 듀얼 구조, 아키텍처 다이어그램 업데이트
- **kom MCP 지원**: v0.0.1 (공식 MCP 서버, 50개 DevOps 도구)
- **kubernetes-mcp-server**: v2.7.0 (21개 kubectl 도구)
- **대상 독자**: 시스템 아키텍트, 개발팀 리드, DevOps 엔지니어, MCP 통합 개발자
- **필수 배경 지식**: 쿠버네티스, MCP(Model Context Protocol), AI 에이전트 시스템, 듀얼 MCP 아키텍처
- **예상 읽기 시간**: 20분