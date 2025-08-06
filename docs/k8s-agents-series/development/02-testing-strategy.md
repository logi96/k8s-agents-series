# K8s 지능형 운영 시스템 - 테스트 전략

> **K8s 지능형 운영 시스템** - 종합적인 테스트 전략 및 품질 보증  
> 단위 테스트부터 성능 테스트까지 완전 자동화된 테스트 파이프라인

## 📖 문서 네비게이션

- [환경 설정](01-environment-setup.md)
- **[테스트 전략](02-testing-strategy.md)** ← 현재 문서
- [배포 가이드](03-deployment-guide.md)
- [디버깅 가이드](04-debugging-guide.md)

---

## 1. 테스트 전략 개요

### 1.1 테스트 피라미드

```yaml
테스트 레벨별 구성:

성능 테스트 (5%):
  - 부하 테스트
  - 응답 시간 측정
  - 메모리 사용량 분석
  - 동시성 테스트

통합 테스트 (25%):
  - End-to-End 시나리오
  - MCP 서버 통합
  - 에이전트 협력 검증
  - 실제 클러스터 테스트

단위 테스트 (70%):
  - 개별 컴포넌트 테스트
  - Mock을 활용한 격리 테스트
  - 빠른 피드백 루프
  - 높은 코드 커버리지
```

### 1.2 품질 목표

```yaml
코드 품질 지표:
  - 단위 테스트 커버리지: >80%
  - 통합 테스트 커버리지: 100% (주요 시나리오)
  - 성능 기준: 평균 응답시간 <5초
  - 동시성: 100+ 동시 사용자 지원

자동화 수준:
  - CI/CD 파이프라인: 100% 자동화
  - 테스트 실행: 모든 PR에서 자동 실행
  - 성능 회귀 검출: 자동 알림
  - 코드 품질 검사: pre-commit hooks
```

---

## 2. 단위 테스트

### 2.1 운영 에이전트 테스트

```python
# agents/ops_agent/tests/test_agent.py
import pytest
from unittest.mock import Mock, AsyncMock, patch
from k8s_ops_agent import OpsAgent
import json

@pytest.fixture
def mock_mcp_clients():
    """Mock MCP clients for testing."""
    kom_client = Mock()
    kom_client.call_tool = AsyncMock()
    
    prom_client = Mock()
    prom_client.call_tool = AsyncMock()
    
    # Fluentbit MCP 클라이언트 (신규)
    fluentbit_client = Mock()
    fluentbit_client.call_tool = AsyncMock()
    
    # kubernetes-mcp-server 클라이언트 (신규)
    kubernetes_client = Mock()
    kubernetes_client.call_tool = AsyncMock()
    
    return {
        "kom": kom_client,
        "prometheus": prom_client,
        "fluentbit": fluentbit_client,
        "kubernetes": kubernetes_client
    }

@pytest.mark.asyncio
async def test_analyze_resource_usage(mock_mcp_clients):
    """Test resource usage analysis."""
    # Mock 응답 설정
    mock_mcp_clients["kom"].call_tool.return_value = {
        "data": [
            {
                "namespace": "default",
                "pod_name": "app-1",
                "cpu_usage_percent": 85,
                "memory_usage_percent": 70,
                "cpu_requests": 500,
                "memory_requests": 1024
            }
        ]
    }
    
    mock_mcp_clients["prometheus"].call_tool.return_value = {
        "data": {
            "result": [
                {
                    "metric": {"pod": "app-1"},
                    "values": [[1234567890, "0.85"]]
                }
            ]
        }
    }
    
    agent = OpsAgent(mock_mcp_clients)
    result = await agent.analyze_resource_usage("default")
    
    assert result["status"] == "success"
    assert len(result["data"]["data"]) == 1
    assert result["metrics"]["avg_cpu_usage"] == 85
    assert "summary" in result
    
    # 신규 MCP 서버 통합 검증
    mock_mcp_clients["fluentbit"].call_tool.assert_called()
    mock_mcp_clients["kubernetes"].call_tool.assert_called()

@pytest.mark.asyncio
async def test_detect_anomalies(mock_mcp_clients):
    """Test anomaly detection."""
    # CPU 스파이크 시뮬레이션
    mock_mcp_clients["prometheus"].call_tool.side_effect = [
        # CPU spikes
        {
            "data": [
                {"metric": {"pod": "app-1"}, "value": [1234567890, "0.95"]}
            ]
        },
        # Memory pressure
        {
            "data": [
                {"metric": {"pod": "app-2"}, "value": [1234567890, "0.92"]}
            ]
        },
        # Pod restarts
        {
            "data": [
                {"metric": {"pod": "app-3"}, "value": [1234567890, "5"]}
            ]
        },
        # Node pressure
        {"data": []}
    ]
    
    agent = OpsAgent(mock_mcp_clients)
    result = await agent.detect_anomalies(30)
    
    assert result["status"] == "success"
    assert len(result["anomalies"]) >= 3
    assert result["anomalies"][0]["severity"] in ["critical", "high"]
    assert "recommendations" in result

@pytest.mark.asyncio
async def test_recommend_scaling_scale_up(mock_mcp_clients):
    """Test scaling recommendations for scale up."""
    mock_mcp_clients["kom"].call_tool.side_effect = [
        # High resource usage
        {
            "data": [
                {
                    "pod_name": "app-1-abc",
                    "cpu_usage_percent": 85,
                    "memory_usage_percent": 82,
                    "cpu_requests": 1000
                }
            ]
        },
        # No HPA exists
        {"data": []}
    ]
    
    agent = OpsAgent(mock_mcp_clients)
    result = await agent.recommend_scaling()
    
    assert result["status"] == "success"
    assert len(result["recommendations"]) > 0
    assert result["recommendations"][0]["type"] == "scale_up"
    assert len(result["actions"]) > 0
    assert "kubectl autoscale" in result["actions"][0]["command"]

@pytest.mark.asyncio
async def test_calculate_cost_optimization(mock_mcp_clients):
    """Test cost optimization calculations."""
    mock_mcp_clients["kom"].call_tool.side_effect = [
        # Node resources
        {
            "data": [
                {
                    "node_name": "node-1",
                    "cpu_capacity": 4,
                    "memory_capacity": 8192,
                    "instance_type": "t3.large"
                }
            ]
        },
        # Utilization
        {
            "data": [{
                "total_cpu_requests": 1,
                "total_cpu_usage": 0.5,
                "total_memory_requests": 2048,
                "total_memory_usage": 1024
            }]
        },
        # Idle nodes query
        {"data": []}
    ]
    
    agent = OpsAgent(mock_mcp_clients)
    result = await agent.calculate_cost_optimization()
    
    assert result["status"] == "success"
    assert "current_monthly_cost" in result
    assert "potential_savings" in result
    assert float(result["savings_percentage"].rstrip("%")) >= 0

@pytest.mark.asyncio
async def test_error_handling(mock_mcp_clients):
    """Test error handling in agent."""
    # 에러 시뮬레이션
    mock_mcp_clients["kom"].call_tool.side_effect = Exception("Connection failed")
    
    agent = OpsAgent(mock_mcp_clients)
    
    # process 메소드가 에러를 적절히 처리하는지 확인
    result = await agent.process("analyze performance")
    
    assert result["status"] == "error"
    assert "Connection failed" in result["error"]
```

### 2.2 마스터 에이전트 테스트

```python
# agents/master/tests/test_orchestrator.py
import pytest
from unittest.mock import Mock, AsyncMock
from k8s_ops_master import MasterOrchestrator, TaskType

@pytest.fixture
def master_orchestrator():
    """Create master orchestrator for testing."""
    return MasterOrchestrator()

@pytest.mark.asyncio
async def test_task_classification(master_orchestrator):
    """Test task classification logic."""
    # Performance query
    tasks = await master_orchestrator.classify_task("API 서버가 느려요")
    assert TaskType.PERFORMANCE in tasks
    
    # Cost query
    tasks = await master_orchestrator.classify_task("비용을 절감하고 싶어요")
    assert TaskType.COST in tasks
    
    # Security query
    tasks = await master_orchestrator.classify_task("보안 취약점을 확인해주세요")
    assert TaskType.SECURITY in tasks
    
    # Multi-type query
    tasks = await master_orchestrator.classify_task("성능과 보안 모두 확인해주세요")
    assert TaskType.PERFORMANCE in tasks
    assert TaskType.SECURITY in tasks

@pytest.mark.asyncio
async def test_agent_routing(master_orchestrator):
    """Test agent routing functionality."""
    with patch.object(master_orchestrator, '_init_ops_agent') as mock_init:
        with patch.object(master_orchestrator, 'ops_agent') as mock_agent:
            mock_agent.process = AsyncMock(return_value={"status": "success"})
            
            tasks = [TaskType.PERFORMANCE]
            results = await master_orchestrator.route_to_agent(tasks, "test query")
            
            assert len(results) == 1
            assert results[0]["status"] == "success"
            mock_agent.process.assert_called_once()

@pytest.mark.asyncio
async def test_result_synthesis(master_orchestrator):
    """Test result synthesis from multiple agents."""
    results = [
        {
            "status": "success",
            "summary": "High CPU usage detected",
            "recommendations": ["Scale up pods"],
            "actions": [{"description": "Add HPA", "command": "kubectl autoscale..."}]
        },
        {
            "status": "success", 
            "summary": "Memory pressure found",
            "recommendations": ["Increase memory limits"],
            "actions": [{"description": "Update limits", "command": "kubectl set resources..."}]
        }
    ]
    
    synthesized = master_orchestrator.synthesize_results(results)
    
    assert synthesized["status"] == "success"
    assert len(synthesized["summary"]) == 2
    assert len(synthesized["recommendations"]) == 2
    assert len(synthesized["actions"]) == 2
```

### 2.3 MCP 클라이언트 테스트

```python
# mcp_wrappers/tests/test_mcp_base.py
import pytest
from unittest.mock import Mock, AsyncMock, patch
from mcp_wrappers.base_client import BaseMCPClient, MCPError

@pytest.fixture
def mock_mcp_client():
    """Create mock MCP client."""
    client = BaseMCPClient("localhost", 50051, "test-server")
    client.connection = Mock()
    return client

@pytest.mark.asyncio
async def test_call_tool_success(mock_mcp_client):
    """Test successful tool call."""
    # Mock 성공 응답
    mock_response = {
        "status": "success",
        "data": {"result": "test result"}
    }
    mock_mcp_client.connection.call = AsyncMock(return_value=mock_response)
    
    result = await mock_mcp_client.call_tool("test_tool", {"param": "value"})
    
    assert result["status"] == "success"
    assert result["data"]["result"] == "test result"
    mock_mcp_client.connection.call.assert_called_once_with(
        "test_tool", {"param": "value"}
    )

@pytest.mark.asyncio
async def test_call_tool_with_retry(mock_mcp_client):
    """Test tool call with retry logic."""
    # 첫 번째 호출 실패, 두 번째 호출 성공
    mock_mcp_client.connection.call = AsyncMock(side_effect=[
        Exception("Connection timeout"),
        {"status": "success", "data": {"result": "success"}}
    ])
    
    result = await mock_mcp_client.call_tool("test_tool", {})
    
    assert result["status"] == "success"
    assert mock_mcp_client.connection.call.call_count == 2

@pytest.mark.asyncio
async def test_circuit_breaker_open(mock_mcp_client):
    """Test circuit breaker functionality."""
    # 연속 실패로 회로 차단기 열림
    mock_mcp_client.connection.call = AsyncMock(side_effect=Exception("Connection failed"))
    
    # 실패 임계값까지 호출
    for _ in range(5):
        with pytest.raises(MCPError):
            await mock_mcp_client.call_tool("test_tool", {})
    
    # 회로 차단기가 열린 상태에서 호출
    with pytest.raises(MCPError) as exc_info:
        await mock_mcp_client.call_tool("test_tool", {})
    
    assert "Circuit breaker is open" in str(exc_info.value)
```

---

## 3. 통합 테스트

### 3.1 End-to-End 시나리오 테스트

```python
# tests/integration/test_e2e.py
import pytest
import asyncio
from k8s_ops_master import MasterOrchestrator
import os

@pytest.mark.integration
@pytest.mark.skipif(
    os.getenv("SKIP_INTEGRATION_TESTS", "true").lower() == "true",
    reason="Integration tests require live MCP servers"
)
class TestEndToEnd:
    
    @pytest.fixture
    async def master(self):
        """Create master orchestrator for tests."""
        orchestrator = MasterOrchestrator()
        yield orchestrator
        # Cleanup if needed
        
    @pytest.mark.asyncio
    async def test_performance_query(self, master):
        """Test performance analysis query."""
        response = await master.process(
            "Why is my API service in production namespace running slow?"
        )
        
        assert response is not None
        assert "현재 상태 분석" in response or "Current Status" in response
        assert "권장 조치" in response or "Recommended Actions" in response
        
    @pytest.mark.asyncio
    async def test_cost_optimization_query(self, master):
        """Test cost optimization query."""
        response = await master.process(
            "How can I reduce my cluster costs?"
        )
        
        assert response is not None
        assert "비용" in response.lower() or "cost" in response.lower()
        assert "절감" in response or "savings" in response.lower()
        
    @pytest.mark.asyncio
    async def test_security_scan_query(self, master):
        """Test security scanning query."""
        response = await master.process(
            "Scan nginx:latest image for vulnerabilities"
        )
        
        assert response is not None
        assert "보안" in response or "security" in response.lower()
        
    @pytest.mark.asyncio
    async def test_multi_agent_coordination(self, master):
        """Test coordination between multiple agents."""
        response = await master.process(
            "Analyze performance issues and check for security vulnerabilities"
        )
        
        # 여러 에이전트의 결과가 통합되었는지 확인
        assert response is not None
        assert any(word in response.lower() for word in ["성능", "performance"])
        assert any(word in response.lower() for word in ["보안", "security"])
        
    @pytest.mark.asyncio
    async def test_korean_query(self, master):
        """Test Korean language query processing."""
        response = await master.process(
            "프로덕션 환경의 메모리 사용률이 너무 높아요"
        )
        
        assert response is not None
        assert len(response) > 100  # 의미있는 응답인지 확인
        
    @pytest.mark.asyncio
    async def test_complex_troubleshooting(self, master):
        """Test complex troubleshooting scenario."""
        response = await master.process(
            "My pods keep restarting every few minutes, "
            "memory usage is high, and users are complaining about timeouts"
        )
        
        assert response is not None
        # 다양한 측면이 분석되었는지 확인
        assert any(word in response.lower() for word in ["restart", "재시작"])
        assert any(word in response.lower() for word in ["memory", "메모리"])
        assert any(word in response.lower() for word in ["timeout", "타임아웃"])
```

### 3.2 MCP 서버 통합 테스트

```python
# tests/integration/test_mcp_integration.py
import pytest
import asyncio
from mcp_wrappers.kom_mcp import KomMCPClient
from mcp_wrappers.prometheus_mcp import PrometheusMCPClient

@pytest.mark.integration
class TestMCPIntegration:
    
    @pytest.fixture
    async def kom_client(self):
        """Create KOM MCP client."""
        client = KomMCPClient("localhost", 50051)
        await client.connect()
        yield client
        await client.disconnect()
    
    @pytest.fixture
    async def prometheus_client(self):
        """Create Prometheus MCP client."""
        client = PrometheusMCPClient("http://localhost:9090")
        yield client
    
    @pytest.mark.asyncio
    async def test_kom_list_pods(self, kom_client):
        """Test KOM pod listing."""
        result = await kom_client.call_tool("list_pods", {"namespace": "default"})
        
        assert result["status"] == "success"
        assert "data" in result
        assert isinstance(result["data"], list)
    
    @pytest.mark.asyncio
    async def test_prometheus_query(self, prometheus_client):
        """Test Prometheus query."""
        result = await prometheus_client.call_tool(
            "query", 
            {"query": "up", "time": "now"}
        )
        
        assert result["status"] == "success"
        assert "data" in result
    
    @pytest.mark.asyncio
    async def test_mcp_server_health(self):
        """Test all MCP servers health."""
        import aiohttp
        
        servers = [
            ("KOM", "http://localhost:50051/health"),
            ("Fluentbit", "http://localhost:50052/health"),
            ("Kubernetes MCP", "http://localhost:50053/health"),
            ("Kubescape", "http://localhost:50054/health"),
        ]
        
        async with aiohttp.ClientSession() as session:
            for name, url in servers:
                try:
                    async with session.get(url, timeout=5) as response:
                        assert response.status == 200
                        data = await response.json()
                        assert data.get("status") == "healthy"
                except Exception as e:
                    pytest.skip(f"{name} MCP server not available: {e}")
```

---

## 4. 성능 테스트

### 4.1 응답 시간 및 동시성 테스트

```python
# tests/performance/test_load.py
import pytest
import asyncio
import time
from k8s_ops_master import MasterOrchestrator

@pytest.mark.performance
class TestPerformance:
    
    @pytest.mark.asyncio
    async def test_response_time(self):
        """Test response time under normal load."""
        master = MasterOrchestrator()
        
        queries = [
            "Show me high CPU pods",
            "Analyze cluster costs",
            "Check security vulnerabilities",
            "List failing deployments",
            "Show pod restart reasons"
        ]
        
        response_times = []
        
        for query in queries:
            start = time.time()
            await master.process(query)
            response_times.append(time.time() - start)
            
        avg_response_time = sum(response_times) / len(response_times)
        max_response_time = max(response_times)
        
        # 성능 기준
        assert avg_response_time < 5.0  # 평균 5초 이내
        assert max_response_time < 10.0  # 최대 10초 이내
        
    @pytest.mark.asyncio
    async def test_concurrent_requests(self):
        """Test handling concurrent requests."""
        master = MasterOrchestrator()
        
        queries = [
            "Analyze namespace default",
            "Check production performance",
            "Scan for vulnerabilities",
            "Calculate cost savings",
            "Show scaling recommendations"
        ]
        
        start = time.time()
        
        # 동시 요청
        tasks = [master.process(query) for query in queries]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        elapsed = time.time() - start
        
        # 모든 요청이 성공했는지 확인
        errors = [r for r in results if isinstance(r, Exception)]
        assert len(errors) == 0
        
        # 동시 처리 성능 확인
        assert elapsed < 15.0  # 15초 이내 완료
        
    @pytest.mark.asyncio
    async def test_memory_usage(self):
        """Test memory usage under load."""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        master = MasterOrchestrator()
        
        # 100개 요청 처리
        for i in range(100):
            await master.process(f"Analyze pod pod-{i}")
            
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # 메모리 증가량 확인
        assert memory_increase < 500  # 500MB 이하 증가

    @pytest.mark.asyncio
    async def test_stress_load(self):
        """Test system under stress load."""
        master = MasterOrchestrator()
        
        # 스트레스 시나리오: 50개 동시 요청
        stress_queries = [
            "전체 클러스터 성능 분석해줘",
            "모든 네임스페이스 비용 분석",
            "보안 취약점 전체 스캔",
            "배포 상태 전체 확인"
        ]
        
        start_time = time.time()
        
        # 50개 동시 태스크 생성
        tasks = []
        for i in range(50):
            query = stress_queries[i % len(stress_queries)]
            tasks.append(master.process(f"{query} (request {i})"))
        
        # 모든 태스크 실행
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        elapsed_time = time.time() - start_time
        
        # 결과 분석
        successful_results = [r for r in results if not isinstance(r, Exception)]
        error_results = [r for r in results if isinstance(r, Exception)]
        
        success_rate = len(successful_results) / len(results)
        
        # 스트레스 테스트 기준
        assert success_rate >= 0.95  # 95% 이상 성공
        assert elapsed_time < 60.0   # 60초 이내 완료
        
        print(f"Stress test results:")
        print(f"  Success rate: {success_rate*100:.1f}%")
        print(f"  Total time: {elapsed_time:.1f}s")
        print(f"  Avg time per request: {elapsed_time/len(tasks):.2f}s")
```

### 4.2 메모리 누수 테스트

```python
# tests/performance/test_memory_leak.py
import pytest
import gc
import psutil
import os
import asyncio
from k8s_ops_master import MasterOrchestrator

@pytest.mark.performance
class TestMemoryLeak:
    
    @pytest.mark.asyncio
    async def test_long_running_memory_leak(self):
        """Test for memory leaks in long-running scenarios."""
        master = MasterOrchestrator()
        process = psutil.Process(os.getpid())
        
        memory_samples = []
        
        # 1000회 반복 실행
        for i in range(1000):
            await master.process(f"성능 분석 요청 {i}")
            
            # 매 100회마다 메모리 사용량 측정
            if i % 100 == 0:
                gc.collect()  # 가비지 컬렉션 강제 실행
                memory_mb = process.memory_info().rss / 1024 / 1024
                memory_samples.append(memory_mb)
                
                # 메모리 증가 추세 확인
                if len(memory_samples) > 2:
                    # 최근 3개 샘플의 증가 추세
                    recent_samples = memory_samples[-3:]
                    memory_growth = recent_samples[-1] - recent_samples[0]
                    
                    # 200MB 이상 증가시 경고
                    if memory_growth > 200:
                        print(f"Warning: Memory growth of {memory_growth:.1f}MB detected")
        
        # 전체 메모리 증가량 확인
        total_growth = memory_samples[-1] - memory_samples[0]
        assert total_growth < 300, f"Memory leak detected: {total_growth:.1f}MB growth"
        
        print(f"Memory leak test completed:")
        print(f"  Initial memory: {memory_samples[0]:.1f}MB")
        print(f"  Final memory: {memory_samples[-1]:.1f}MB")
        print(f"  Total growth: {total_growth:.1f}MB")
```

---

## 5. 테스트 자동화 및 CI/CD

### 5.1 전체 테스트 실행 스크립트

```bash
#!/bin/bash
# scripts/test_all.sh

set -e

echo "🧪 Running comprehensive test suite..."

# 환경 변수 설정
export PYTHONPATH=$(pwd)
export ENV=test
export LOG_LEVEL=WARNING

# 색상 정의
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# 로깅 함수
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 테스트 결과 추적
tests_passed=0
tests_failed=0

run_test_suite() {
    local suite_name="$1"
    local test_path="$2"
    local test_args="$3"
    
    log_info "Running $suite_name..."
    
    if uv run pytest $test_path $test_args; then
        log_success "$suite_name passed"
        ((tests_passed++))
    else
        log_error "$suite_name failed"
        ((tests_failed++))
    fi
}

# 1. 코드 품질 검사
log_info "Running code quality checks..."
if uv run ruff check . && uv run black --check . && uv run mypy agents/ --ignore-missing-imports; then
    log_success "Code quality checks passed"
else
    log_error "Code quality checks failed"
    exit 1
fi

# 2. 단위 테스트
run_test_suite "Unit Tests" "agents/*/tests/ mcp_wrappers/*/tests/ interfaces/*/tests/" "-v --cov=agents --cov=mcp_wrappers --cov=interfaces --cov-report=html --cov-report=term"

# 3. 통합 테스트 (선택적)
if [ "${RUN_INTEGRATION_TESTS:-false}" = "true" ]; then
    export SKIP_INTEGRATION_TESTS=false
    run_test_suite "Integration Tests" "tests/integration/" "-v -m integration"
fi

# 4. 성능 테스트 (선택적)
if [ "${RUN_PERFORMANCE_TESTS:-false}" = "true" ]; then
    run_test_suite "Performance Tests" "tests/performance/" "-v -m performance --tb=short"
fi

# 5. 보안 검사
log_info "Running security scan..."
if uv run bandit -r agents/ mcp_wrappers/ interfaces/ shared/; then
    log_success "Security scan passed"
else
    log_warning "Security scan found issues"
fi

# 6. 의존성 검사
log_info "Checking for outdated dependencies..."
uv run pip list --outdated

# 테스트 결과 요약
total_tests=$((tests_passed + tests_failed))
if [ $total_tests -eq 0 ]; then
    log_warning "No tests were run"
else
    success_rate=$(( tests_passed * 100 / total_tests ))
    
    echo ""
    echo "🏁 Test Suite Summary"
    echo "===================="
    echo "  Tests passed: $tests_passed"
    echo "  Tests failed: $tests_failed"
    echo "  Success rate: $success_rate%"
    echo "  Coverage report: htmlcov/index.html"
    
    if [ $tests_failed -eq 0 ]; then
        log_success "All tests passed! 🎉"
        exit 0
    else
        log_error "Some tests failed"
        exit 1
    fi
fi
```

### 5.2 CI/CD 파이프라인 설정

```yaml
# .github/workflows/test.yml
name: Test Suite

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

env:
  PYTHON_VERSION: '3.11'
  UV_VERSION: '0.6.0'

jobs:
  code-quality:
    runs-on: ubuntu-latest
    name: Code Quality Checks
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: ${{ env.PYTHON_VERSION }}
    
    - name: Install uv
      run: |
        curl -LsSf https://astral.sh/uv/install.sh | sh
        echo "$HOME/.cargo/bin" >> $GITHUB_PATH
    
    - name: Install dependencies
      run: uv sync
    
    - name: Run ruff
      run: uv run ruff check .
    
    - name: Run black
      run: uv run black --check .
    
    - name: Run mypy
      run: uv run mypy agents/ --ignore-missing-imports

  unit-tests:
    runs-on: ubuntu-latest
    name: Unit Tests
    needs: code-quality
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: ${{ env.PYTHON_VERSION }}
    
    - name: Install uv
      run: |
        curl -LsSf https://astral.sh/uv/install.sh | sh
        echo "$HOME/.cargo/bin" >> $GITHUB_PATH
    
    - name: Install dependencies
      run: uv sync
    
    - name: Run unit tests
      run: |
        uv run pytest agents/*/tests/ mcp_wrappers/*/tests/ interfaces/*/tests/ \
          -v --cov=agents --cov=mcp_wrappers --cov=interfaces \
          --cov-report=xml --cov-report=term
    
    - name: Upload coverage to Codecov
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml
        fail_ci_if_error: true

  integration-tests:
    runs-on: ubuntu-latest
    name: Integration Tests
    needs: unit-tests
    if: github.event_name == 'push' || contains(github.event.pull_request.labels.*.name, 'integration-tests')
    
    services:
      prometheus:
        image: prom/prometheus:latest
        ports:
          - 9090:9090
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: ${{ env.PYTHON_VERSION }}
    
    - name: Set up kubectl
      uses: azure/setup-kubectl@v3
      with:
        version: 'v1.28.0'
    
    - name: Set up kind
      uses: helm/kind-action@v1.4.0
      with:
        cluster_name: test-cluster
    
    - name: Install uv
      run: |
        curl -LsSf https://astral.sh/uv/install.sh | sh
        echo "$HOME/.cargo/bin" >> $GITHUB_PATH
    
    - name: Install dependencies
      run: uv sync
    
    - name: Start mock MCP servers
      run: |
        uv run python scripts/mock_mcp_servers.py &
        sleep 5
    
    - name: Run integration tests
      env:
        SKIP_INTEGRATION_TESTS: false
      run: |
        uv run pytest tests/integration/ -v -m integration

  performance-tests:
    runs-on: ubuntu-latest
    name: Performance Tests
    needs: unit-tests
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: ${{ env.PYTHON_VERSION }}
    
    - name: Install uv
      run: |
        curl -LsSf https://astral.sh/uv/install.sh | sh
        echo "$HOME/.cargo/bin" >> $GITHUB_PATH
    
    - name: Install dependencies
      run: uv sync
    
    - name: Run performance tests
      run: |
        uv run pytest tests/performance/ -v -m performance --tb=short
    
    - name: Upload performance results
      uses: actions/upload-artifact@v3
      with:
        name: performance-results
        path: performance-results.json

  security-scan:
    runs-on: ubuntu-latest
    name: Security Scan
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: ${{ env.PYTHON_VERSION }}
    
    - name: Install uv
      run: |
        curl -LsSf https://astral.sh/uv/install.sh | sh
        echo "$HOME/.cargo/bin" >> $GITHUB_PATH
    
    - name: Install dependencies
      run: uv sync
    
    - name: Run Bandit security scan
      run: |
        uv run bandit -r agents/ mcp_wrappers/ interfaces/ shared/ \
          -f json -o bandit-report.json || true
    
    - name: Upload security scan results
      uses: actions/upload-artifact@v3
      with:
        name: security-scan-results
        path: bandit-report.json
```

### 5.3 Pre-commit Hooks

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
      - id: check-merge-conflict
      - id: debug-statements

  - repo: https://github.com/psf/black
    rev: 23.12.1
    hooks:
      - id: black
        language_version: python3.11

  - repo: https://github.com/charliermarsh/ruff-pre-commit
    rev: v0.1.8
    hooks:
      - id: ruff
        args: [--fix, --exit-non-zero-on-fix]

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.8.0
    hooks:
      - id: mypy
        additional_dependencies: [types-all]
        args: [--ignore-missing-imports]

  - repo: local
    hooks:
      - id: test-quick
        name: Quick Unit Tests
        entry: uv run pytest agents/master/tests/ -x
        language: system
        pass_filenames: false
        stages: [commit]
```

---

## 6. 테스트 데이터 및 픽스처

### 6.1 공통 테스트 픽스처

```python
# tests/conftest.py - 공통 테스트 설정
import pytest
import asyncio
from unittest.mock import Mock, AsyncMock
from typing import Dict, Any

@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
def mock_k8s_data():
    """Mock Kubernetes data for testing."""
    return {
        "pods": [
            {
                "name": "app-1-abc123",
                "namespace": "production",
                "status": "Running",
                "cpu_usage_percent": 75,
                "memory_usage_percent": 60,
                "restart_count": 0,
                "node": "worker-1"
            },
            {
                "name": "app-2-def456", 
                "namespace": "production",
                "status": "Running",
                "cpu_usage_percent": 90,
                "memory_usage_percent": 85,
                "restart_count": 3,
                "node": "worker-2"
            }
        ],
        "nodes": [
            {
                "name": "worker-1",
                "cpu_capacity": "4",
                "memory_capacity": "8Gi",
                "cpu_usage_percent": 65,
                "memory_usage_percent": 70
            }
        ]
    }

@pytest.fixture
def mock_prometheus_data():
    """Mock Prometheus metrics data."""
    return {
        "cpu_usage": {
            "status": "success",
            "data": {
                "result": [
                    {
                        "metric": {"pod": "app-1"},
                        "values": [[1640995200, "0.75"]]
                    }
                ]
            }
        },
        "memory_usage": {
            "status": "success", 
            "data": {
                "result": [
                    {
                        "metric": {"pod": "app-1"},
                        "values": [[1640995200, "0.60"]]
                    }
                ]
            }
        }
    }

@pytest.fixture
def sample_queries():
    """Sample test queries."""
    return [
        "프로덕션 네임스페이스의 CPU 사용률을 확인해줘",
        "높은 메모리 사용률을 가진 Pod을 찾아줘",
        "비용 최적화 방안을 제안해줘",
        "nginx 이미지의 보안 취약점을 스캔해줘",
        "실패한 배포를 찾아서 롤백해줘"
    ]

@pytest.mark.asyncio
@pytest.fixture
async def master_orchestrator_with_mocks():
    """Master orchestrator with mocked dependencies."""
    from k8s_ops_master import MasterOrchestrator
    
    orchestrator = MasterOrchestrator()
    
    # Mock MCP clients
    orchestrator.mcp_clients = {
        "kom": Mock(),
        "prometheus": Mock(),
        "fluentbit": Mock(),
        "kubernetes": Mock(),
        "kubescape": Mock()
    }
    
    # Mock agents
    orchestrator.ops_agent = Mock()
    orchestrator.security_agent = Mock()
    orchestrator.deployment_agent = Mock()
    
    return orchestrator
```

---

## 다음 단계

테스트 전략을 완료했다면, 다음으로 배포 가이드를 살펴보세요.

**[배포 가이드 →](03-deployment-guide.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: QA 엔지니어, 개발자, DevOps 엔지니어
- **필수 배경 지식**: pytest, CI/CD, 성능 테스트
- **예상 읽기 시간**: 20분