# K8s Intelligent Operations System - 기술 스택 표준 (공통)

> **모든 팀 필수 준수 문서**  
> 기술 선택, 코딩 표준, 품질 기준을 정의합니다.

---

## ⚠️ **절대 준수 사항**

이 문서의 모든 내용은 **3개 팀 공통 표준**입니다.
- **개별 팀 임의 변경 금지**
- **다른 기술 스택 사용 금지**  
- **예외 사항은 3개 팀 합의 필요**

---

## 1. 핵심 기술 스택

### 1.1 필수 기술 스택 (변경 금지)

```yaml
# 개발 환경
언어: Python 3.11+
패키지 관리자: uv 0.6.0+
가상환경: uv venv (.venv)

# AI/ML 프레임워크  
AI 프레임워크: Strands Agents SDK 1.0.1+
LLM Provider: AWS Bedrock (Claude 3) | OpenAI | Anthropic

# 웹 프레임워크
API 프레임워크: FastAPI 0.104.0+
ASGI 서버: uvicorn[standard] 0.24.0+

# CLI 프레임워크
CLI 라이브러리: Rich 13.0.0+ + Typer 0.9.0+
진행률 표시: Rich.progress
테이블 출력: Rich.table

# 로깅 및 모니터링
구조화 로깅: structlog 23.0.0+
메트릭 수집: prometheus-client 0.19.0+
분산 추적: opentelemetry (선택적)

# Kubernetes 통합
K8s 클라이언트: kubernetes 28.0.0+
클러스터 접근: kubectl 1.28+

# 클라우드 SDK
AWS: boto3 1.34.0+ (Bedrock용)
OpenAI: openai 1.0.0+
Anthropic: anthropic 0.7.0+

# 데이터 처리
직렬화: pydantic 2.5.0+
HTTP 클라이언트: httpx 0.25.0+
시간 처리: python-dateutil

# 개발 도구
포맷터: black 23.0.0+
린터: ruff 0.1.0+
타입 체커: mypy 1.7.0+
보안 스캔: bandit 1.7.0+
```

### 1.2 컨테이너 및 배포

```yaml
# 컨테이너화
베이스 이미지: python:3.11-slim
컨테이너 런타임: Docker 24.0+
멀티 스테이지 빌드 필수

# 오케스트레이션  
플랫폼: Kubernetes 1.28+
배포 도구: Kustomize (기본), Helm (선택)
패키지 관리: uv (컨테이너 내에서도)

# 모니터링 스택
메트릭: Grafana (Phase 1), Prometheus (Phase 2 계획)
로그: 기본 로깅 (Phase 1), FluentBit (Phase 3 계획)
대시보드: Grafana 대시보드
```

---

## 2. 프로젝트 구조 표준

### 2.1 디렉터리 구조 (모든 팀 동일)

```
agents/
├── master/                    # MasterOrchestrator (TeamA)
├── ops_agent/                 # OpsAgent (TeamA)  
├── security_agent/            # SecurityAgent (TeamB)
└── deployment_agent/          # DeploymentAgent (TeamC)

mcp_wrappers/
├── kom_mcp/                   # TeamA 담당 (Phase 1)
├── kubernetes_mcp/            # 통합 k8s 관리 (Phase 1)
├── kubescape_mcp/             # TeamB 담당 (Phase 1)
├── prometheus_mcp/            # TeamA 담당 (Phase 2 계획)
└── fluentbit_mcp/             # TeamC 담당 (Phase 3 계획)

interfaces/
├── cli/                       # 공통 CLI (TeamA가 기본 구조)
└── api/                       # 공통 API (TeamA가 기본 구조)

shared/
├── logging.py                 # 공통 로깅 (TeamA 구현)
├── metrics.py                 # 공통 메트릭 (TeamA 구현)  
├── config.py                  # 공통 설정 (TeamA 구현)
└── exceptions.py              # 공통 예외 (TeamA 구현)

tests/
├── unit/                      # 팀별 단위 테스트
├── integration/               # 통합 테스트
└── e2e/                       # End-to-End 테스트
```

### 2.2 pyproject.toml 표준

```toml
# 모든 팀 공통 설정
[project]
name = "k8s-intelligent-ops"
version = "1.0.0"
requires-python = ">=3.11"
description = "K8s Intelligent Operations System"

dependencies = [
    # AI Framework
    "strands-agents-sdk>=1.0.1",
    
    # Web Framework  
    "fastapi>=0.104.0",
    "uvicorn[standard]>=0.24.0",
    
    # CLI Framework
    "rich>=13.0.0", 
    "typer>=0.9.0",
    
    # Logging & Monitoring
    "structlog>=23.0.0",
    "prometheus-client>=0.19.0",
    
    # K8s Integration
    "kubernetes>=28.0.0",
    
    # Cloud SDKs
    "boto3>=1.34.0",
    "openai>=1.0.0", 
    "anthropic>=0.7.0",
    
    # Data Processing
    "pydantic>=2.5.0",
    "httpx>=0.25.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0.0",
    "pytest-asyncio>=0.21.0",
    "pytest-cov>=4.0.0",
    "black>=23.0.0",
    "ruff>=0.1.0", 
    "mypy>=1.7.0",
    "bandit>=1.7.0",
]

[tool.black]
line-length = 88
target-version = ['py311']

[tool.ruff]
line-length = 88
target-version = "py311"
select = ["E", "F", "I", "N", "W", "B"]

[tool.mypy] 
python_version = "3.11"
strict = true
warn_return_any = true
warn_unused_configs = true

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
addopts = "-v --cov=agents --cov=shared"
```

---

## 3. 코딩 표준

### 3.1 Python 코딩 스타일 (모든 팀 필수)

#### **코드 포맷팅**
```python
# Black 포맷터 사용 (88자 제한)
# 예시:
def process_kubernetes_query(
    query: str,
    namespace: Optional[str] = None,  
    timeout: int = 30,
    retry_count: int = 3,
) -> Dict[str, Any]:
    """
    쿠버네티스 쿼리 처리
    
    Args:
        query: 자연어 쿼리
        namespace: 대상 네임스페이스 (선택적)
        timeout: 타임아웃 (초)
        retry_count: 재시도 횟수
        
    Returns:
        처리 결과 딕셔너리
    """
    pass
```

#### **타입 힌트 (100% 필수)**
```python
from typing import Dict, List, Optional, Union, Any
from pydantic import BaseModel

# 모든 함수에 타입 힌트 필수
async def analyze_performance(
    pod_metrics: List[Dict[str, Any]]
) -> Dict[str, Union[str, int, List[str]]]:
    pass

# 클래스 속성도 타입 힌트 필수
class QueryResult(BaseModel):
    status: str
    data: Dict[str, Any]
    recommendations: List[str]
    execution_time: float
```

#### **Docstring (Google 스타일)**
```python
def calculate_cost_optimization(
    resource_usage: Dict[str, Any], 
    billing_data: Dict[str, Any]
) -> Dict[str, Any]:
    """비용 최적화 권장사항 계산
    
    현재 리소스 사용률과 빌링 데이터를 기반으로 
    비용 절감 기회를 분석합니다.
    
    Args:
        resource_usage: 리소스 사용률 데이터
            - cpu_usage: CPU 사용률 (%)
            - memory_usage: 메모리 사용률 (%)
        billing_data: 빌링 데이터
            - monthly_cost: 월간 비용 ($)
            - instance_types: 인스턴스 타입별 비용
    
    Returns:
        비용 최적화 권장사항
            - potential_savings: 예상 절감액 ($)
            - recommendations: 권장사항 리스트
            - priority: 우선순위 (high/medium/low)
    
    Raises:
        ValueError: 잘못된 입력 데이터
        MCPError: MCP 서버 통신 오류
    
    Example:
        >>> usage = {"cpu_usage": 20, "memory_usage": 30}
        >>> billing = {"monthly_cost": 1000}
        >>> result = calculate_cost_optimization(usage, billing)
        >>> print(result["potential_savings"])
        200.50
    """
    pass
```

### 3.2 에러 처리 표준

#### **공통 예외 클래스**
```python
# shared/exceptions.py (TeamA 구현, 모든 팀 사용)
class K8sOpsException(Exception):
    """K8s Ops 시스템 기본 예외"""
    pass

class MCPError(K8sOpsException):
    """MCP 서버 통신 오류"""
    pass

class AgentError(K8sOpsException):
    """Agent 처리 오류"""
    pass

class QueryError(K8sOpsException):
    """쿼리 처리 오류"""
    pass
```

#### **에러 처리 패턴**
```python
import structlog
from shared.exceptions import MCPError, AgentError

logger = structlog.get_logger()

async def process_query(query: str) -> Dict[str, Any]:
    """표준 에러 처리 패턴"""
    request_id = uuid.uuid4().hex[:8]
    
    try:
        logger.info("Query processing started", 
                   request_id=request_id, 
                   query=query[:100])
        
        result = await _process_internal(query)
        
        logger.info("Query processed successfully",
                   request_id=request_id,
                   execution_time=result.get("execution_time"))
        
        return result
        
    except MCPError as e:
        logger.error("MCP server error",
                    request_id=request_id,
                    error=str(e),
                    error_type="mcp_error")
        raise AgentError(f"External service error: {e}")
        
    except Exception as e:
        logger.error("Unexpected error",
                    request_id=request_id,
                    error=str(e),
                    error_type=type(e).__name__)
        raise AgentError(f"Processing failed: {e}")
```

### 3.3 로깅 표준

#### **구조화된 로깅 패턴**
```python
# 모든 팀 공통 로깅 패턴
import structlog

logger = structlog.get_logger(__name__)

# 성공 로그
logger.info("Agent processing completed",
           agent_type="ops",
           query_type="performance",
           execution_time=2.5,
           result_count=10)

# 경고 로그  
logger.warning("MCP server slow response",
              mcp_server="prometheus",
              response_time=8.2,
              threshold=5.0)

# 에러 로그
logger.error("Agent processing failed",
            agent_type="security", 
            error=str(e),
            error_type=type(e).__name__,
            query=query[:100])
```

---

## 4. 테스트 표준

### 4.1 테스트 구조 (모든 팀 동일)

```python
# tests/unit/test_ops_agent.py 예시
import pytest
from unittest.mock import Mock, AsyncMock
from agents.ops_agent.agent import OpsAgent

class TestOpsAgent:
    """OpsAgent 단위 테스트"""
    
    @pytest.fixture
    def mock_mcp_clients(self):
        """MCP 클라이언트 Mock"""
        return {
            "kom": Mock(call_tool=AsyncMock()),
            "prometheus": Mock(call_tool=AsyncMock())
        }
    
    @pytest.fixture
    def ops_agent(self, mock_mcp_clients):
        """OpsAgent 인스턴스"""
        return OpsAgent(mock_mcp_clients)
    
    @pytest.mark.asyncio
    async def test_analyze_resource_usage_success(self, ops_agent, mock_mcp_clients):
        """리소스 사용률 분석 성공 케이스"""
        # Arrange
        mock_mcp_clients["kom"].call_tool.return_value = {
            "status": "success",
            "data": [{"pod_name": "test-pod", "cpu_usage": 80}]
        }
        
        # Act
        result = await ops_agent.analyze_resource_usage("default")
        
        # Assert
        assert result["status"] == "success"
        assert len(result["data"]) == 1
        mock_mcp_clients["kom"].call_tool.assert_called_once()
```

### 4.2 테스트 커버리지 기준

```yaml
# 모든 팀 준수 기준
최소 커버리지: 80%
단위 테스트: 70% (팀별 담당)
통합 테스트: 20% (주요 시나리오)
E2E 테스트: 10% (핵심 워크플로우)

# pytest-cov 설정
# 커버리지 미달 시 빌드 실패
addopts = "--cov=agents --cov=shared --cov-fail-under=80"
```

---

## 5. 코드 품질 자동화

### 5.1 Pre-commit 훅 (모든 팀 필수)

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/psf/black
    rev: 23.0.0
    hooks:
      - id: black
        language_version: python3.11
        
  - repo: https://github.com/charliermarsh/ruff-pre-commit
    rev: v0.1.0
    hooks:
      - id: ruff
      
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.7.0
    hooks:
      - id: mypy
        additional_dependencies: [pydantic, types-requests]
        
  - repo: https://github.com/PyCQA/bandit
    rev: 1.7.0
    hooks:
      - id: bandit
        args: ['-c', 'pyproject.toml']
```

### 5.2 GitHub Actions CI/CD

```yaml  
# .github/workflows/quality.yml (TeamA가 구현, 모든 팀 사용)
name: Code Quality

on: [push, pull_request]

jobs:
  quality:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Install uv
        run: curl -LsSf https://astral.sh/uv/install.sh | sh
        
      - name: Set up Python
        run: uv python install 3.11
        
      - name: Install dependencies
        run: uv sync
        
      - name: Run black
        run: uv run black --check .
        
      - name: Run ruff  
        run: uv run ruff check .
        
      - name: Run mypy
        run: uv run mypy agents/ shared/
        
      - name: Run tests
        run: uv run pytest --cov-fail-under=80
        
      - name: Run security scan
        run: uv run bandit -r agents/ shared/
```

---

## 6. 성능 표준

### 6.1 응답 시간 기준

```yaml
# 모든 Agent 공통 성능 기준
쿼리 응답 시간:
  - 평균: < 3초
  - p95: < 10초  
  - p99: < 30초

MCP 호출 시간:
  - 평균: < 1초
  - 타임아웃: 30초
  - 재시도: 3회

메모리 사용량:
  - Pod 당: < 1GB
  - 메모리 누수 금지

CPU 사용률:
  - 평균: < 20%
  - 최대: < 80%
```

### 6.2 성능 모니터링 (필수 구현)

```python
# 모든 Agent에서 사용하는 성능 추적 데코레이터
from shared.metrics import track_query

@track_query(agent_name="ops", task_type="performance")
async def analyze_resource_usage(self, namespace: str = None) -> Dict:
    """성능 추적이 자동으로 적용됨"""
    pass
```

---

## 7. 보안 표준

### 7.1 코드 보안 (모든 팀 필수)

```python
# 금지 사항
❌ 하드코딩된 시크릿
API_KEY = "sk-1234567890"  # 절대 금지

✅ 환경 변수 사용
API_KEY = os.getenv("OPENAI_API_KEY", "")
if not API_KEY:
    raise ValueError("OPENAI_API_KEY environment variable required")

❌ SQL 인젝션 취약점
query = f"SELECT * FROM pods WHERE name = '{pod_name}'"  # 금지

✅ 파라미터화된 쿼리
query = "SELECT * FROM pods WHERE name = %s"

❌ 민감 정보 로깅
logger.info(f"User password: {password}")  # 금지

✅ 민감 정보 마스킹
logger.info(f"User authenticated: {username}")
```

### 7.2 의존성 보안

```bash
# 정기적 보안 스캔 (TeamA가 자동화)
uv run bandit -r agents/ shared/
uv run safety check
uv audit  # uv의 내장 취약점 스캔
```

---

## 8. 표준 준수 체크리스트

### 📋 **모든 팀 공통 준수사항**

#### **개발 환경**
- [ ] Python 3.11+ 사용
- [ ] uv 패키지 매니저 사용
- [ ] pyproject.toml 표준 설정 적용

#### **코드 품질**  
- [ ] Black 포맷터 적용 (88자 제한)
- [ ] Ruff 린터 통과
- [ ] MyPy 타입 체크 통과
- [ ] 모든 함수에 타입 힌트 적용
- [ ] Google 스타일 Docstring 작성

#### **테스트**
- [ ] 단위 테스트 커버리지 80% 이상
- [ ] pytest-asyncio 사용 (비동기 테스트)
- [ ] Mock을 이용한 MCP 의존성 격리

#### **로깅 & 모니터링**
- [ ] structlog 구조화된 로깅 사용
- [ ] 성능 추적 데코레이터 적용
- [ ] Prometheus 메트릭 수집

#### **보안**
- [ ] 하드코딩된 시크릿 금지
- [ ] Bandit 보안 스캔 통과
- [ ] 민감 정보 로깅 금지

---

## 9. 표준 위반 시 대응

### 9.1 자동 검증

- **Pre-commit 훅**: 커밋 시 자동 품질 검사
- **CI/CD 파이프라인**: PR 시 표준 준수 검증
- **빌드 실패**: 표준 위반 시 자동 빌드 실패

### 9.2 수동 검토

- **코드 리뷰**: 모든 PR에 대해 표준 준수 검토
- **주간 품질 리뷰**: 팀별 품질 지표 점검
- **리팩토링**: 표준 위반 코드 정기적 개선

---

## 📖 **세부 구현 가이드 (기술 표준 기반)**

### **🔧 기술 스택 상세 구현**
> **📖 기술 스택 아키텍처**: [기술 스택 설계](../../k8s-agents-series/architecture/03-technology-stack.md) - Python 3.11+, FastAPI, Rich, Strands SDK 상세 구현 가이드
> **📖 환경 설정**: [개발 환경 구축](../../k8s-agents-series/development/01-environment-setup.md) - uv 패키지 관리자, Docker 환경, VS Code 설정
> **📖 핵심 컴포넌트**: [컴포넌트 구현](../../k8s-agents-series/architecture/02-core-components.md) - BaseAgent 패턴, MCP 클라이언트 표준화

### **📋 개발 표준 및 품질 관리**
> **📖 테스트 전략**: [테스트 자동화](../../k8s-agents-series/development/02-testing-strategy.md) - pytest, 단위/통합/E2E 테스트, Mock MCP 서버
> **📖 디버깅 가이드**: [디버깅 전략](../../k8s-agents-series/development/04-debugging-guide.md) - structlog 로깅, 성능 프로파일링, 분산 추적
> **📖 배포 가이드**: [CI/CD 파이프라인](../../k8s-agents-series/development/03-deployment-guide.md) - GitHub Actions, 코드 품질 자동화, 배포 자동화

### **🔌 MCP 표준화 가이드**
> **📖 MCP 패턴**: [MCP 개발 표준](../../k8s-agents-series/mcp-integration/06-mcp-patterns.md) - 표준 MCP 서버 구현, 에러 핸들링, 재시도 로직
> **📖 kom-sdk MCP**: [kom-sdk 표준화](../../k8s-agents-series/mcp-integration/01-kom-sdk-integration.md) - Kubernetes 도구 MCP 래퍼 표준 구현
> **📖 Prometheus MCP**: [Prometheus 표준화 (Phase 2)](../../k8s-agents-series/mcp-integration/02-prometheus-integration.md) - 메트릭 수집 MCP 표준 구현 (Phase 2 계획)

### **📊 모니터링 및 로깅 표준**
> **📖 모니터링 설정**: [모니터링 표준화](../../k8s-agents-series/operations/01-monitoring-setup.md) - Prometheus 메트릭, Grafana 대시보드 표준
> **📖 로깅 시스템**: [로깅 표준화](../../k8s-agents-series/operations/02-logging-system.md) - structlog 설정, 중앙화 로깅, 로그 분석
> **📖 성능 메트릭**: [성능 표준 측정](../../k8s-agents-series/operations/04-performance-metrics.md) - SLA 지표, 벤치마크, 성능 임계값
> **📖 알림 시스템**: [알림 표준화](../../k8s-agents-series/operations/03-alerting-system.md) - Alert Manager 설정, 에러 감지, 통지 표준

### **🛡️ 보안 및 운영 절차**
> **📖 운영 절차**: [운영 표준화](../../k8s-agents-series/operations/05-operational-procedures.md) - 장애 대응, 배포 절차, 보안 운영
> **📖 시스템 개요**: [시스템 보안](../../k8s-agents-series/architecture/01-system-overview.md) - RBAC, 네트워크 보안, 인증/인가 체계

### **💡 실제 구현 시나리오**
> **📖 성능 분석**: [성능 최적화 시나리오](../../k8s-agents-series/scenarios/01-performance-analysis.md) - 실제 성능 문제 해결 과정
> **📖 멀티 에이전트**: [에이전트 협력](../../k8s-agents-series/scenarios/05-multi-agent-coordination.md) - 팀 간 Agent 협력 패턴

---

## 📚 **관련 문서**

- [시스템 아키텍처](01-system-architecture.md) - 전체 시스템 구조
- [공통 인터페이스](03-common-interfaces.md) - API, Agent 인터페이스
- [품질 기준](06-testing-quality-standards.md) - 상세 테스트 전략

---

**문서 상태**: v1.0 | **최종 수정**: 2025-08-03 | **다음 리뷰**: 매주 수요일