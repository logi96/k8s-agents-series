# K8s 지능형 운영 시스템 - 기술 스택

> **K8s 지능형 운영 시스템** - 기술 스택 및 도구 선택  
> 검증된 기술들의 조합으로 안정성과 확장성 확보

## 📖 문서 네비게이션

- [시스템 개요](01-system-overview.md)
- [핵심 컴포넌트](02-core-components.md)
- **[기술 스택](03-technology-stack.md)** ← 현재 문서
- [배포 아키텍처](04-deployment-architecture.md)

---

## 3. 기술 스택 및 도구 선택

### 3.1 기술 선택 원칙

#### **1. 검증된 안정성 우선**
- 프로덕션 환경에서 검증된 성숙한 기술 선택
- 대규모 커뮤니티와 활발한 개발 생태계
- 장기적인 기술 지원 및 유지보수 가능성

#### **2. 상호 운용성 (Interoperability)**
- 기존 쿠버네티스 생태계와의 완벽한 호환성
- 표준 프로토콜 및 API 준수
- 점진적 도입이 가능한 아키텍처 설계

#### **3. 성능 및 확장성**
- 대용량 데이터 처리 능력
- 수평적 확장 지원
- 낮은 지연시간과 높은 처리량

#### **4. 개발 생산성**
- 풍부한 문서화 및 튜토리얼
- 강력한 개발 도구 및 디버깅 환경
- 빠른 프로토타이핑 및 반복 개발 지원

### 3.2 핵심 기술 스택

#### **언어 및 런타임**

**Python 3.11+**
```yaml
선택 이유:
  - AI/ML 생태계의 표준 언어
  - 풍부한 K8s 클라이언트 라이브러리
  - 빠른 프로토타이핑 및 개발 속도
  - Strands Agents SDK 네이티브 지원

주요 특징:
  - Type hints를 통한 정적 타입 검사
  - AsyncIO를 통한 비동기 처리
  - 풍부한 패키지 생태계 (PyPI)

사용 사례:
  - 모든 에이전트 구현
  - MCP 클라이언트 래퍼
  - API 서버 및 CLI 인터페이스
```

**uv Package Manager**
```yaml
선택 이유:
  - 기존 pip/poetry보다 10-100배 빠른 성능
  - Rust로 구현된 안정성과 속도
  - 모던 Python 프로젝트 관리 표준

주요 기능:
  - 고속 의존성 해결 및 설치
  - 가상환경 자동 관리
  - Lock 파일을 통한 재현 가능한 빌드
```

#### **AI 프레임워크**

**Strands Agents SDK 1.0.1**
```yaml
선택 이유:
  - 멀티 에이전트 시스템 전용 설계
  - MCP 프로토콜 네이티브 지원
  - 에이전트 간 통신 표준화
  - Claude Code와의 완벽한 통합

핵심 기능:
  - Agent 기본 클래스 및 라이프사이클 관리
  - 메시지 라우팅 및 상태 관리
  - 에러 처리 및 복구 메커니즘
  - 분산 에이전트 오케스트레이션

코드 예제:
```python
from strands_agents import Agent, AgentConfig

class OpsAgent(Agent):
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.tools = ["kom-sdk", "kubernetes-mcp-server"]
    
    async def process(self, message: str) -> str:
        # 에이전트 로직 구현
        return await self.analyze_and_respond(message)
```

**LLM 제공자 지원**
```yaml
Primary: AWS Bedrock
  - Claude 3 Sonnet/Haiku 모델
  - 엔터프라이즈급 보안 및 컴플라이언스
  - 대용량 처리 및 안정적인 서비스
  - 한국어 지원 우수

Secondary: OpenAI
  - GPT-4 및 GPT-3.5-turbo
  - 풍부한 API 기능
  - 백업 및 대안 LLM 제공자

Tertiary: Anthropic
  - Claude 모델 직접 접근
  - 최신 모델 빠른 접근
  - 연구 개발 목적
```

#### **웹 프레임워크**

**FastAPI 0.104.0+**
```yaml
선택 이유:
  - 자동 API 문서 생성 (OpenAPI/Swagger)
  - Type hints 기반 자동 검증
  - 높은 성능 (Starlette + Pydantic)
  - 비동기 처리 네이티브 지원

주요 기능:
  - 자동 요청/응답 검증
  - JWT 인증 지원
  - WebSocket 지원
  - 의존성 주입 시스템

구현 예제:
```python
from fastapi import FastAPI, Depends
from pydantic import BaseModel

app = FastAPI(title="K8s Operations API")

class QueryRequest(BaseModel):
    query: str
    context: dict = {}

@app.post("/api/v1/query")
async def process_query(
    request: QueryRequest,
    master: MasterOrchestrator = Depends(get_orchestrator)
):
    return await master.process(request.query)
```

#### **CLI 프레임워크**

**Rich + Typer**
```yaml
Rich (콘솔 출력):
  - 아름다운 터미널 출력
  - 프로그레스 바, 테이블, 구문 강조
  - 마크다운 렌더링 지원
  - 인터랙티브 프롬프트

Typer (CLI 인터페이스):
  - 직관적인 명령어 정의
  - 자동 도움말 생성
  - Type hints 기반 검증
  - 플러그인 아키텍처 지원

사용 예제:
```python
import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer()
console = Console()

@app.command()
def analyze(
    resource: str = typer.Argument(..., help="분석할 리소스 유형"),
    namespace: str = typer.Option("default", help="네임스페이스")
):
    """리소스 성능 분석을 수행합니다."""
    with console.status("분석 중..."):
        result = perform_analysis(resource, namespace)
    
    table = Table("리소스", "상태", "권장사항")
    for item in result:
        table.add_row(item.name, item.status, item.recommendation)
    
    console.print(table)
```

### 3.3 MCP 통합 기술

#### **MCP (Model Context Protocol)**
```yaml
버전: 최신 안정 버전
프로토콜: JSON-RPC 2.0 over WebSocket/HTTP
용도: AI 에이전트와 외부 도구 간 표준화된 통신

핵심 구성요소:
  - MCP Server: 도구 기능 제공
  - MCP Client: 에이전트에서 도구 호출
  - Transport Layer: 통신 프로토콜
  - Tool Registry: 사용 가능한 도구 목록

기본 구현:
```python
from mcp import Client, Server
import asyncio

class MCPToolClient:
    def __init__(self, server_url: str):
        self.client = Client(server_url)
    
    async def call_tool(self, tool_name: str, params: dict):
        async with self.client as session:
            result = await session.call_tool(tool_name, **params)
            return result.content
```

#### **주요 MCP 서버들**

**kom-sdk MCP 래퍼**
```yaml
기반 기술: kom-sdk (Kubernetes Operations Management)
기능: 쿠버네티스 리소스 관리 및 조회
프로토콜: gRPC over HTTP/2
성능: 대용량 클러스터 지원 (1000+ 노드)

제공 도구:
  - get_pods: Pod 상태 및 메트릭 조회
  - scale_deployment: 배포 스케일링 실행
  - get_events: 클러스터 이벤트 스트림
  - apply_manifest: YAML 매니페스트 적용
```

**prometheus-mcp 래퍼 (Phase 2 계획)**
```yaml
# TODO: Phase 2에서 구현 예정
기반 기술: Prometheus HTTP API
기능: 고급 메트릭 쿼리 및 분석
쿼리 언어: PromQL
데이터 형식: 시계열 데이터

Phase 2 예정 도구:
  - query: PromQL 쿼리 실행
  - query_range: 시간 범위 쿼리  
  - get_alerts: 활성 알림 조회
  - get_targets: 모니터링 대상 상태
```

**kubescape-mcp 래퍼**
```yaml
기반 기술: Kubescape Security Scanner
기능: 컨테이너 보안 스캔
데이터베이스: CVE, CWE, OVAL
업데이트: 일일 자동 업데이트

제공 도구:
  - scan_image: 컨테이너 이미지 스캔
  - scan_filesystem: 파일시스템 스캔
  - scan_repository: Git 저장소 스캔
  - get_policies: 보안 정책 조회
```

### 3.4 데이터 저장 및 캐싱

#### **메트릭 및 로그 저장**

**Prometheus (Phase 2 계획)**
```yaml
# TODO: Phase 2에서 고급 메트릭 분석을 위해 도입 예정
역할: 시계열 메트릭 저장소
성능: 초당 100만 샘플 처리
보존 기간: 15일 (고해상도), 1년 (다운샘플링)
쿼리: PromQL을 통한 강력한 분석

Phase 2 예정 구성:
  scrape_interval: 30s
  evaluation_interval: 30s
  retention: 15d
  storage.tsdb.retention.size: 50GB
```

**Redis (캐싱)**
```yaml
역할: 고성능 캐싱 및 세션 관리
메모리: 8GB (프로덕션 권장)
지속성: RDB + AOF 하이브리드
클러스터: 3-node 클러스터 구성

사용 사례:
  - LLM 응답 캐싱 (TTL: 1시간)
  - 자주 조회되는 메트릭 (TTL: 5분)
  - 세션 데이터 (TTL: 24시간)
  - 레이트 리미팅 카운터
```

#### **로그 관리 (v2.1 강화)**

**Fluentbit**
```yaml
역할: 로그 수집 및 처리
성능: 낮은 메모리 사용량 (<50MB)
처리량: 초당 100MB+ 로그 처리
형식: JSON, 구조화된 로그

MCP 통합:
  - 로그 쿼리 및 필터링
  - 에러 패턴 자동 탐지
  - 실시간 로그 스트리밍
  - 로그 기반 메트릭 생성
```

### 3.5 모니터링 및 관찰성

#### **메트릭 수집**

**Prometheus + Grafana**
```yaml
Prometheus:
  - 시계열 데이터베이스
  - Pull 기반 메트릭 수집
  - 강력한 쿼리 언어 (PromQL)
  - 알림 규칙 엔진

Grafana:
  - 시각화 대시보드
  - 알림 통합
  - 사용자 관리
  - 플러그인 생태계

통합 방식:
```python
from prometheus_client import Counter, Histogram, start_http_server

# 메트릭 정의
query_counter = Counter('k8s_ops_queries_total', 'Total queries processed')
query_duration = Histogram('k8s_ops_query_duration_seconds', 'Query processing time')

# 메트릭 서버 시작
start_http_server(8000)
```

#### **로깅**

**구조화된 로깅 (structlog)**
```yaml
형식: JSON 로그
필드: timestamp, level, message, context, trace_id
전송: stdout → Fluentbit → Elasticsearch
검색: Kibana 대시보드

로그 예제:
{
  "timestamp": "2025-08-03T10:30:00Z",
  "level": "INFO",
  "logger": "ops_agent",
  "message": "Resource analysis completed",
  "context": {
    "namespace": "production",
    "query_type": "performance",
    "duration": 2.34,
    "trace_id": "abc123"
  }
}
```

### 3.6 보안 및 인증

#### **인증 시스템**

**JWT (JSON Web Tokens)**
```yaml
구현: PyJWT + cryptography
알고리즘: RS256 (RSA 서명)
만료: 8시간 (액세스), 30일 (리프레시)
클레임: user_id, roles, permissions

토큰 구조:
```json
{
  "sub": "user123",
  "iat": 1691078400,
  "exp": 1691107200,
  "roles": ["ops-engineer", "security-analyst"],
  "permissions": ["read:metrics", "execute:scaling"]
}
```

#### **권한 관리**

**RBAC (Role-Based Access Control)**
```yaml
역할 정의:
  ops-engineer:
    - 성능 분석 및 스케일링
    - 로그 조회 및 분석
    - 기본 배포 작업

  security-analyst:
    - 보안 스캔 실행
    - 취약점 리포트 조회
    - 정책 컴플라이언스 확인

  admin:
    - 모든 권한
    - 시스템 설정 변경
    - 사용자 관리

K8s 통합:
  - ServiceAccount 기반 인증
  - ClusterRole 및 RoleBinding
  - NetworkPolicy를 통한 네트워크 격리
```

### 3.7 배포 및 컨테이너화

#### **컨테이너 기술**

**Docker**
```yaml
베이스 이미지: python:3.11-slim
멀티스테이지 빌드: 개발/프로덕션 분리
보안: 비루트 사용자 실행
크기 최적화: <500MB 최종 이미지

Dockerfile 예제:
```dockerfile
FROM python:3.11-slim AS builder
RUN pip install uv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen

FROM python:3.11-slim
RUN useradd -m -u 1000 k8sops
COPY --from=builder /app /app
USER k8sops
CMD ["uv", "run", "python", "-m", "k8s_ops"]
```

#### **오케스트레이션**

**Kubernetes 1.28+**
```yaml
최소 요구사항:
  - CPU: 2 cores
  - Memory: 4GB
  - Storage: 20GB

권장 사양:
  - CPU: 4 cores
  - Memory: 8GB
  - Storage: 50GB
  - Nodes: 3+ (HA 구성)

배포 방식:
  - Kustomize (기본 권장)
  - Helm Charts (엔터프라이즈)
  - ArgoCD GitOps (자동화)
```

### 3.8 개발 도구

#### **코드 품질**

**개발 환경**
```yaml
IDE: VS Code + Python Extension
Linting: Ruff (빠른 Python 린터)
Formatting: Black (코드 포맷터)
Type Checking: mypy (정적 타입 검사)
Testing: pytest + pytest-asyncio

Pre-commit 훅:
```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.1.4
    hooks:
      - id: ruff
  - repo: https://github.com/psf/black
    rev: 23.9.1
    hooks:
      - id: black
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.6.1
    hooks:
      - id: mypy
```

#### **테스팅 프레임워크**

**pytest + 확장 라이브러리**
```yaml
핵심 라이브러리:
  - pytest: 테스트 프레임워크
  - pytest-asyncio: 비동기 테스트 지원
  - pytest-cov: 코드 커버리지
  - pytest-mock: 모킹 지원
  - hypothesis: 속성 기반 테스트

테스트 구조:
  tests/
  ├── unit/          # 단위 테스트 (70%)
  ├── integration/   # 통합 테스트 (20%)
  ├── e2e/          # E2E 테스트 (10%)
  └── performance/   # 성능 테스트

예제:
```python
import pytest
from unittest.mock import AsyncMock
from k8s_ops_agent import OpsAgent

@pytest.mark.asyncio
async def test_ops_agent_analysis():
    # Given
    mock_mcp_client = AsyncMock()
    mock_mcp_client.call_tool.return_value = {"status": "success"}
    
    agent = OpsAgent({"kom": mock_mcp_client})
    
    # When
    result = await agent.analyze_resource_usage("default")
    
    # Then
    assert result["status"] == "success"
    mock_mcp_client.call_tool.assert_called_once()
```

---

## 4. 기술 스택 의사결정 매트릭스

### 4.1 주요 의사결정 포인트

| 기술 영역 | 후보 기술 | 선택된 기술 | 선택 이유 |
|----------|----------|------------|----------|
| **AI 프레임워크** | LangChain, Strands SDK, 자체 구현 | **Strands Agents SDK** | MCP 네이티브 지원, 멀티 에이전트 최적화 |
| **LLM 제공자** | OpenAI, Anthropic, AWS Bedrock | **AWS Bedrock** | 엔터프라이즈 보안, 안정성, 한국어 지원 |
| **웹 프레임워크** | Django, Flask, FastAPI | **FastAPI** | 성능, 자동 문서화, 타입 안전성 |
| **데이터베이스** | PostgreSQL, MongoDB, Redis | **Redis + Prometheus** | 캐싱 특화, 시계열 데이터 최적화 |
| **컨테이너화** | Docker, Podman | **Docker** | 생태계 성숙도, K8s 호환성 |
| **패키지 관리** | pip, poetry, uv | **uv** | 속도, 모던 기능, Rust 안정성 |

### 4.2 성능 벤치마크

#### **응답 시간 목표**
```yaml
쿼리 유형별 목표:
  간단한 조회: < 1초
  복잡한 분석: < 5초
  멀티 에이전트 협업: < 10초
  대용량 데이터 처리: < 30초

동시 처리:
  동시 사용자: 50명
  초당 쿼리: 100개
  메모리 사용량: < 1GB per agent
```

#### **확장성 목표**
```yaml
클러스터 규모:
  소규모: 10-50 노드
  중규모: 50-200 노드
  대규모: 200-1000 노드
  초대규모: 1000+ 노드

메트릭 처리:
  시계열 포인트: 100만/초
  로그 처리량: 10GB/일
  캐시 히트율: >80%
```

---

## 다음 단계

기술 스택을 확인했다면, 다음 문서에서 이 기술들이 실제 환경에 어떻게 배포되는지 살펴보세요.

**[배포 아키텍처 →](04-deployment-architecture.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: 개발팀, DevOps 엔지니어, 기술 아키텍트
- **필수 배경 지식**: Python, 쿠버네티스, 컨테이너 기술
- **예상 읽기 시간**: 20분