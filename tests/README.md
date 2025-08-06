# 🧪 K8s Intelligent Operations System - Testing Strategy Guide

> **종합 테스트 전략 가이드** - 멀티 에이전트 시스템의 체계적 품질 관리  
> 3팀 독립 개발과 80% 커버리지를 동시에 달성하는 테스트 전략

## 🎯 **프로젝트 테스트 전략**

### **시스템 복잡성**
K8s Intelligent Operations System은 다음의 복잡한 요소들을 포함합니다:

- **멀티 에이전트 아키텍처**: MasterOrchestrator + 3개 전문 에이전트
- **MCP 통합**: 3개 핵심 MCP 서버와 비동기 통신
- **AI/NLP 처리**: 자연어 의도 분류, 비결정적 응답
- **K8s 통합**: 실제 클러스터와의 복잡한 상호작용

### **테스트 철학**
1. **계층별 분리**: Unit(70%) → Integration(20%) → E2E(10%)
2. **팀별 독립성**: 의존성 최소화로 블로킹 시간 <3일 달성
3. **실용적 품질**: 80% 커버리지 + <3s 응답시간 + 보안 스캔 통과
4. **지속적 개선**: 메트릭 기반 테스트 성능 최적화

---

## 👥 **팀별 테스트 가이드 (누가)**

### **🎯 TeamA - Critical Path (다른 팀을 블록하지 않는 전략)**

#### **책임 영역**
- `tests/unit/teamA/test_master_orchestrator.py` - 쿼리 분류 & 에이전트 라우팅
- `tests/unit/teamA/test_base_agent.py` - 모든 에이전트의 기본 인터페이스
- `tests/unit/teamA/test_mcp_client.py` - MCP 통신 기본 클래스
- `tests/unit/teamA/test_ops_agent.py` - 성능/비용 최적화 에이전트

#### **개발 우선순위**
```python
# Week 1-2: 핵심 인터페이스 (다른 팀 대기 중!)
class TestMasterOrchestrator:
    async def test_classify_task_korean_performance(self):
        """'CPU 사용률' → TaskType.PERFORMANCE 분류 테스트"""
        pass
    
    async def test_classify_task_korean_security(self):
        """'보안 스캔' → TaskType.SECURITY 분류 테스트"""
        pass
    
    async def test_register_agent_teamb_security(self):
        """TeamB SecurityAgent 등록 테스트"""
        pass

class TestBaseAgent:
    async def test_standard_interface(self):
        """TeamB/C가 상속할 표준 인터페이스 테스트"""
        pass
```

#### **Mock 제공 전략**
```python
# TeamB/C가 사용할 Mock 제공
class MockMasterOrchestrator:
    """TeamB/C 독립 개발용 Mock"""
    async def register_agent(self, agent_type: str, agent: Any):
        return {"status": "success", "mock": True}
```

### **🔒 TeamB - Security (60% 독립 개발 전략)**

#### **책임 영역**
- `tests/unit/teamB/test_security_agent.py` - 보안 취약점 스캔 & 컴플라이언스
- `tests/unit/teamB/test_kubescape_mcp.py` - Kubescape MCP 클라이언트 테스트
- `tests/unit/teamB/test_opa_mcp.py` - OPA 정책 평가 테스트
- `tests/integration/test_security_mcp_integration.py` - 보안 MCP 통합

#### **독립 개발 패턴**
```python
# Mock BaseAgent로 독립 개발
class MockBaseAgent:
    """TeamA BaseAgent 완성 전까지 사용"""
    def __init__(self, mcp_clients: Dict[str, Any]):
        self.mcp_clients = mcp_clients
        self.logger = Mock()

class TestSecurityAgent:
    async def test_vulnerability_scan_with_mock(self):
        """Mock 환경에서 취약점 스캔 테스트"""
        # Mock 기반 독립 테스트
        pass
    
    async def test_policy_evaluation_independent(self):
        """정책 평가 로직 독립 테스트"""
        pass
```

#### **통합 시점 (Week 3+)**
```python
# TeamA 완성 후 실제 통합
class TestSecurityAgentIntegration:
    async def test_with_real_base_agent(self):
        """실제 BaseAgent 상속 후 통합 테스트"""
        pass
```

### **🚀 TeamC - Deployment (60% 독립 개발 전략)**

#### **책임 영역**
- `tests/unit/teamC/test_deployment_agent.py` - GitOps & 배포 관리
- `tests/unit/teamC/test_argocd_mcp.py` - ArgoCD MCP 클라이언트
# TODO: Phase 3 계획
# - `tests/unit/teamC/test_fluentbit_mcp.py` - FluentBit 로그 분석 (Phase 3)
- `tests/e2e/test_deployment_workflows.py` - 전체 배포 워크플로우

#### **독립 개발 패턴**
```python
class TestDeploymentAgent:
    async def test_gitops_workflow_mock(self):
        """Mock 환경에서 GitOps 워크플로우 테스트"""
        pass
    
    async def test_log_analysis_independent(self):
        """로그 분석 로직 독립 테스트"""
        pass
```

---

## 🏗️ **테스트 구조별 용도 (어떤 용도)**

### **📁 tests/unit/ (70% - 단위 테스트)**

#### **tests/unit/teamA/ - 핵심 인터페이스**
- **목적**: 다른 팀의 기반이 되는 핵심 컴포넌트 검증
- **범위**: MasterOrchestrator, BaseAgent, MCPClient 기본 클래스
- **중요도**: 🔴 Critical (다른 팀 블로킹 방지)

#### **tests/unit/teamB/ - 보안 도메인**
- **목적**: 보안 취약점 스캔, 컴플라이언스 체크 로직 검증
- **범위**: SecurityAgent, Kubescape/OPA MCP 클라이언트
- **특수성**: CVSS 점수 계산, 정책 평가 로직

#### **tests/unit/teamC/ - 배포 도메인**
- **목적**: GitOps, 배포 자동화, 로그 분석 로직 검증
- **범위**: DeploymentAgent, ArgoCD MCP 클라이언트
- **특수성**: 배포 상태 추적, 로그 패턴 매칭

### **📁 tests/integration/ (20% - 통합 테스트)**

#### **MCP 서버 통신 테스트**
```python
class TestMCPIntegration:
    async def test_kom_mcp_connectivity(self):
        """KOM MCP 서버 연결 및 도구 호출 테스트"""
        pass
    
    # TODO: Phase 2 계획
    # async def test_prometheus_mcp_metrics(self):
    #     """Prometheus MCP 메트릭 수집 테스트 (Phase 2)"""
        pass
```

#### **에이전트 간 협력 테스트**
```python
class TestAgentCoordination:
    async def test_master_to_security_routing(self):
        """MasterOrchestrator → SecurityAgent 라우팅"""
        pass
```

### **📁 tests/e2e/ (10% - End-to-End 테스트)**

#### **실제 K8s 시나리오**
```python
class TestK8sWorkflows:
    async def test_pod_troubleshooting_workflow(self):
        """Pod 문제 → 진단 → 해결책 제시 전체 플로우"""
        pass
    
    async def test_security_scan_pipeline(self):
        """보안 스캔 → 취약점 발견 → 수정 제안 플로우"""
        pass
```

### **📁 tests/performance/ - 성능 테스트**

#### **부하 테스트**
```python
async def test_concurrent_query_handling():
    """50개 동시 쿼리 처리 성능 테스트"""
    # 목표: 평균 <3초, p95 <10초
    pass
```

### **📁 tests/fixtures/ - 테스트 데이터**

#### **Mock 데이터 & K8s 리소스**
```python
# K8s 리소스 샘플
SAMPLE_POD_HIGH_CPU = {
    "metadata": {"name": "high-cpu-pod"},
    "status": {"phase": "Running"},
    "spec": {"containers": [...]},
    # CPU 사용률 90% 시뮬레이션
}

# MCP 응답 샘플
KUBESCAPE_VULNERABILITY_RESPONSE = {
    "vulnerabilities": [
        {"severity": "CRITICAL", "cve": "CVE-2023-1234"},
        # 샘플 취약점 데이터
    ]
}
```

---

## ⚡ **실행 방법 (어떻게)**

### **로컬 개발 환경**

#### **팀별 독립 테스트**
```bash
# TeamA - 핵심 컴포넌트 (다른 팀 대기 해제용)
uv run pytest tests/unit/teamA/ -v
uv run pytest tests/unit/teamA/test_master_orchestrator.py::TestMasterOrchestrator::test_classify_task_korean -v

# TeamB - 보안 도메인 (독립 실행 가능)
uv run pytest tests/unit/teamB/ -v  
uv run pytest tests/unit/teamB/ -m "not integration" -v  # Mock 기반만

# TeamC - 배포 도메인 (독립 실행 가능)
uv run pytest tests/unit/teamC/ -v
uv run pytest tests/unit/teamC/ -m "not integration" -v  # Mock 기반만
```

#### **통합 테스트 (MCP 서버 필요)**
```bash
# MCP 서버 상태 확인
curl -f http://kom-mcp-service:50051/health
# TODO: Phase 2 계획
# curl -f http://prometheus-mcp-service:50052/health

# 통합 테스트 실행
uv run pytest tests/integration/ -v -m integration
```

#### **E2E 테스트 (K8s 클러스터 필요)**
```bash
# K8s 클러스터 연결 확인
kubectl cluster-info

# E2E 테스트 실행
uv run pytest tests/e2e/ -v -m e2e --tb=short
```

#### **성능 테스트**
```bash
# 부하 테스트 (50 동시 요청)
uv run pytest tests/performance/ -v -m performance
```

#### **전체 테스트 + 커버리지**
```bash
# 80% 커버리지 강제 적용
uv run pytest --cov=agents --cov=shared --cov-fail-under=80

# HTML 리포트 생성
uv run pytest --cov=agents --cov-report=html
open htmlcov/index.html
```

### **CI/CD 파이프라인**

#### **팀별 독립 파이프라인**
```yaml
# .github/workflows/test-teamA.yml
name: TeamA Tests
on:
  push:
    paths: ['agents/master/**', 'agents/ops_agent/**', 'tests/unit/teamA/**']
jobs:
  test-teamA:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run TeamA Tests
        run: uv run pytest tests/unit/teamA/ --cov-fail-under=80
```

#### **전체 통합 파이프라인**
```yaml
# .github/workflows/integration.yml
name: Integration Tests
on: [pull_request]
jobs:
  integration:
    runs-on: ubuntu-latest
    services:
      kom-mcp:
        image: kom-mcp:latest
        ports: ['50051:50051']
    steps:
      - name: Run Integration Tests
        run: uv run pytest tests/integration/ tests/e2e/
```

---

## 🔧 **테스트 작성 패턴**

### **비동기 테스트 (pytest-asyncio)**

```python
import pytest
import asyncio
from unittest.mock import AsyncMock, Mock

class TestOpsAgent:
    @pytest.fixture
    def ops_agent(self, mock_mcp_clients):
        return OpsAgent(mcp_clients=mock_mcp_clients)
    
    @pytest.mark.asyncio
    async def test_analyze_cpu_usage_success(self, ops_agent):
        # Arrange
        ops_agent.mcp_clients["kom"].call_tool = AsyncMock(return_value={
            "status": "success",
            "data": [{"pod_name": "test-pod", "cpu_usage": 85.5}]
        })
        
        # Act
        result = await ops_agent.analyze_cpu_usage("default")
        
        # Assert
        assert result["status"] == "success"
        assert len(result["recommendations"]) > 0
        assert "CPU 사용률이 높습니다" in result["analysis"]
```

### **MCP 클라이언트 모킹**

```python
@pytest.fixture
def mock_mcp_clients():
    """모든 MCP 클라이언트 Mock 생성"""
    return {
        "kom": Mock(call_tool=AsyncMock()),
        # TODO: Phase 2/3 계획
        # "prometheus": Mock(call_tool=AsyncMock()),  # Phase 2
        "kubescape": Mock(call_tool=AsyncMock()),
        "argocd": Mock(call_tool=AsyncMock()),
        # "fluentbit": Mock(call_tool=AsyncMock()),  # Phase 3
    }
```

### **AI/NLP 응답 테스트 (비결정적 결과)**

```python
class TestMasterOrchestrator:
    @pytest.mark.asyncio
    async def test_classify_task_korean_variations(self, master):
        """한국어 쿼리 변형에 대한 의도 분류 테스트"""
        queries = [
            "CPU 사용률 확인해줘",
            "cpu 사용량이 높아",
            "프로세서 사용량 체크",
            "시피유 점유율 보여줘"
        ]
        
        for query in queries:
            result = await master.classify_task(query)
            assert TaskType.PERFORMANCE in result
            # 비결정적이지만 일관성 있는 분류 검증
```

### **K8s 리소스 Fixture 활용**

```python
@pytest.fixture
def sample_k8s_pods():
    """테스트용 K8s Pod 데이터"""
    return [
        {
            "metadata": {"name": "high-cpu-pod", "namespace": "default"},
            "status": {"phase": "Running"},
            "metrics": {"cpu_usage": 90.0, "memory_usage": 512}
        },
        {
            "metadata": {"name": "normal-pod", "namespace": "default"},
            "status": {"phase": "Running"},
            "metrics": {"cpu_usage": 15.0, "memory_usage": 128}
        }
    ]
```

---

## 🔍 **디버깅 & 트러블슈팅**

### **MCP 통신 문제**

#### **연결 문제 진단**
```bash
# MCP 서버 상태 확인
curl -X POST http://kom-mcp-service:50051/health
# TODO: Phase 2 계획
# telnet prometheus-mcp-service 50052

# MCP 통신 로그 확인
export DEBUG_MCP=true
uv run pytest tests/unit/teamA/test_mcp_client.py -v -s
```

#### **일반적인 MCP 오류들**
```python
# TimeoutError: MCP 서버 응답 없음
# → MCP 서버 상태 확인, 네트워크 연결 점검

# ConnectionError: MCP 서버 접근 불가  
# → 서비스 디스커버리, 포트 포워딩 확인

# ToolNotFoundError: MCP 도구 없음
# → MCP 서버 버전, 도구 목록 확인
```

### **비동기 코드 디버깅**

#### **Deadlock 방지**
```python
class TestAsyncDebugging:
    @pytest.mark.asyncio
    async def test_with_timeout(self):
        """타임아웃으로 무한 대기 방지"""
        try:
            result = await asyncio.wait_for(
                slow_operation(), timeout=5.0
            )
        except asyncio.TimeoutError:
            pytest.fail("Operation timed out")
```

#### **상세 로깅**
```python
import structlog
logger = structlog.get_logger(__name__)

async def debug_agent_processing(query: str):
    request_id = uuid.uuid4().hex[:8]
    logger.info("Processing started", 
               request_id=request_id, query=query[:100])
    
    try:
        result = await process_query(query)
        logger.info("Processing completed", 
                   request_id=request_id, status="success")
        return result
    except Exception as e:
        logger.error("Processing failed", 
                    request_id=request_id, error=str(e))
        raise
```

### **성능 병목 지점 분석**

#### **프로파일링**
```python
import cProfile
import pstats

def profile_agent_performance():
    """에이전트 성능 프로파일링"""
    profiler = cProfile.Profile()
    profiler.enable()
    
    # 테스트 실행
    asyncio.run(run_performance_test())
    
    profiler.disable()
    stats = pstats.Stats(profiler)
    stats.sort_stats('cumulative')
    stats.print_stats(20)  # 상위 20개 함수
```

#### **메모리 사용량 모니터링**
```python
import tracemalloc

async def test_memory_usage():
    """메모리 사용량 추적"""
    tracemalloc.start()
    
    # 테스트 실행
    await process_large_dataset()
    
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    
    assert current < 1024 * 1024 * 100  # 100MB 미만
    assert peak < 1024 * 1024 * 500     # 500MB 미만
```

---

## 🚀 **품질 보장 & CI/CD**

### **커버리지 개선 전략**

#### **현재 커버리지 확인**
```bash
# 팀별 커버리지 확인
uv run pytest tests/unit/teamA/ --cov=agents.master --cov=agents.ops_agent
uv run pytest tests/unit/teamB/ --cov=agents.security_agent  
uv run pytest tests/unit/teamC/ --cov=agents.deployment_agent

# 전체 커버리지 (80% 목표)
uv run pytest --cov=agents --cov-report=html --cov-fail-under=80
```

#### **커버리지 개선 우선순위**
1. **Critical Path (TeamA)**: 95% 이상 (다른 팀 영향)
2. **Business Logic**: 90% 이상 (복잡한 도메인 로직)
3. **MCP Integration**: 85% 이상 (외부 통신)
4. **Utility Functions**: 80% 이상 (보조 기능)

### **코드 품질 게이트**

#### **필수 검사 항목**
```bash
# 포맷팅 (88자 제한)
uv run black --check . --line-length 88

# 린팅 (PEP 8 준수)
uv run ruff check . --fix

# 타입 체킹
uv run mypy agents/ shared/ tests/

# 보안 스캔
uv run bandit -r agents/ shared/ -ll

# 의존성 취약점
uv audit
```

#### **팀별 품질 책임**
- **TeamA**: 인터페이스 안정성, 하위 호환성 보장
- **TeamB**: 보안 코드 리뷰, 취약점 스캔 통과
- **TeamC**: 배포 안정성, 롤백 시나리오 테스트

### **CI/CD 자동화**

#### **Pre-commit 훅**
```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/psf/black
    hooks: [{id: black, language_version: python3.11}]
  - repo: https://github.com/charliermarsh/ruff-pre-commit
    hooks: [{id: ruff}]
  - repo: https://github.com/pre-commit/mirrors-mypy
    hooks: [{id: mypy}]
```

#### **배포 전 검증**
```bash
#!/bin/bash
# scripts/pre-deploy-validation.sh

echo "🔍 Pre-deployment validation..."

# 환경 검증
kubectl cluster-info || exit 1
curl -f http://kom-mcp-service:50051/health || exit 1

# 테스트 실행
uv run pytest --tb=short || exit 1

# 품질 게이트
uv run pytest --cov-fail-under=80 || exit 1
uv run bandit -r agents/ shared/ -ll || exit 1

echo "✅ Pre-deployment validation passed!"
```

---

## 📊 **지속적 개선**

### **테스트 메트릭 모니터링**

#### **핵심 지표**
- **실행 시간**: 전체 테스트 <10분, 단위 테스트 <2분
- **성공률**: >95% (불안정한 테스트 식별)
- **커버리지**: >80% (목표 달성 유지)
- **병렬성**: TeamA/B/C 독립 실행 가능

#### **메트릭 수집**
```python
# tests/conftest.py
import pytest
import time

@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item):
    """테스트 시작 시간 기록"""
    item.start_time = time.time()

@pytest.hookimpl(trylast=True)  
def pytest_runtest_teardown(item):
    """테스트 실행 시간 수집"""
    duration = time.time() - item.start_time
    if duration > 30:  # 30초 초과 시 경고
        pytest.warn(f"Slow test: {item.nodeid} took {duration:.2f}s")
```

### **테스트 성능 최적화**

#### **병렬 실행**
```bash
# pytest-xdist로 병렬 실행
uv run pytest -n auto  # CPU 코어 수만큼 병렬
uv run pytest -n 4     # 4개 프로세스로 병렬
```

#### **테스트 분할**
```bash
# 팀별 분할 실행
uv run pytest tests/unit/teamA/ tests/unit/teamB/ tests/unit/teamC/ -n 3
```

### **새로운 패턴 도입**

#### **Property-based Testing**
```python
from hypothesis import given, strategies as st

class TestQueryClassification:
    @given(st.text(min_size=1, max_size=100))
    async def test_classify_task_robust(self, random_query):
        """무작위 입력에 대한 안정성 테스트"""
        result = await master.classify_task(random_query)
        assert isinstance(result, list)
        # 예외 발생 없이 항상 리스트 반환
```

#### **Mutation Testing**
```bash
# mutmut으로 테스트 품질 검증
pip install mutmut
mutmut run --paths-to-mutate agents/
mutmut results  # 변이 테스트 결과 확인
```

---

## 🎯 **성공 기준**

### **팀별 성공 지표**

#### **TeamA (Critical Path)**
- [ ] MasterOrchestrator 분류 정확도 >95%
- [ ] BaseAgent 인터페이스 100% 테스트 커버리지
- [ ] TeamB/C 블로킹 시간 <3일

#### **TeamB (Security)**
- [ ] 보안 테스트 독립 실행 100%
- [ ] Kubescape/OPA MCP 통합 성공률 >98%
- [ ] 취약점 탐지 정확도 검증

#### **TeamC (Deployment)**
- [ ] 배포 테스트 독립 실행 100%
- [ ] GitOps 워크플로우 E2E 테스트 통과
- [ ] 로그 분석 정확도 검증

### **전체 시스템 성공 지표**
- [ ] 전체 테스트 커버리지 >80%
- [ ] 평균 응답 시간 <3초
- [ ] CI/CD 파이프라인 성공률 >95%
- [ ] 팀 간 독립 개발 성공률 >90%

---

## 💡 **결론**

이 테스트 전략 가이드는 복잡한 멀티 에이전트 시스템에서 **3팀이 독립적으로 개발하면서도 높은 품질을 달성**할 수 있도록 설계되었습니다.

핵심 성공 요소:
- **팀별 독립성**: Mock 패턴으로 블로킹 시간 최소화
- **체계적 구조**: 명확한 책임 분담과 테스트 레벨 분리  
- **실용적 접근**: 바로 사용 가능한 명령어와 예제 제공
- **지속적 개선**: 메트릭 기반 최적화와 새로운 패턴 도입

**이 가이드를 따라 개발하면 복잡한 K8s Intelligent Operations System도 안정적이고 확장 가능한 품질로 구축할 수 있습니다.**

---

📚 **참고 자료**
- `docs/claude/development.md` - 개발 환경 설정
- `docs/claude/tech-standards.md` - 코드 품질 표준
- `docs/claude/teamA-operations.md` - TeamA 상세 가이드
- `docs/claude/teamB-security.md` - TeamB 상세 가이드  
- `docs/claude/teamC-deployment.md` - TeamC 상세 가이드