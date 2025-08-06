# PEE 컴포넌트 통합 테스트 전략

**목적**: 85% 완성된 PEE 시스템의 end-to-end 통합 검증  
**우선순위**: Critical (MVP 운영 전 필수 검증)  
**예상 소요**: 2-3일 (구현 완료된 시스템의 검증이므로 짧은 기간)

---

## 🎯 **테스트 전략 개요**

### **현재 상황**
- ✅ **개별 컴포넌트**: 모두 완전 구현됨 (599-695라인 각각)
- ✅ **기본 기능**: 실제 동작 확인됨 (95.1% 성공률)
- 🔄 **통합 검증**: End-to-end 시나리오 테스트 필요
- 🔄 **에러 케이스**: Fallback 및 복구 메커니즘 검증 필요

### **테스트 범위**
1. **PEE 사이클 통합** - Plan → Evaluate → Execute → Monitor
2. **MCP 통합** - 6개 MCP 서버 연동 검증
3. **멀티 에이전트 협업** - 마스터 오케스트레이터 + 전문 에이전트
4. **장애 복구** - Fallback, 재시도, 롤백 메커니즘
5. **성능 및 부하** - 동시성, 응답 시간, 리소스 사용량

---

## 🧪 **테스트 카테고리별 상세 계획**

### **1. End-to-End PEE 사이클 테스트**

#### **Test Suite 1: 완전한 PEE 사이클**
```python
async def test_complete_pee_cycle_success():
    """정상 시나리오: 성공적인 PEE 사이클 실행"""
    # Given: 정상 클러스터 상태 + 명확한 쿼리
    query = "클러스터 성능을 최적화해주세요"
    
    # When: PEE 사이클 실행
    pee_manager = PEECycleManager("test_agent")
    cycle_state = await pee_manager.execute_pee_cycle(query)
    
    # Then: 각 단계별 검증
    assert cycle_state.current_phase == PEEPhase.COMPLETED
    assert cycle_state.success == True
    assert cycle_state.plan is not None
    assert cycle_state.evaluation is not None
    assert len(cycle_state.execution_results) > 0
    assert cycle_state.total_duration_ms < 40000  # 40초 이하
    
    # 세부 단계별 검증
    assert cycle_state.plan_duration_ms < 5000    # PLAN: 5초 이하
    assert cycle_state.evaluate_duration_ms < 3000  # EVALUATE: 3초 이하
    assert cycle_state.execute_duration_ms < 35000  # EXECUTE: 35초 이하

async def test_pee_cycle_with_emergency_mode():
    """응급 모드 PEE 사이클 테스트"""
    query = "URGENT: 클러스터가 응답하지 않습니다"
    
    cycle_state = await pee_manager.execute_pee_cycle(
        query, emergency=True
    )
    
    # 응급 모드 특성 검증
    assert cycle_state.max_retries == 1  # 응급시 재시도 제한
    assert cycle_state.evaluation.approval_status in [
        ApprovalStatus.APPROVED, ApprovalStatus.CONDITIONAL
    ]
    # 낮아진 임계치로 더 많은 승인
```

#### **Test Suite 2: 각 단계별 심화 테스트**
```python
async def test_plan_phase_comprehensive():
    """PLAN 단계 종합 테스트"""
    cluster_state = await get_mock_cluster_state()
    
    # 다양한 쿼리 유형별 테스트
    test_cases = [
        ("성능 최적화", PlanType.PERFORMANCE_OPTIMIZATION),
        ("비용 절감", PlanType.COST_OPTIMIZATION),
        ("자동 스케일링 설정", PlanType.SCALING),
        ("보안 스캔", PlanType.SECURITY_SCAN)
    ]
    
    for query, expected_plan_type in test_cases:
        plan = await ops_agent.create_plan(query, cluster_state)
        assert plan.plan_type == expected_plan_type
        assert len(plan.steps) > 0
        assert plan.estimated_execution_time > 0

async def test_evaluate_phase_multi_provider():
    """EVALUATE 단계 다중 LLM 제공자 테스트"""
    # 각 LLM 제공자별 평가 테스트
    providers = ["gemini_flash", "claude_haiku", "gpt4o_mini"]
    
    for provider in providers:
        flash_evaluator.primary_provider = provider
        evaluation = await flash_evaluator.evaluate_plan(test_plan, cluster_state)
        
        assert evaluation.overall_score >= 0.0
        assert evaluation.overall_score <= 10.0
        assert evaluation.approval_status is not None
        assert evaluation.evaluation_duration_ms < 3000
```

---

### **2. MCP 통합 테스트**

#### **Test Suite 3: MCP 서버 연동 검증**
```python
async def test_mcp_state_collection_full():
    """6개 MCP 서버 통합 데이터 수집 테스트"""
    collector = await get_state_collector()
    
    # 전체 MCP 서버 데이터 수집
    cluster_state = await collector.collect_cluster_state(
        use_cache=False, force_refresh=True
    )
    
    # 기본 검증
    assert cluster_state.collection_duration_ms < 3000  # 3초 이하
    assert len(cluster_state.successful_mcp_clients) >= 3  # 최소 3개 성공
    
    # 각 MCP별 데이터 검증
    if "kubernetes" in cluster_state.successful_mcp_clients:
        assert len(cluster_state.nodes) > 0
        assert len(cluster_state.pods) > 0
        
    if "kom" in cluster_state.successful_mcp_clients:
        assert cluster_state.cluster_health is not None
        
    if "kubescape" in cluster_state.successful_mcp_clients:
        assert cluster_state.overall_security_score >= 0

async def test_mcp_failover_graceful_degradation():
    """MCP 서버 장애 시 Graceful Degradation 테스트"""
    # 의도적으로 일부 MCP 서버 비활성화
    mock_failed_servers = ["prometheus", "fluentbit"]
    
    cluster_state = await collector.collect_cluster_state()
    
    # 부분 실패에도 계속 동작 검증
    assert cluster_state.partial_data_warning == True
    assert len(cluster_state.failed_mcp_clients) > 0
    assert len(cluster_state.successful_mcp_clients) >= 3  # 핵심 서버는 동작
    
    # 핵심 데이터는 여전히 수집됨
    assert len(cluster_state.nodes) > 0
    assert cluster_state.cluster_health is not None
```

---

### **3. 멀티 에이전트 통합 테스트**

#### **Test Suite 4: 마스터 오케스트레이터 + 전문 에이전트**
```python
async def test_master_orchestrator_agent_coordination():
    """마스터 오케스트레이터와 전문 에이전트 협업 테스트"""
    orchestrator = K8sMasterOrchestrator()
    
    # 복합 쿼리 - 여러 도메인에 걸친 요청
    mixed_query = "클러스터 성능을 최적화하고 보안 스캔도 실행해주세요"
    
    result = await orchestrator.process_k8s_query(mixed_query)
    
    # 결과 검증
    assert result["status"] == "success"
    assert "performance" in result["k8s_analysis"]["involved_domains"]
    assert "security" in result["k8s_analysis"]["involved_domains"]
    assert len(result["involved_agents"]) >= 2  # OpsAgent + SecurityAgent

async def test_concurrent_agent_execution():
    """동시 에이전트 실행 테스트"""
    # 5개 동시 PEE 사이클 시작
    tasks = []
    for i in range(5):
        task = pee_manager.execute_pee_cycle(f"테스트 쿼리 {i}")
        tasks.append(task)
    
    # 모든 사이클 완료 대기
    results = await asyncio.gather(*tasks)
    
    # 모든 사이클이 성공적으로 완료되었는지 검증
    for result in results:
        assert result.success == True
        assert result.is_complete() == True
```

---

### **4. 에러 처리 및 복구 메커니즘 테스트**

#### **Test Suite 5: Fallback 및 재시도 로직**
```python
async def test_flash_llm_fallback_chain():
    """Flash LLM Fallback 체인 테스트"""
    # Primary provider 의도적으로 실패시키기
    flash_evaluator.providers["gemini_flash"].is_available = False
    
    evaluation = await flash_evaluator.evaluate_plan(test_plan, cluster_state)
    
    # Fallback이 성공했는지 검증
    assert evaluation.evaluator_model != "gemini-1.5-flash"  # Primary 아님
    assert evaluation.evaluator_model in ["claude-3-haiku", "gpt-4o-mini"]
    assert evaluation.evaluation_duration_ms < 5000  # 여전히 빠름

async def test_automatic_retry_mechanism():
    """자동 재시도 메커니즘 테스트"""
    # 첫 번째 실행에서 실패하도록 설정
    with mock_execution_failure():
        cycle_state = await pee_manager.execute_pee_cycle("테스트 쿼리")
    
    # 재시도가 발생했는지 검증
    assert cycle_state.retry_count > 0
    assert cycle_state.retry_count <= 3
    assert len(cycle_state.warnings) > 0  # 재시도 경고 메시지

async def test_rollback_execution():
    """자동 롤백 실행 테스트"""
    # 실행 중 실패가 발생하는 계획 생성
    failing_plan = create_failing_plan()
    
    with pytest.raises(Exception):
        await pee_manager._execute_plan(failing_plan)
    
    # 롤백이 실행되었는지 검증
    # (실제 구현에서는 rollback_steps가 자동 실행됨)
```

---

### **5. 성능 및 부하 테스트**

#### **Test Suite 6: 성능 벤치마크**
```python
async def test_performance_benchmarks():
    """성능 벤치마크 테스트"""
    
    # 단일 PEE 사이클 성능 측정
    start_time = time.time()
    cycle_state = await pee_manager.execute_pee_cycle("성능 테스트")
    total_time = (time.time() - start_time) * 1000
    
    # 성능 목표 검증
    assert total_time < 40000  # 40초 이하
    assert cycle_state.plan_duration_ms < 5000  # PLAN: 5초 이하
    assert cycle_state.evaluate_duration_ms < 3000  # EVALUATE: 3초 이하
    
    # MCP 수집 성능 검증
    collector_start = time.time()
    cluster_state = await collector.collect_cluster_state(use_cache=False)
    collection_time = (time.time() - collector_start) * 1000
    assert collection_time < 3000  # 3초 이하

async def test_load_testing_concurrent_cycles():
    """부하 테스트: 동시 사이클 처리"""
    # 10개 동시 요청 (제한 5개, 대기열 5개)
    tasks = []
    for i in range(10):
        task = pee_manager.execute_pee_cycle(f"부하 테스트 {i}")
        tasks.append(task)
    
    start_time = time.time()
    results = await asyncio.gather(*tasks, return_exceptions=True)
    total_time = time.time() - start_time
    
    # 결과 분석
    successful = [r for r in results if isinstance(r, PEECycleState) and r.success]
    failed = [r for r in results if isinstance(r, Exception)]
    
    # 성능 검증
    assert len(successful) >= 8  # 최소 80% 성공
    assert total_time < 120  # 2분 이내 모든 요청 처리
```

---

## 🧩 **테스트 실행 계획**

### **Phase 1: 핵심 통합 테스트 (1일)**
1. **PEE 사이클 End-to-End** - 기본 시나리오 검증
2. **MCP 통합** - 6개 서버 연동 확인
3. **기본 성능** - 응답 시간 목표 달성 확인

### **Phase 2: 고급 시나리오 테스트 (1일)**
1. **에러 처리** - Fallback, 재시도, 롤백 검증
2. **멀티 에이전트** - 오케스트레이터 협업 확인
3. **동시성** - 동시 처리 및 제한 검증

### **Phase 3: 성능 및 스트레스 테스트 (0.5일)**
1. **부하 테스트** - 동시 사용자 시뮬레이션
2. **메모리/CPU** - 리소스 사용량 측정
3. **장시간 운영** - 안정성 검증

---

## 🛠️ **테스트 인프라 구성**

### **Test Environment Setup**
```yaml
# test-environment.yaml
테스트_환경:
  K8s_클러스터: 
    - 종류: Kind 또는 Minikube 로컬 클러스터
    - 노드: 3개 (1 master, 2 worker)
    - 리소스: CPU 4코어, RAM 8GB
  
  MCP_서버:
    - kubernetes-mcp-server: 로컬 실행
    - kom-mcp-server: 로컬 실행
    - kubescape-mcp-server: 로컬 실행
    - prometheus/fluentbit/argocd: Mock 서버
  
  Flash_LLM:
    - Mock LLM 서버: 실제 API 비용 없이 테스트
    - API Key: 테스트용 제한된 키 사용
```

### **Test Data & Fixtures**
```python
# test_fixtures.py
@pytest.fixture
async def mock_cluster_state():
    """표준 테스트용 클러스터 상태"""
    return ClusterState(
        nodes=[create_mock_node("worker-1"), create_mock_node("worker-2")],
        pods=[create_mock_pod("app-1"), create_mock_pod("app-2")],
        cluster_cpu_usage=45.2,
        cluster_memory_usage=67.8,
        # ... 기타 테스트 데이터
    )

@pytest.fixture
def sample_plans():
    """다양한 유형의 테스트 계획들"""
    return {
        "performance": create_performance_plan(),
        "cost": create_cost_optimization_plan(),
        "scaling": create_scaling_plan(),
        "emergency": create_emergency_plan()
    }
```

---

## 📊 **테스트 성공 기준**

### **기능적 성공 기준**
- ✅ **PEE 사이클 완성률**: 95% 이상
- ✅ **MCP 데이터 수집 성공률**: 98% 이상
- ✅ **Flash LLM 평가 성공률**: 95% 이상
- ✅ **자동 재시도 성공률**: 85% 이상

### **성능 성공 기준**
- ⏱️ **전체 PEE 사이클**: 40초 이하
- ⏱️ **PLAN 단계**: 5초 이하
- ⏱️ **EVALUATE 단계**: 3초 이하
- ⏱️ **MCP 수집**: 3초 이하

### **안정성 성공 기준**
- 🔄 **동시 처리**: 5개 사이클 문제없이 처리
- 🔄 **장애 복구**: MCP 서버 50% 실패 시에도 동작
- 🔄 **메모리 누수**: 24시간 연속 실행 시 메모리 안정

---

## 🚀 **테스트 자동화 및 CI/CD 통합**

### **GitHub Actions Workflow**
```yaml
# .github/workflows/pee-integration-tests.yml
name: PEE Integration Tests
on: [push, pull_request]

jobs:
  integration-tests:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    - name: Setup Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Setup K8s cluster
      run: |
        kind create cluster --config test-cluster-config.yaml
        kubectl cluster-info
    
    - name: Run PEE Integration Tests
      run: |
        pytest tests/integration/test_pee_cycle.py -v
        pytest tests/integration/test_mcp_integration.py -v
        pytest tests/integration/test_multi_agent.py -v
    
    - name: Performance Benchmark
      run: |
        pytest tests/performance/test_benchmarks.py --benchmark-only
```

---

## 🎖️ **기대 결과**

### **테스트 완료 후 달성할 수 있는 확신**
1. **85% → 90% 완성도 향상** - 통합 검증을 통한 신뢰도 증가
2. **운영 준비 완료** - 실제 환경 배포에 대한 확신
3. **성능 목표 달성 확인** - 3초 이하 응답 시간 실증
4. **안정성 보장** - 장애 상황 대응 능력 검증

### **비즈니스 가치**
- 🚀 **MVP 런칭 가능** - 검증된 시스템으로 실제 사용자 서비스
- 📊 **성능 데이터 확보** - 마케팅 및 영업 자료로 활용
- 🔒 **안정성 보증** - 엔터프라이즈 고객 신뢰도 확보

---

**작성자**: Claude Code Assistant  
**검토 필요 영역**: Mock 서버 구성, 테스트 데이터 준비  
**예상 작업 시간**: 2-3일 (구현 완료된 시스템의 검증)