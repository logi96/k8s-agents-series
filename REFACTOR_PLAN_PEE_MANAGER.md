# PEE Cycle Manager 리팩토링 계획서

## 🎯 목표
2,105라인 단일 파일을 유지보수 가능한 작은 모듈들로 분리

## 📊 현재 문제점
- **파일 크기**: 2,105 라인, 64개 메서드
- **단일 책임 원칙 위배**: 5개 서로 다른 도메인이 하나의 클래스에 혼재
- **테스트 어려움**: 거대한 클래스로 인한 테스트 복잡성
- **개발 생산성 저하**: 코드 탐색, 수정, 리뷰 어려움

## 🔧 리팩토링 전략

### Phase 1: 도메인별 분리 (기존 코드 보존)

#### 1. PEE Phase Executor (`pee_phase_executor.py`)
**책임**: PEE 사이클의 각 단계 실행
```
메서드 (15개):
- _plan_phase()
- _evaluate_phase() 
- _execute_phase()
- _monitoring_phase()
- _retry_phase()
- _execute_cycle_phases()
- _determine_last_successful_phase()
- _execute_plan()
- _execute_rollback()
- _verify_execution_success()
등...
```

#### 2. Plan Generator (`pee_plan_generator.py`) 
**책임**: K8s 계획 생성 및 최적화
```
메서드 (12개):
- _create_plan()
- _generate_enhanced_steps()
- _analyze_query_intent()
- _generate_pod_restart_steps()
- _generate_emergency_resource_steps()
- _generate_optimization_steps()
- _calculate_execution_time()
- _generate_plan_title()
- _extract_kubectl_commands()
등...
```

#### 3. Error & Retry Manager (`pee_error_retry_manager.py`)
**책임**: 오류 분류, 재시도 전략, 회복 메커니즘
```
메서드 (10개):
- _classify_error_advanced()
- _calculate_adaptive_backoff()
- _select_enhanced_retry_strategy()
- _apply_retry_strategy()
- _is_circuit_breaker_open()
- _update_error_stats()
- _update_retry_stats()
등...
```

#### 4. Risk Assessor (`pee_risk_assessor.py`)
**책임**: 클러스터 위험 평가 및 안전성 검증  
```
메서드 (15개):
- _assess_cluster_execution_risk()
- _assess_cluster_health_risk()
- _assess_resource_pressure_risk()
- _assess_operational_complexity_risk()
- _assess_timing_risk()
- _assess_recovery_risk()
- _validate_rollback_feasibility()
등...
```

#### 5. Metrics & Stats Collector (`pee_metrics_collector.py`)
**책임**: 성능 메트릭, 통계, 상태 추적
```
메서드 (8개):
- _update_performance_metrics()
- get_cycle_stats()
- _update_retry_success_rate()
- _record_retry_success()
- health_check()
등...
```

#### 6. Core PEE Cycle Manager (`pee_cycle_manager_v2.py`)
**책임**: 전체 조정, 의존성 주입, 퍼사드 패턴
```
메서드 (4개 핵심):
- __init__()
- initialize()
- execute_pee_cycle()  # 메인 엔트리포인트
- get_recent_cycles()
```

### Phase 2: 인터페이스 정의
```python
# pee_interfaces.py
from abc import ABC, abstractmethod

class PEEPhaseExecutor(ABC):
    @abstractmethod
    async def execute_plan_phase(self, cycle_state: PEECycleState) -> None: ...
    
class PEEPlanGenerator(ABC):
    @abstractmethod
    async def create_plan(self, query: str, cluster_state: ClusterState) -> K8sPlan: ...

class PEEErrorRetryManager(ABC):
    @abstractmethod
    def classify_error(self, error: str) -> tuple[str, Dict[str, Any]]: ...
    
class PEERiskAssessor(ABC):
    @abstractmethod
    async def assess_execution_risk(self, plan: K8sPlan) -> Dict[str, Any]: ...
    
class PEEMetricsCollector(ABC):
    @abstractmethod
    def update_metrics(self, cycle_state: PEECycleState) -> None: ...
```

### Phase 3: 의존성 주입 패턴
```python
class PEECycleManagerV2:
    def __init__(self, 
                 phase_executor: PEEPhaseExecutor,
                 plan_generator: PEEPlanGenerator,
                 error_manager: PEEErrorRetryManager,
                 risk_assessor: PEERiskAssessor,
                 metrics_collector: PEEMetricsCollector):
        self.phase_executor = phase_executor
        self.plan_generator = plan_generator
        # ... 의존성 주입
```

## 🎯 예상 결과

### Before (현재):
```
pee_cycle_manager.py: 2,105 라인, 64개 메서드
- 가독성: 매우 낮음
- 테스트 복잡도: 매우 높음  
- 유지보수성: 매우 낮음
```

### After (리팩토링 후):
```
6개 파일, 평균 300-400 라인:
- pee_phase_executor.py: ~450 라인
- pee_plan_generator.py: ~400 라인  
- pee_error_retry_manager.py: ~300 라인
- pee_risk_assessor.py: ~500 라인
- pee_metrics_collector.py: ~250 라인
- pee_cycle_manager_v2.py: ~200 라인 (퍼사드)

총합: ~2,100 라인 (동일), 가독성 10배 향상
```

## 📋 실행 단계

1. **Step 1**: 인터페이스 정의 파일 작성
2. **Step 2**: 각 도메인별 클래스 구현 (기존 코드 복사/수정)
3. **Step 3**: PEECycleManagerV2 퍼사드 구현
4. **Step 4**: 기존 테스트를 새 구조로 마이그레이션
5. **Step 5**: 통합 테스트로 동작 검증
6. **Step 6**: 기존 pee_cycle_manager.py 삭제

## 🚨 안전장치
- 기존 코드는 삭제 전까지 보존
- 모든 테스트 통과 후에만 마이그레이션
- 점진적 교체 (한 번에 하나씩)
- 롤백 계획 준비

---
*Hard Think 방법론: 문제 발견 즉시 완전 해결, 기술 부채 누적 금지*