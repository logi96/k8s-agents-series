# Phase 3.2: 성능 검증

## 🎯 목표 및 우선순위

**목표**: 응답 시간 <3초 목표 달성 확인 및 메모리 사용량 최적화, 동시 요청 처리 안정성 검증  
**우선순위**: 높음 (사용자 경험 직접 영향)  
**예상 소요시간**: 3-4시간  
**전제조건**: Phase 1.3, Phase 2.x, Phase 3.1 완료 (E2E 테스트 통과)

---

## 📋 현재 상황 분석

### ✅ 완료된 작업 (이전 Phase들)
- CLI → Agent → MCP 전체 플로우 동작
- 에러 처리 및 사용자 친화적 메시지 시스템
- E2E 테스트 시나리오 6가지 통과

### 🔄 현재 성능 상황
1. **기본 기능 동작 확인됨**
   - 개별 쿼리별 응답 시간 측정 부분적 구현
   - 메모리 누수 없는 기본 동작 확인

2. **성능 목표 달성 여부 미확인**
   - 목표: 평균 응답 시간 <3초
   - 현재: 체계적 성능 측정 시스템 부족
   - 부하 상황에서의 성능 미검증

3. **확장성 및 안정성 검증 필요**
   - 동시 사용자 환경 미테스트
   - 장시간 실행 시 메모리 사용량 패턴 미확인
   - 성능 병목 지점 미식별

---

## 🛠️ 구체적 작업 내용

### 작업 1: 성능 모니터링 시스템 구축

#### 1.1 종합 성능 메트릭 수집기

> **참조**: `common_interfaces_and_patterns.md` > "성능 메트릭 공통 패턴" 섹션

**성능 메트릭 확장**:
```python
@dataclass
class ComprehensivePerformanceMetrics:
    """종합 성능 메트릭"""
    # 응답 시간: response_times, query_processing_times, mcp_call_times, formatting_times
    # 시스템 리소스: memory_usage_samples, cpu_usage_samples, disk_io_samples  
    # 처리량: queries_per_second, concurrent_queries_handled
    # 품질: error_rates, timeout_rates
    # 세션: session_duration, total_queries, successful_queries, failed_queries
    response_times: List[float] = field(default_factory=list)
    memory_usage_samples: List[float] = field(default_factory=list)
    queries_per_second: List[float] = field(default_factory=list)
    error_rates: List[float] = field(default_factory=list)

class AdvancedPerformanceMonitor:
    """고급 성능 모니터링 시스템"""
    
    def __init__(self):
        self.metrics = ComprehensivePerformanceMetrics()
        self.monitoring_active = False
        self.baseline_memory = self._get_current_memory()
        
    async def start_comprehensive_monitoring(self):
        """포괄적 성능 모니터링 시작 - 백그라운드 시스템 리소스 모니터링"""
        return await self._initialize_monitoring_system()
        
    async def stop_comprehensive_monitoring(self):
        """포괄적 성능 모니터링 중지"""
        self.monitoring_active = False
        
        if self.background_monitor_task:
            self.background_monitor_task.cancel()
            try:
                await self.background_monitor_task
            except asyncio.CancelledError:
                pass
    
    async def _continuous_system_monitoring(self):
        """지속적인 시스템 리소스 모니터링"""
        while self.monitoring_active:
            try:
                # 메모리 사용량 샘플링
                current_memory = self._get_current_memory()
                self.metrics.memory_usage_samples.append(current_memory)
                
                # CPU 사용량 샘플링
                current_cpu = self._get_current_cpu()
                self.metrics.cpu_usage_samples.append(current_cpu)
                
                # 디스크 I/O 샘플링
                disk_io = self._get_disk_io_stats()
                self.metrics.disk_io_samples.append(disk_io)
                
                # 타임스탬프 기록
                self.metrics.timestamps.append(datetime.now())
                
                await asyncio.sleep(self.performance_sampling_interval)
                
            except Exception as e:
                # 모니터링 오류가 메인 기능에 영향주지 않도록
                logging.warning(f"Performance monitoring error: {e}")
                await asyncio.sleep(1.0)
    
    def measure_detailed_performance(self, func):
        """상세 성능 측정 데코레이터"""
        if asyncio.iscoroutinefunction(func):
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                if not self.monitoring_active:
                    return await func(*args, **kwargs)
                
                # 전체 시작 시간
                total_start = time.time()
                memory_start = self._get_current_memory()
                
                # 세부 단계별 측정
                performance_breakdown = {}
                
                try:
                    # 쿼리 전처리 시간
                    preprocess_start = time.time()
                    
                    # 실제 함수 실행
                    result = await func(*args, **kwargs)
                    
                    # MCP 호출 시간 (함수 내부에서 측정된 것 추출)
                    mcp_time = getattr(result, '_mcp_call_time', 0)
                    if mcp_time > 0:
                        self.metrics.mcp_call_times.append(mcp_time)
                    
                    # 응답 포맷팅 시간
                    format_start = time.time()
                    # 포맷팅은 이미 완료된 상태라고 가정
                    format_time = 0.01  # 최소 시간
                    
                    self.metrics.formatting_times.append(format_time)
                    self.metrics.successful_queries += 1
                    
                except Exception as e:
                    self.metrics.failed_queries += 1
                    raise
                    
                finally:
                    # 전체 처리 시간 기록
                    total_time = time.time() - total_start
                    memory_end = self._get_current_memory()
                    
                    self.metrics.response_times.append(total_time)
                    self.metrics.total_queries += 1
                    
                    # 메모리 증가량 확인
                    memory_delta = memory_end - memory_start
                    if memory_delta > 10:  # 10MB 이상 증가 시 기록
                        logging.info(f"Query memory increase: {memory_delta:.1f}MB")
                
                return result
                
            return async_wrapper
        else:
            # 동기 함수용 (필요시)
            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs):
                # 동기 함수 성능 측정 로직
                pass
            return sync_wrapper
```

#### 1.2 벤치마크 테스트 스위트

**포괄적 벤치마크 시나리오**:
```python
class PerformanceBenchmarkSuite:
    """성능 벤치마크 테스트 스위트"""
    
    def __init__(self):
        self.monitor = AdvancedPerformanceMonitor()
        self.cli = K8sOpsCLI()
        
    async def run_full_benchmark(self) -> Dict[str, Any]:
        """전체 성능 벤치마크 실행"""
        # 5가지 벤치마크 실행: 기본성능, 부하, 동시성, 메모리, 확장성
        await self.monitor.start_comprehensive_monitoring()
        
        results = await self._execute_all_benchmarks()
        
        await self.monitor.stop_comprehensive_monitoring()
        return self._generate_comprehensive_report(results)
    
    async def _benchmark_basic_performance(self) -> Dict[str, Any]:
        """기본 성능 벤치마크 - 단일 쿼리 응답 시간"""
        # 5가지 기본 쿼리 성능 측정: 노드/Pod/네임스페이스/리소스/서비스
        # 워밍업 → 반복 측정 → 통계 계산
        return await self._measure_basic_query_performance()
    
    async def _benchmark_load_performance(self) -> Dict[str, Any]:
        """부하 성능 테스트 - 연속 쿼리 처리"""
        # 50개 연속 쿼리 실행 → 응답시간 추세 분석 → 메모리 누수 감지
        return await self._execute_load_test_suite()
    
    async def _benchmark_concurrency(self) -> Dict[str, Any]:
        """동시성 성능 테스트"""
        # 8개 쿼리 동시 실행 → 응답시간 분산 분석 → 동시성 안정성 검증
        return await self._execute_concurrency_test()
```

### 작업 2: CLI 성능 최적화 통합

#### 2.1 CLI에 성능 모니터링 통합

**K8sOpsCLI 성능 통합**:
```python
class K8sOpsCLI:
    def __init__(self) -> None:
        # 기존 코드 + 성능 모니터링 통합
        self.performance_monitor = AdvancedPerformanceMonitor()
        self.performance_monitoring_enabled = False
        
    async def enable_performance_profiling(self):
        """상세 성능 프로파일링 활성화"""
        return await self.performance_monitor.start_comprehensive_monitoring()
        
    async def process_query(self, query: str, context: dict[str, Any] | None = None) -> str:
        """쿼리 처리 - 성능 모니터링 통합"""
        # 성능 모니터링 활성화 시 측정, 비활성화 시 일반 실행
        return await self._execute_with_optional_monitoring(query, context)
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """현재 세션 성능 요약"""
        return self.performance_monitor.generate_performance_report()
```

#### 2.2 실시간 성능 명령어 확장

**ChatSession 성능 명령어 추가**:
```python
class ChatSession:
    async def process_user_input(self, user_input: str) -> str:
        """사용자 입력 처리 - 성능 명령어 확장"""
        command = user_input.strip().lower()
        
        # 5가지 성능 명령어: /perf-start, /perf-stop, /perf-report, /benchmark, /perf-optimize
        performance_commands = {
            "/perf-start": self._start_performance_profiling,
            "/perf-stop": self._stop_performance_profiling,
            "/perf-report": self._generate_performance_report,
            "/benchmark": self._run_quick_benchmark,
            "/perf-optimize": self._get_optimization_suggestions
        }
        
        if command in performance_commands:
            return await performance_commands[command]()
        
        return await self._process_regular_input(user_input)
    
    def _format_performance_report(self, summary: Dict[str, Any]) -> str:
        """성능 보고서 포맷팅 - Rich 테이블로 주요 메트릭 표시"""
        return self._create_rich_performance_table(summary)
    
    async def _run_quick_benchmark(self) -> str:
        """빠른 벤치마크 실행 - 기본 성능 테스트만 30초 내 완료"""
        return await self._execute_quick_performance_benchmark()
```

### 작업 3: 성능 최적화 구현

#### 3.1 병목 지점 식별 및 최적화

**주요 최적화 영역**:
```python
class PerformanceOptimizer:
    """성능 최적화 도구"""
    
    @staticmethod
    async def optimize_mcp_calls():
        """MCP 호출 최적화"""
        # 1. 연결 풀링
        # 2. 응답 캐싱 (단기)
        # 3. 배치 처리
        pass
    
    @staticmethod
    def optimize_response_formatting():
        """응답 포맷팅 최적화"""
        # 1. Rich 포맷팅 성능 개선
        # 2. 문자열 연산 최적화
        # 3. 메모리 효율적 처리
        pass
    
    @staticmethod
    async def optimize_error_handling():
        """에러 처리 성능 최적화"""
        # 1. 에러 분류 캐싱
        # 2. 빠른 실패 패턴
        # 3. 예외 객체 재사용
        pass
```

---

## 🧪 성능 테스트 시나리오

### 시나리오 1: 기본 성능 목표 달성 검증

**실행 절차**:
```bash
# 성능 모니터링 시작
uv run k8s-ops chat
> /perf-start

# 다양한 쿼리 실행
> 노드 목록을 보여주세요
> default Pod 상태는?
> 리소스 사용량은?
> 네임스페이스 목록을 알려주세요
> kube-system 서비스는?

# 성능 보고서 확인
> /perf-report
```

**성공 기준**:
- 평균 응답 시간 < 3.0초
- 목표 달성률 > 90%
- 메모리 사용량 < 500MB

### 시나리오 2: 부하 성능 테스트

**실행 절차**:
```bash
# 전체 벤치마크 실행
uv run python scripts/performance_benchmark.py --test=load --queries=100

# 결과 분석
# - 응답 시간 추세 확인
# - 메모리 누수 여부 확인
# - 성능 저하 패턴 분석
```

### 시나리오 3: 동시성 성능 테스트

**실행 절차**:
```bash
# 동시성 테스트 실행
uv run python scripts/performance_benchmark.py --test=concurrency --concurrent=10

# 결과 검증
# - 동시 처리 성공률 > 95%
# - 평균 응답 시간 증가 < 50%
# - 리소스 경합 이슈 없음
```

---

## ✅ 성공 기준

### 필수 성능 목표
- [ ] **평균 응답 시간 < 3초**: 기본 쿼리들의 평균 응답 시간
- [ ] **95% 퍼센타일 < 5초**: 대부분의 쿼리가 5초 내 응답
- [ ] **메모리 사용량 < 500MB**: 피크 메모리 사용량 제한
- [ ] **동시 처리 성공률 > 95%**: 10개 동시 쿼리 처리 성공률

### 추가 성능 목표
- [ ] **성능 등급 A등급 이상**: 종합 성능 평가 80점 이상
- [ ] **메모리 누수 없음**: 장시간 실행 시 메모리 증가 < 100MB
- [ ] **CPU 사용률 < 50%**: 일반적인 사용 시 CPU 효율성
- [ ] **처리량 > 2 QPS**: 초당 2개 이상 쿼리 처리

---

## 🔧 기술적 요구사항

### 성능 측정 도구
```bash
# Python 프로파일링 도구
uv add memory-profiler>=0.61.0     # 메모리 프로파일링
uv add psutil>=5.9.0               # 시스템 리소스 모니터링
uv add py-spy>=0.3.0               # CPU 프로파일링 (옵션)
```

### 시스템 요구사항
```bash
# 최소 시스템 사양 (테스트 환경)
CPU: 2 cores
RAM: 4GB
Disk: 10GB 여유 공간

# 권장 시스템 사양
CPU: 4 cores
RAM: 8GB
Disk: 20GB 여유 공간
```

### 모니터링 설정
```python
# 성능 로깅 설정
import logging
performance_logger = logging.getLogger("performance")
performance_logger.setLevel(logging.INFO)

# 메트릭 수집 간격
PERFORMANCE_SAMPLING_INTERVAL = 0.1  # 100ms
MEMORY_CHECK_INTERVAL = 1.0          # 1초
```

---

## 🚨 위험 요소 및 대응

### 주요 위험 요소
1. **성능 모니터링 오버헤드**
   - 모니터링 자체가 성능에 미치는 영향
   - 백그라운드 리소스 수집으로 인한 부하

2. **환경별 성능 차이**
   - 개발/테스트/프로덕션 환경 간 성능 차이
   - 하드웨어 사양에 따른 결과 변동

3. **네트워크 지연 변수**
   - MCP 서버 응답 시간의 네트워크 의존성
   - 클러스터 상태에 따른 응답 시간 변동

### 대응 방안
- 성능 모니터링 오버헤드 < 5% 유지
- 환경별 기준값 설정 및 상대적 성능 평가
- 네트워크 지연을 고려한 타임아웃 설정
- 성능 테스트 결과의 통계적 유의성 확보

---

## 📊 완료 후 다음 단계

Phase 3.2 완료 후:
- **Phase 3.3**: 사용자 경험 검증에서 성능 만족도 측정
- **지속적 모니터링**: 프로덕션 환경 성능 모니터링 시스템 구축
- **성능 최적화**: 병목 지점 개선 및 추가 최적화

**기대 효과**:
- 사용자 만족도 90% 이상
- 시스템 응답성 대폭 개선
- 확장 가능한 성능 기반 마련

---

## 📝 작업 완료 체크리스트

### 성능 모니터링 시스템
- [ ] `interfaces/cli/performance_monitor.py` 확장 (AdvancedPerformanceMonitor)
- [ ] 종합 성능 메트릭 수집기 구현
- [ ] 백그라운드 시스템 리소스 모니터링 구현
- [ ] 상세 성능 측정 데코레이터 구현

### 벤치마크 테스트 스위트
- [ ] `PerformanceBenchmarkSuite` 클래스 구현
- [ ] 5가지 성능 테스트 시나리오 구현 (기본, 부하, 동시성, 메모리, 확장성)
- [ ] 자동화된 벤치마크 실행 스크립트 구현
- [ ] 성능 등급 및 권장사항 생성 시스템

### CLI 성능 통합
- [ ] `K8sOpsCLI`에 성능 모니터링 통합
- [ ] ChatSession에 성능 명령어 추가 (/perf-start, /perf-report, /benchmark)
- [ ] 실시간 성능 보고서 포맷팅 구현
- [ ] 성능 최적화 제안 시스템 구현

### 성능 목표 달성 검증
- [ ] 3가지 성능 테스트 시나리오 모두 통과
- [ ] 필수 성능 목표 4가지 모두 달성
- [ ] A등급 성능 등급 달성 (80점 이상)
- [ ] 메모리 누수 없음 확인 (장시간 테스트)

**완료 예상일**: 이 계획 기준 3-4시간 내 완료 가능