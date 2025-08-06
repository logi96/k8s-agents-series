# K8s Intelligent Operations System - 테스트 및 품질 기준 (공통)

> **모든 팀 필수 준수 문서**  
> 테스트 전략, 품질 기준, CI/CD 파이프라인을 정의합니다.

---

## ⚠️ **모든 팀 공통 품질 기준**

이 문서는 **3개 팀이 준수해야 하는 통일된 품질 표준**을 정의합니다.
- **동일한 테스트 전략**: 모든 팀 동일한 테스트 피라미드 적용
- **통일된 품질 게이트**: PR 승인 기준 표준화
- **공통 CI/CD 파이프라인**: 동일한 빌드/배포 프로세스
- **표준화된 코드 품질**: 린터, 포맷터, 보안 스캔 통합

---

## 1. 테스트 전략

### 1.1 테스트 피라미드 (모든 팀 필수)

```mermaid
graph TD
    E2E[E2E Tests 10%] --> |최소한의 핵심 시나리오|
    INT[Integration Tests 20%] --> |MCP 서버, Agent 통합|
    UNIT[Unit Tests 70%] --> |개별 함수, 클래스 검증|
    
    UNIT --> SPEED[빠른 피드백]
    INT --> REAL[실제 환경 검증]
    E2E --> USER[사용자 시나리오]
```

#### **테스트 분류 및 커버리지 목표**
```yaml
# 모든 팀 공통 커버리지 기준
테스트 유형별 비율:
  단위 테스트: 70%     # 빠른 피드백, 격리된 테스트
  통합 테스트: 20%     # 컴포넌트 간 상호작용 검증
  E2E 테스트: 10%      # 사용자 워크플로우 검증

커버리지 목표:
  전체 코드 커버리지: 80% 이상
  핵심 비즈니스 로직: 90% 이상
  에러 처리 경로: 85% 이상
  
품질 게이트:
  - 모든 테스트 통과 (실패 시 빌드 차단)
  - 커버리지 기준 미달 시 빌드 실패
  - 새로운 코드는 100% 커버리지 권장
```

### 1.2 단위 테스트 표준

#### **단위 테스트 구조 (모든 팀 동일)**
```python
# tests/unit/test_agent_example.py
import pytest
from unittest.mock import Mock, AsyncMock, patch
from agents.ops_agent.agent import OpsAgent
from shared.exceptions import MCPError

class TestOpsAgent:
    """OpsAgent 단위 테스트 클래스"""
    
    @pytest.fixture
    def mock_mcp_clients(self):
        """MCP 클라이언트 Mock (모든 팀 공통 패턴)"""
        return {
            "kom": Mock(call_tool=AsyncMock()),
            "kubernetes": Mock(call_tool=AsyncMock()),  # Phase 1
            "kubescape": Mock(call_tool=AsyncMock()),  # Phase 1
            "prometheus": Mock(call_tool=AsyncMock()),  # Phase 2 계획
            "fluentbit": Mock(call_tool=AsyncMock())  # Phase 3 계획
        }
    
    @pytest.fixture
    def ops_agent(self, mock_mcp_clients):
        """Agent 인스턴스 생성"""
        return OpsAgent(mock_mcp_clients)
    
    @pytest.mark.asyncio
    async def test_process_success_case(self, ops_agent, mock_mcp_clients):
        """성공 케이스 테스트 (필수 테스트 패턴)"""
        # Arrange
        query = "CPU 사용률 높은 Pod 찾아줘"
        mock_mcp_clients["kom"].call_tool.return_value = {
            "status": "success",
            "data": [{"pod_name": "test-pod", "cpu_usage": 85}]
        }
        
        # Act
        result = await ops_agent.process(query)
        
        # Assert
        assert result["status"] == "success"
        assert result["agent_type"] == "ops"
        assert "test-pod" in str(result["results"]["data"])
        mock_mcp_clients["kom"].call_tool.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_process_mcp_error_handling(self, ops_agent, mock_mcp_clients):
        """에러 처리 테스트 (필수 테스트 패턴)"""
        # Arrange
        query = "테스트 쿼리"
        mock_mcp_clients["kom"].call_tool.side_effect = MCPError("MCP server unavailable")
        
        # Act & Assert
        result = await ops_agent.process(query)
        assert result["status"] == "error"
        assert result["error"]["type"] == "mcp_error"
        assert "MCP server" in result["error"]["message"]
    
    @pytest.mark.asyncio
    async def test_health_check(self, ops_agent):
        """헬스체크 테스트 (모든 Agent 필수)"""
        # Act
        result = await ops_agent.health_check()
        
        # Assert
        assert result["status"] == "healthy"
        assert result["agent_type"] == "ops"
        assert "mcp_servers" in result
    
    @pytest.mark.parametrize("query,expected_type", [
        ("CPU 높은 Pod", "performance"),
        ("메모리 사용률", "performance"), 
        ("비용 분석", "cost"),
        ("스케일링", "scaling")
    ])
    async def test_query_classification(self, ops_agent, query, expected_type):
        """쿼리 분류 테스트 (파라미터화된 테스트)"""
        result = await ops_agent._classify_query_intent(query)
        assert expected_type in result["intent_types"]
```

#### **Mock 사용 가이드라인**
```python
# shared/test_utils.py (모든 팀 공통 테스트 유틸리티)
from unittest.mock import AsyncMock, Mock
import pytest

class MCPClientMockFactory:
    """MCP 클라이언트 Mock 생성 팩토리"""
    
    @staticmethod
    def create_success_mock(response_data: dict = None):
        """성공 응답 Mock"""
        mock = Mock()
        mock.call_tool = AsyncMock(return_value={
            "status": "success",
            "data": response_data or {"mock": True},
            "execution_time": 0.1
        })
        return mock
    
    @staticmethod
    def create_error_mock(error_type: str = "timeout"):
        """에러 응답 Mock"""
        mock = Mock()
        if error_type == "timeout":
            mock.call_tool = AsyncMock(side_effect=TimeoutError("MCP call timeout"))
        elif error_type == "connection":
            mock.call_tool = AsyncMock(side_effect=ConnectionError("MCP server unreachable"))
        return mock

# 사용 예시
@pytest.fixture
def mock_prometheus_client():
    return MCPClientMockFactory.create_success_mock({
        "metrics": [{"pod": "test-pod", "cpu": 80}]
    })
```

### 1.3 통합 테스트 표준

#### **Agent 통합 테스트**
```python
# tests/integration/test_agent_integration.py
import pytest
import asyncio
from agents.master.orchestrator import MasterOrchestrator
from agents.ops_agent.agent import OpsAgent
from shared.mcp_client import MCPClient

@pytest.mark.integration
class TestAgentIntegration:
    """Agent 간 통합 테스트"""
    
    @pytest.fixture(scope="class")
    async def master_orchestrator(self):
        """실제 MasterOrchestrator 인스턴스"""
        master = MasterOrchestrator()
        await master.initialize()
        yield master
        await master.cleanup()
    
    @pytest.fixture(scope="class") 
    async def ops_agent_with_real_mcp(self):
        """실제 MCP 서버와 연결된 OpsAgent"""
        mcp_clients = {
            "kom": MCPClient("localhost:50051", "kom-sdk"),
            "kubernetes": MCPClient("localhost:50053", "kubernetes-mcp-server"),
            "prometheus": MCPClient("localhost:50052", "prometheus")  # Phase 2 계획
        }
        agent = OpsAgent(mcp_clients)
        await agent.initialize()
        yield agent
        await agent.cleanup()
    
    @pytest.mark.asyncio
    async def test_master_to_agent_routing(self, master_orchestrator, ops_agent_with_real_mcp):
        """MasterOrchestrator → Agent 라우팅 테스트"""
        # Arrange
        master_orchestrator.register_agent("ops", ops_agent_with_real_mcp)
        query = "프로덕션 환경에서 CPU 사용률 높은 Pod 찾아줘"
        
        # Act
        result = await master_orchestrator.process_query(query)
        
        # Assert
        assert result["status"] == "success"
        assert result["agent_type"] == "ops"
        assert "recommendations" in result["results"]
        assert len(result["results"]["data"]) > 0
    
    @pytest.mark.asyncio
    async def test_mcp_server_communication(self, ops_agent_with_real_mcp):
        """Agent → MCP Server 통신 테스트"""
        # Act
        result = await ops_agent_with_real_mcp.analyze_resource_usage("default")
        
        # Assert
        assert result["status"] == "success"
        assert "data" in result["results"]
        # MCP 서버가 실제로 응답했는지 확인
        assert result["execution_time"] > 0
```

#### **MCP 서버 통합 테스트**
```python
# tests/integration/test_mcp_integration.py
@pytest.mark.integration
class TestMCPIntegration:
    """MCP 서버 통합 테스트"""
    
    @pytest.fixture(scope="class")
    def mcp_server_urls(self):
        """테스트용 MCP 서버 URL들"""
        return {
            "kom": "localhost:50051",
            "kubernetes": "localhost:50053",
            "kubescape": "localhost:50055",
            "prometheus": "localhost:50052",  # Phase 2 계획  
            "fluentbit": "localhost:50057"  # Phase 3 계획
        }
    
    @pytest.mark.asyncio
    async def test_all_mcp_servers_health(self, mcp_server_urls):
        """모든 MCP 서버 헬스체크"""
        results = {}
        
        for server_name, url in mcp_server_urls.items():
            client = MCPClient(url, server_name)
            try:
                health = await client.health_check()
                results[server_name] = health
            except Exception as e:
                pytest.fail(f"MCP server {server_name} health check failed: {e}")
        
        # 모든 서버가 정상 응답해야 함
        assert all(results.values())
    
    @pytest.mark.asyncio
    async def test_mcp_call_with_retry_logic(self):
        """MCP 호출 재시도 로직 테스트"""
        client = MCPClient("localhost:50051", "kom-sdk")
        
        # 실제 재시도 로직 테스트
        result = await client.call_tool_with_retry(
            tool="list_pods",
            params={"namespace": "default"},
            max_retries=3
        )
        
        assert result["status"] == "success"
        assert "data" in result
```

### 1.4 End-to-End 테스트

#### **CLI E2E 테스트**
```python
# tests/e2e/test_cli_e2e.py
import subprocess
import json
import pytest

@pytest.mark.e2e
class TestCLIEndToEnd:
    """CLI End-to-End 테스트"""
    
    def test_cli_query_command(self):
        """CLI 쿼리 명령어 E2E 테스트"""
        # Act
        result = subprocess.run([
            "k8s-ops", "query", 
            "CPU 사용률 높은 Pod 찾아줘",
            "--format", "json"
        ], capture_output=True, text=True)
        
        # Assert
        assert result.returncode == 0
        response = json.loads(result.stdout)
        assert response["status"] == "success"
        assert "data" in response["results"]
    
    def test_cli_interactive_mode(self):
        """CLI 대화형 모드 테스트"""
        # 대화형 모드 시뮬레이션
        process = subprocess.Popen([
            "k8s-ops", "chat"
        ], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        
        # 쿼리 입력
        stdout, stderr = process.communicate("메모리 사용률 분석해줘\nexit\n")
        
        assert "분석 결과" in stdout
        assert process.returncode == 0
```

#### **API E2E 테스트**
```python
# tests/e2e/test_api_e2e.py
import httpx
import pytest

@pytest.mark.e2e
class TestAPIEndToEnd:
    """API End-to-End 테스트"""
    
    @pytest.fixture(scope="class")
    def api_client(self):
        """API 클라이언트 생성"""
        return httpx.AsyncClient(base_url="http://localhost:8000")
    
    @pytest.mark.asyncio
    async def test_query_endpoint_e2e(self, api_client):
        """쿼리 API 엔드포인트 E2E 테스트"""
        # Act
        response = await api_client.post("/api/v1/query", json={
            "query": "프로덕션에서 성능 문제가 있는 Pod 찾아줘",
            "namespace": "prod"
        })
        
        # Assert
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["agent_type"] in ["ops", "security", "deployment"]
        assert "recommendations" in data["results"]
    
    @pytest.mark.asyncio
    async def test_health_endpoint(self, api_client):
        """헬스체크 엔드포인트 테스트"""
        response = await api_client.get("/api/v1/health")
        assert response.status_code == 200
        
        health_data = response.json()
        assert health_data["status"] == "healthy"
        assert "agents" in health_data
```

---

## 2. 코드 품질 표준

### 2.1 정적 분석 도구 (모든 팀 필수)

#### **필수 도구 체인**
```toml
# pyproject.toml - 모든 팀 공통 설정
[project.optional-dependencies]
dev = [
    # 테스트 프레임워크
    "pytest>=7.4.0",
    "pytest-asyncio>=0.21.0",
    "pytest-cov>=4.1.0",
    "pytest-mock>=3.11.0",
    
    # 코드 품질 도구
    "black>=23.7.0",           # 코드 포맷터
    "ruff>=0.0.287",           # 린터 (flake8, isort 대체)
    "mypy>=1.5.0",             # 타입 체커
    "bandit>=1.7.5",           # 보안 스캔
    "safety>=2.3.5",           # 의존성 보안 검사
    
    # Pre-commit 훅
    "pre-commit>=3.3.0",
]

[tool.black]
line-length = 88
target-version = ['py311']
include = '\.pyi?$'
extend-exclude = '''
/(
  \.git
  | \.mypy_cache
  | \.tox
  | \.venv
  | build
  | dist
)/
'''

[tool.ruff]
target-version = "py311"
line-length = 88
select = [
    "E",   # pycodestyle errors
    "W",   # pycodestyle warnings  
    "F",   # pyflakes
    "I",   # isort
    "N",   # pep8-naming
    "B",   # flake8-bugbear
    "C4",  # flake8-comprehensions
    "UP",  # pyupgrade
    "SIM", # flake8-simplify
]
ignore = [
    "E501",  # line too long (black handles this)
    "B008",  # function calls in argument defaults
]

[tool.mypy]
python_version = "3.11"
strict = true
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
disallow_any_generics = true
check_untyped_defs = true
no_implicit_optional = true
warn_redundant_casts = true
warn_unused_ignores = true

# 외부 라이브러리 타입 스텁
[[tool.mypy.overrides]]
module = ["prometheus_client.*", "kubernetes.*"]
ignore_missing_imports = true

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
addopts = "-v --cov=agents --cov=shared --cov-fail-under=80 --cov-report=html --cov-report=term"
markers = [
    "unit: Unit tests",
    "integration: Integration tests", 
    "e2e: End-to-end tests",
    "slow: Slow running tests"
]

[tool.bandit]
exclude_dirs = ["tests", "venv", ".venv"]
skips = ["B101", "B601"]  # assert 사용, shell injection (테스트에서만)
```

### 2.2 Pre-commit 훅 설정

#### **공통 Pre-commit 설정**
```yaml
# .pre-commit-config.yaml (모든 팀 동일)
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.4.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-json
      - id: check-toml
      - id: check-merge-conflict
      - id: debug-statements
      - id: check-docstring-first

  - repo: https://github.com/psf/black
    rev: 23.7.0
    hooks:
      - id: black
        language_version: python3.11
        
  - repo: https://github.com/charliermarsh/ruff-pre-commit
    rev: v0.0.287
    hooks:
      - id: ruff
        args: [--fix, --exit-non-zero-on-fix]
        
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.5.0
    hooks:
      - id: mypy
        additional_dependencies: [
          pydantic>=2.0.0,
          types-requests,
          types-PyYAML
        ]
        args: [--ignore-missing-imports]
        
  - repo: https://github.com/PyCQA/bandit
    rev: 1.7.5
    hooks:
      - id: bandit
        args: [-c, pyproject.toml]
        
  - repo: https://github.com/pycqa/isort
    rev: 5.12.0
    hooks:
      - id: isort
        args: [--profile, black]

# 설치 및 활성화 명령어
# uv run pre-commit install
# uv run pre-commit run --all-files  # 전체 파일 검사
```

### 2.3 코딩 스타일 가이드

#### **필수 코딩 규칙 (모든 팀 준수)**
```python
# 1. 함수/클래스 명명 규칙
class AgentBase:                    # 클래스: PascalCase
    def process_query(self):        # 메소드: snake_case
        pass

def analyze_performance():          # 함수: snake_case
    pass

CONSTANT_VALUE = "test"             # 상수: SCREAMING_SNAKE_CASE

# 2. 타입 힌트 (100% 필수)
from typing import Dict, List, Optional, Union, Any
from pydantic import BaseModel

async def process_query(
    query: str,
    context: Optional[Dict[str, Any]] = None,
    timeout: int = 30
) -> Dict[str, Union[str, int, List[str]]]:
    """모든 함수에 타입 힌트 필수"""
    pass

# 3. Docstring (Google 스타일 필수)
def calculate_resource_usage(
    pods: List[Dict[str, Any]], 
    time_range: int = 3600
) -> Dict[str, float]:
    """Pod 리소스 사용률 계산
    
    현재 Pod들의 CPU/메모리 사용률을 분석하고
    평균, 최대, 최소값을 반환합니다.
    
    Args:
        pods: Pod 정보 리스트
            - name: Pod 이름
            - namespace: 네임스페이스
            - metrics: 메트릭 데이터
        time_range: 분석 시간 범위 (초)
        
    Returns:
        리소스 사용률 통계
            - avg_cpu: 평균 CPU 사용률 (%)
            - max_memory: 최대 메모리 사용량 (MB)
            - pod_count: 분석된 Pod 수
            
    Raises:
        ValueError: 잘못된 입력 데이터
        MCPError: 메트릭 서버 통신 오류
        
    Example:
        >>> pods = [{"name": "test-pod", "metrics": {...}}]
        >>> usage = calculate_resource_usage(pods, 1800)
        >>> print(f"Average CPU: {usage['avg_cpu']}%")
        Average CPU: 45.2%
    """
    pass

# 4. 에러 처리 패턴
import structlog
from shared.exceptions import MCPError

logger = structlog.get_logger(__name__)

async def safe_mcp_call(client, tool: str, params: Dict) -> Dict:
    """안전한 MCP 호출 패턴"""
    try:
        result = await client.call_tool(tool, params)
        logger.info("MCP call successful", 
                   tool=tool, duration=result.get("execution_time"))
        return result
        
    except MCPError as e:
        logger.error("MCP call failed", 
                    tool=tool, error=str(e), retry_possible=True)
        raise
        
    except Exception as e:
        logger.error("Unexpected error in MCP call",
                    tool=tool, error=str(e), error_type=type(e).__name__)
        raise MCPError(f"Unexpected error: {e}")

# 5. 함수 길이 제한 (최대 50줄)
def complex_analysis():
    """복잡한 로직은 작은 함수들로 분해"""
    data = _fetch_data()
    processed = _process_data(data)  
    results = _analyze_results(processed)
    return _format_output(results)

def _fetch_data():
    """비공개 도우미 함수들로 분해"""
    pass
```

---

## 3. CI/CD 파이프라인

### 3.1 GitHub Actions 워크플로우

#### **메인 CI/CD 파이프라인**
```yaml
# .github/workflows/ci-cd.yml (모든 팀 공통)
name: CI/CD Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main, develop]
    
env:
  REGISTRY: ghcr.io
  IMAGE_NAME: ${{ github.repository }}

jobs:
  # Stage 1: 코드 품질 검사
  quality-check:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout code
        uses: actions/checkout@v4
        
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
          
      - name: Install uv
        run: curl -LsSf https://astral.sh/uv/install.sh | sh
        
      - name: Install dependencies
        run: |
          uv sync
          uv run pre-commit install
          
      - name: Run pre-commit hooks
        run: uv run pre-commit run --all-files
        
      - name: Type checking with mypy
        run: uv run mypy agents/ shared/ --ignore-missing-imports
        
      - name: Security scan
        run: uv run bandit -r agents/ shared/ -f json -o bandit-report.json
        continue-on-error: true
        
      - name: Upload security report
        uses: actions/upload-artifact@v3
        with:
          name: bandit-report
          path: bandit-report.json

  # Stage 2: 테스트 실행
  test:
    runs-on: ubuntu-latest
    needs: quality-check
    strategy:
      matrix:
        test-type: [unit, integration]
    steps:
      - name: Checkout code
        uses: actions/checkout@v4
        
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
          
      - name: Install uv
        run: curl -LsSf https://astral.sh/uv/install.sh | sh
        
      - name: Install dependencies
        run: uv sync
        
      - name: Start MCP servers (integration only)
        if: matrix.test-type == 'integration'
        run: |
          docker-compose -f docker-compose.test.yml up -d
          sleep 30  # MCP 서버 시작 대기
          
      - name: Run unit tests
        if: matrix.test-type == 'unit'
        run: |
          uv run pytest tests/unit/ -v \
            --cov=agents --cov=shared \
            --cov-report=xml --cov-report=html \
            --junit-xml=pytest-unit.xml
            
      - name: Run integration tests  
        if: matrix.test-type == 'integration'
        run: |
          uv run pytest tests/integration/ -v \
            --junit-xml=pytest-integration.xml \
            -m integration
            
      - name: Upload test results
        uses: actions/upload-artifact@v3
        with:
          name: test-results-${{ matrix.test-type }}
          path: |
            pytest-*.xml
            htmlcov/
            
      - name: Upload coverage to Codecov
        if: matrix.test-type == 'unit'
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml
          flags: unittests
          name: codecov-umbrella

  # Stage 3: E2E 테스트 (선택적)
  e2e-test:
    runs-on: ubuntu-latest
    needs: test
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    steps:
      - name: Checkout code
        uses: actions/checkout@v4
        
      - name: Set up test environment
        run: |
          # K8s 클러스터 시뮬레이션 (kind 또는 minikube)
          kind create cluster --config tests/e2e/kind-config.yaml
          kubectl apply -f tests/e2e/test-namespace.yaml
          
      - name: Deploy system
        run: |
          kubectl apply -k deploy/kustomize/overlays/test
          kubectl wait --for=condition=ready pod -l app=k8s-ops --timeout=300s
          
      - name: Run E2E tests
        run: |
          uv run pytest tests/e2e/ -v \
            --junit-xml=pytest-e2e.xml \
            -m e2e
            
      - name: Cleanup
        if: always()
        run: kind delete cluster

  # Stage 4: 이미지 빌드 및 푸시
  build-and-push:
    runs-on: ubuntu-latest
    needs: [quality-check, test]
    if: github.event_name == 'push'
    steps:
      - name: Checkout code
        uses: actions/checkout@v4
        
      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v3
        
      - name: Log in to Container Registry
        uses: docker/login-action@v3
        with:
          registry: ${{ env.REGISTRY }}
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
          
      - name: Extract metadata
        id: meta
        uses: docker/metadata-action@v5
        with:
          images: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}
          tags: |
            type=ref,event=branch
            type=ref,event=pr
            type=sha,prefix={{branch}}-
            type=raw,value=latest,enable={{is_default_branch}}
            
      - name: Build and push Docker image
        uses: docker/build-push-action@v5
        with:
          context: .
          push: true
          tags: ${{ steps.meta.outputs.tags }}
          labels: ${{ steps.meta.outputs.labels }}
          cache-from: type=gha
          cache-to: type=gha,mode=max

  # Stage 5: 배포 (조건부)
  deploy:
    runs-on: ubuntu-latest
    needs: build-and-push
    if: github.ref == 'refs/heads/main'
    environment: production
    steps:
      - name: Checkout code
        uses: actions/checkout@v4
        
      - name: Configure kubectl
        run: |
          mkdir -p ~/.kube
          echo "${{ secrets.KUBECONFIG }}" | base64 -d > ~/.kube/config
          
      - name: Deploy to staging
        run: |
          kubectl apply -k deploy/kustomize/overlays/staging
          kubectl rollout status deployment k8s-ops-system -n k8s-ops-staging
          
      - name: Run smoke tests
        run: |
          kubectl wait --for=condition=ready pod -l app=k8s-ops -n k8s-ops-staging
          uv run pytest tests/smoke/ -v
          
      - name: Deploy to production (manual approval)
        if: success()
        run: |
          kubectl apply -k deploy/kustomize/overlays/prod
          kubectl rollout status deployment k8s-ops-system -n k8s-ops-prod
```

### 3.2 브랜치 보호 규칙

#### **GitHub 브랜치 보호 설정**
```yaml
# 모든 팀 공통 브랜치 보호 규칙
branch_protection_rules:
  main:
    required_status_checks:
      - quality-check
      - test (unit)
      - test (integration)
      - build-and-push
    require_branches_to_be_up_to_date: true
    required_pull_request_reviews:
      required_approving_review_count: 2
      dismiss_stale_reviews: true
      require_code_owner_reviews: true
    restrict_pushes: true
    allow_force_pushes: false
    allow_deletions: false
    
  develop:
    required_status_checks:
      - quality-check  
      - test (unit)
    required_pull_request_reviews:
      required_approving_review_count: 1
    allow_force_pushes: false
```

---

## 4. 성능 및 부하 테스트

### 4.1 성능 테스트 기준

#### **응답 시간 요구사항 (모든 Agent 공통)**
```yaml
# 성능 기준
response_time_requirements:
  평균 응답시간: 3초 이하
  P95 응답시간: 10초 이하  
  P99 응답시간: 30초 이하
  타임아웃: 60초

throughput_requirements:
  동시 사용자: 100명
  초당 쿼리: 50 QPS
  피크 시간 처리: 200% 여유분

resource_limits:
  CPU 사용률: 평균 20%, 최대 80%
  메모리 사용량: Pod당 최대 1GB
  네트워크 대역폭: 100Mbps
```

#### **성능 테스트 구현**
```python
# tests/performance/test_load.py
import asyncio
import time
import statistics
import pytest
from concurrent.futures import ThreadPoolExecutor
from agents.ops_agent.agent import OpsAgent

@pytest.mark.performance
class TestPerformance:
    """성능 테스트 클래스"""
    
    @pytest.fixture
    def ops_agent(self):
        """성능 테스트용 Agent"""
        # 실제 MCP 클라이언트 연결
        return OpsAgent(real_mcp_clients)
    
    @pytest.mark.asyncio
    async def test_single_query_performance(self, ops_agent):
        """단일 쿼리 성능 테스트"""
        query = "CPU 사용률 높은 Pod 찾아줘"
        
        # 10회 반복 측정
        durations = []
        for _ in range(10):
            start_time = time.time()
            result = await ops_agent.process(query)
            duration = time.time() - start_time
            durations.append(duration)
            
            assert result["status"] == "success"
        
        # 성능 기준 검증
        avg_duration = statistics.mean(durations)
        p95_duration = statistics.quantiles(durations, n=20)[18]  # 95th percentile
        
        assert avg_duration < 3.0, f"Average duration {avg_duration}s exceeds 3s limit"
        assert p95_duration < 10.0, f"P95 duration {p95_duration}s exceeds 10s limit"
        
        print(f"Performance Results:")
        print(f"  Average: {avg_duration:.2f}s")
        print(f"  P95: {p95_duration:.2f}s")
        print(f"  Min: {min(durations):.2f}s")
        print(f"  Max: {max(durations):.2f}s")
    
    @pytest.mark.asyncio
    async def test_concurrent_queries_performance(self, ops_agent):
        """동시 쿼리 성능 테스트"""
        queries = [
            "CPU 사용률 분석해줘",
            "메모리 부족 Pod 찾아줘", 
            "네트워크 트래픽 확인해줘",
            "스토리지 사용량 분석해줘"
        ] * 25  # 총 100개 쿼리
        
        async def execute_query(query):
            start_time = time.time()
            result = await ops_agent.process(query)
            duration = time.time() - start_time
            return duration, result["status"]
        
        # 동시 실행
        start_time = time.time()
        tasks = [execute_query(query) for query in queries]
        results = await asyncio.gather(*tasks)
        total_time = time.time() - start_time
        
        # 결과 분석
        durations = [r[0] for r in results]
        success_count = sum(1 for r in results if r[1] == "success")
        
        throughput = len(queries) / total_time
        success_rate = success_count / len(queries)
        
        # 성능 기준 검증
        assert throughput >= 50, f"Throughput {throughput:.1f} QPS below 50 QPS requirement"
        assert success_rate >= 0.95, f"Success rate {success_rate:.2%} below 95% requirement"
        
        print(f"Concurrent Performance Results:")
        print(f"  Throughput: {throughput:.1f} QPS")
        print(f"  Success Rate: {success_rate:.2%}")
        print(f"  Average Duration: {statistics.mean(durations):.2f}s")
```

### 4.2 메모리 누수 테스트

```python
# tests/performance/test_memory_leaks.py
import gc
import psutil
import pytest
import asyncio

@pytest.mark.performance
class TestMemoryLeaks:
    """메모리 누수 테스트"""
    
    @pytest.mark.asyncio
    async def test_memory_usage_stability(self, ops_agent):
        """장시간 실행 시 메모리 안정성 테스트"""
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # 1000번 쿼리 실행
        for i in range(1000):
            await ops_agent.process("테스트 쿼리")
            
            # 100번마다 메모리 체크
            if i % 100 == 0:
                gc.collect()  # 가비지 컬렉션 강제 실행
                current_memory = process.memory_info().rss / 1024 / 1024
                memory_growth = current_memory - initial_memory
                
                print(f"Iteration {i}: Memory usage {current_memory:.1f}MB (+{memory_growth:.1f}MB)")
                
                # 메모리 증가량이 500MB를 초과하면 누수 의심
                assert memory_growth < 500, f"Memory growth {memory_growth:.1f}MB suggests memory leak"
```

---

## 5. 품질 게이트 및 릴리즈 기준

### 5.1 품질 게이트 정의

#### **PR 승인 기준 (모든 팀 필수)**
```yaml
# 품질 게이트 체크리스트
code_quality_gates:
  static_analysis:
    - [ ] Black 포맷팅 통과
    - [ ] Ruff 린팅 통과 (0개 이슈)
    - [ ] MyPy 타입 체킹 통과
    - [ ] Bandit 보안 스캔 통과 (HIGH/CRITICAL 0개)
    
  testing:
    - [ ] 모든 단위 테스트 통과
    - [ ] 코드 커버리지 80% 이상
    - [ ] 새로운 코드 커버리지 100%
    - [ ] 통합 테스트 통과 (해당 시)
    
  documentation:
    - [ ] 모든 공개 함수/클래스에 Docstring
    - [ ] 복잡한 로직에 주석 추가
    - [ ] API 변경 시 문서 업데이트
    - [ ] README 및 사용 가이드 업데이트
    
  performance:
    - [ ] 성능 테스트 기준 통과
    - [ ] 메모리 누수 없음
    - [ ] 응답 시간 요구사항 충족
    
  review:
    - [ ] 2명 이상 코드 리뷰 승인
    - [ ] 아키텍처 변경 시 Lead 승인
    - [ ] 보안 관련 변경 시 Security 팀 승인
```

### 5.2 릴리즈 기준

#### **릴리즈 체크리스트**
```yaml
# 릴리즈 품질 기준
release_criteria:
  functionality:
    - [ ] 모든 핵심 기능 정상 작동
    - [ ] 주요 사용자 시나리오 E2E 테스트 통과
    - [ ] 하위 호환성 보장 (Breaking Change 문서화)
    - [ ] 알려진 Critical/High 버그 0개
    
  stability:
    - [ ] 7일 이상 staging 환경 안정성 확인
    - [ ] 메모리 누수 없음
    - [ ] 성능 저하 없음
    - [ ] 에러율 1% 미만
    
  security:
    - [ ] 보안 스캔 통과
    - [ ] 의존성 취약점 없음
    - [ ] 시크릿 관리 적절
    - [ ] RBAC 설정 검증
    
  operations:
    - [ ] 모니터링 대시보드 업데이트
    - [ ] 알림 규칙 설정
    - [ ] 롤백 계획 수립
    - [ ] 운영 문서 업데이트
    
  documentation:
    - [ ] 릴리즈 노트 작성
    - [ ] API 문서 업데이트
    - [ ] 마이그레이션 가이드 (필요시)
    - [ ] 사용자 가이드 업데이트
```

---

## 6. 테스트 데이터 및 환경

### 6.1 테스트 데이터 관리

#### **테스트 픽스처 표준**
```python
# tests/fixtures/data_fixtures.py (모든 팀 공통)
import pytest
from typing import Dict, List, Any

@pytest.fixture
def sample_pod_data() -> List[Dict[str, Any]]:
    """표준 Pod 테스트 데이터"""
    return [
        {
            "name": "test-pod-1",
            "namespace": "default",
            "status": "Running",
            "cpu_usage": 45.2,
            "memory_usage": 67.8,
            "restart_count": 0
        },
        {
            "name": "test-pod-2", 
            "namespace": "prod",
            "status": "Running",
            "cpu_usage": 89.5,
            "memory_usage": 92.1,
            "restart_count": 3
        }
    ]

@pytest.fixture
def mock_prometheus_response() -> Dict[str, Any]:
    """Prometheus 응답 Mock 데이터"""
    return {
        "status": "success",
        "data": {
            "resultType": "vector",
            "result": [
                {
                    "metric": {"pod": "test-pod", "namespace": "default"},
                    "value": [1625097600, "0.75"]
                }
            ]
        }
    }

@pytest.fixture(scope="session")
def test_cluster_config():
    """테스트용 클러스터 설정"""
    return {
        "cluster_name": "test-cluster",
        "namespaces": ["default", "kube-system", "test"],
        "mock_services": {
            "prometheus": "http://localhost:9090",
            "grafana": "http://localhost:3000"
        }
    }
```

### 6.2 테스트 환경 구성

#### **Docker Compose 테스트 환경**
```yaml
# docker-compose.test.yml
version: '3.8'

services:
  # MCP 서버들 (테스트용)
  kom-mcp-mock:
    image: mock-mcp-server:latest
    ports:
      - "50051:50051"
    environment:
      - SERVER_TYPE=kom-sdk
      - MOCK_DATA_FILE=/data/kom-mock-data.json
    volumes:
      - ./tests/fixtures/mcp-data:/data
      
  prometheus-mcp-mock:
    image: mock-mcp-server:latest
    ports:
      - "50052:50052"
    environment:
      - SERVER_TYPE=prometheus
      - MOCK_DATA_FILE=/data/prometheus-mock-data.json
    volumes:
      - ./tests/fixtures/mcp-data:/data
      
  kubescape-mcp-mock:
    image: mock-mcp-server:latest
    ports:
      - "50055:50055"
    environment:
      - SERVER_TYPE=kubescape
      - MOCK_DATA_FILE=/data/kubescape-mock-data.json
    volumes:
      - ./tests/fixtures/mcp-data:/data

  # 실제 의존성 서비스들 (통합 테스트용)
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
      
  postgresql:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: test_k8s_ops
      POSTGRES_USER: test_user
      POSTGRES_PASSWORD: test_password
    ports:
      - "5432:5432"
    volumes:
      - ./tests/fixtures/sql:/docker-entrypoint-initdb.d
```

---

## 📋 **팀별 테스트 및 품질 체크리스트**

### **TeamA (Operations & Performance)**
- [ ] MasterOrchestrator 단위 테스트 (90% 커버리지)
- [ ] OpsAgent 통합 테스트 (실제 MCP 연동)
- [ ] 성능 테스트 기준 통과 (3초 평균 응답)
- [ ] 메모리 누수 테스트 통과
- [ ] 공통 테스트 유틸리티 및 픽스처 구현

### **TeamB (Security & Compliance)**  
- [ ] SecurityAgent 보안 테스트 (취약점 스캔 통과)
- [ ] Kubescape/OPA MCP 통합 테스트
- [ ] 보안 관련 에러 처리 테스트
- [ ] 컴플라이언스 검증 자동화 테스트
- [ ] 정적 보안 분석 (Bandit) 통과

### **TeamC (Deployment & GitOps)**
- [ ] DeploymentAgent 배포 시나리오 테스트
- [ ] ArgoCD MCP 통합 테스트
- [ ] 롤백 기능 E2E 테스트  
- [ ] 멀티 환경 배포 테스트
- [ ] GitOps 워크플로우 자동화 테스트

---

## 📖 **세부 구현 가이드 (테스트 및 품질 기반)**

### **🧪 테스트 전략 및 자동화**
> **📖 테스트 전략**: [테스트 자동화](../../k8s-agents-series/development/02-testing-strategy.md) - 단위/통합/E2E 테스트 전략, Mock MCP 서버, 성능 테스트 구현
> **📖 환경 설정**: [개발 환경 구축](../../k8s-agents-series/development/01-environment-setup.md) - 테스트 환경 구성, Docker 컨테이너, uv 패키지 관리
> **📖 디버깅 가이드**: [디버깅 전략](../../k8s-agents-series/development/04-debugging-guide.md) - 테스트 실패 디버깅, 로그 분석, 성능 프로파일링

### **🚀 CI/CD 및 배포 자동화**
> **📖 배포 가이드**: [CI/CD 파이프라인](../../k8s-agents-series/development/03-deployment-guide.md) - GitHub Actions 워크플로우, 자동화된 테스트, 배포 파이프라인
> **📖 배포 아키텍처**: [배포 아키텍처](../../k8s-agents-series/architecture/04-deployment-architecture.md) - 테스트 환경 배포, 스테이징/프로덕션 전략
> **📖 운영 절차**: [운영 표준화](../../k8s-agents-series/operations/05-operational-procedures.md) - 품질 게이트, 릴리즈 프로세스, 롤백 절차

### **📊 성능 및 모니터링 검증**
> **📖 성능 메트릭**: [성능 측정](../../k8s-agents-series/operations/04-performance-metrics.md) - 성능 테스트 기준, SLA 지표, 벤치마크 설정
> **📖 모니터링 설정**: [모니터링 시스템](../../k8s-agents-series/operations/01-monitoring-setup.md) - 테스트 메트릭 수집, 품질 대시보드, 테스트 결과 모니터링
> **📖 로깅 시스템**: [중앙화 로깅](../../k8s-agents-series/operations/02-logging-system.md) - 테스트 로그 분석, 에러 추적, 테스트 결과 로깅
> **📖 알림 시스템**: [알림 자동화](../../k8s-agents-series/operations/03-alerting-system.md) - 테스트 실패 알림, 품질 게이트 위반 통지

### **🏗️ 시스템 아키텍처 테스트**
> **📖 시스템 개요**: [시스템 아키텍처](../../k8s-agents-series/architecture/01-system-overview.md) - 전체 시스템 통합 테스트, 컴포넌트 검증
> **📖 핵심 컴포넌트**: [컴포넌트 설계](../../k8s-agents-series/architecture/02-core-components.md) - BaseAgent 테스트, MCP 클라이언트 테스트 패턴
> **📖 기술 스택**: [기술 스택 아키텍처](../../k8s-agents-series/architecture/03-technology-stack.md) - 기술 스택 검증, 의존성 테스트

### **🤖 Agent 및 MCP 테스트 패턴**
> **📖 MasterOrchestrator**: [마스터 오케스트레이터](../../k8s-agents-series/agents/01-master-orchestrator.md) - 쿼리 분류 테스트, 라우팅 로직 검증
> **📖 OpsAgent**: [운영 에이전트](../../k8s-agents-series/agents/02-ops-agent.md) - 성능 분석 테스트, 비용 최적화 테스트
> **📖 SecurityAgent**: [보안 에이전트](../../k8s-agents-series/agents/03-security-agent.md) - 보안 스캔 테스트, 컴플라이언스 검증
> **📖 DeploymentAgent**: [배포 에이전트](../../k8s-agents-series/agents/04-deployment-agent.md) - GitOps 워크플로우 테스트, 배포 시나리오 검증
> **📖 Agent 통신**: [에이전트 간 통신](../../k8s-agents-series/agents/05-agent-communication.md) - Agent 간 통합 테스트, 협력 패턴 검증

### **🔌 MCP 통합 테스트**
> **📖 MCP 패턴**: [MCP 표준 패턴](../../k8s-agents-series/mcp-integration/06-mcp-patterns.md) - MCP 서버 테스트 패턴, Mock 구현, 에러 핸들링 테스트
> **📖 kom-sdk MCP**: [kom-sdk 테스트](../../k8s-agents-series/mcp-integration/01-kom-sdk-integration.md) - Kubernetes 도구 MCP 서버 테스트, 통합 검증
> **📖 Prometheus MCP**: [Prometheus MCP 테스트 (Phase 2)](../../k8s-agents-series/mcp-integration/02-prometheus-integration.md) - 메트릭 수집 MCP 테스트, 성능 모니터링 검증 (Phase 2 계획)
> **📖 Kubescape MCP**: [Kubescape MCP 테스트](../../k8s-agents-series/mcp-integration/03-kubescape-integration.md) - 포괄적 보안 스캔 MCP 테스트, 취약점 및 컴플라이언스 검증
> **📖 FluentBit MCP**: [FluentBit MCP 테스트 (Phase 3)](../../k8s-agents-series/mcp-integration/04-fluentbit-integration.md) - 로그 수집 MCP 테스트, 로그 분석 검증 (Phase 3 계획)

### **💡 실제 시나리오 E2E 테스트**
> **📖 성능 분석**: [성능 분석 시나리오](../../k8s-agents-series/scenarios/01-performance-analysis.md) - 성능 분석 E2E 테스트, 실제 사용자 워크플로우 검증
> **📖 비용 최적화**: [비용 최적화 시나리오](../../k8s-agents-series/scenarios/02-cost-optimization.md) - 비용 분석 E2E 테스트, 최적화 권장사항 검증
> **📖 보안 스캔**: [보안 스캔 시나리오](../../k8s-agents-series/scenarios/03-security-scanning.md) - 보안 스캔 E2E 테스트, 취약점 탐지 시나리오
> **📖 배포 문제 해결**: [배포 트러블슈팅](../../k8s-agents-series/scenarios/04-deployment-troubleshooting.md) - 배포 문제 해결 E2E 테스트, 롤백 시나리오
> **📖 멀티 에이전트 협력**: [에이전트 협력](../../k8s-agents-series/scenarios/05-multi-agent-coordination.md) - 멀티 Agent 협력 E2E 테스트, 복합 시나리오 검증

---

## 📚 **관련 문서**

- [시스템 아키텍처](01-system-architecture.md) - 전체 시스템 구조 및 테스트 대상
- [기술 스택 표준](02-tech-stack-standards.md) - 개발 도구 및 테스트 도구
- [공통 인터페이스](03-common-interfaces.md) - 테스트해야 할 인터페이스 명세
- [통합점 명세](04-integration-points.md) - 통합 테스트 시나리오
- [배포 인프라](05-deployment-infrastructure.md) - 테스트 환경 및 모니터링

---

**문서 상태**: v1.0 | **최종 수정**: 2025-08-03 | **다음 리뷰**: 매주 금요일