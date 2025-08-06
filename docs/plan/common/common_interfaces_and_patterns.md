# K8s Agents Series - 공통 인터페이스 및 패턴

## 🎯 목적
Phase 2, 3에서 공통으로 사용되는 인터페이스, 패턴, 구조를 정의하여 중복을 제거하고 일관성을 확보합니다.

---

## 🚨 1. 에러 처리 공통 패턴

### 1.1 에러 분류 체계
```python
class MCPErrorType(Enum):
    CONNECTION_FAILED = "connection_failed"
    TIMEOUT = "timeout"
    AUTHENTICATION_FAILED = "auth_failed"
    PERMISSION_DENIED = "permission_denied"
    RESOURCE_NOT_FOUND = "resource_not_found"
    INVALID_REQUEST = "invalid_request"
    SERVER_ERROR = "server_error"
    CLUSTER_UNAVAILABLE = "cluster_unavailable"
    NETWORK_ERROR = "network_error"
    UNKNOWN_ERROR = "unknown_error"
```

### 1.2 에러 정보 구조
```python
@dataclass
class ErrorInfo:
    error_type: MCPErrorType
    user_message: str
    solution_steps: List[str]
    is_recoverable: bool
    retry_recommended: bool
    estimated_fix_time: str
```

### 1.3 에러 처리 플로우
1. **에러 발생** → **분류** → **사용자 친화적 메시지** → **해결책 제시** → **복구 시도/대안 제공**

---

## 🎨 2. Rich 포맷팅 공통 패턴

### 2.1 색상 및 아이콘 표준
```python
# 성공: 녹색 + ✅
# 에러: 빨간색 + ❌  
# 경고: 노란색 + ⚠️
# 정보: 파란색 + 💡
# 진행: 청록색 + 🔄
# 시간: 보라색 + ⏱️
# 연결: 파란색 + 🔗
# 보안: 빨간색 + 🔒
```

### 2.2 패널 스타일 표준
```python
# 성공 패널: border_style="green"
# 에러 패널: border_style="red"  
# 경고 패널: border_style="yellow"
# 정보 패널: border_style="blue"
```

### 2.3 메시지 구조 템플릿
```
[상태_아이콘] [제목]

[설명]

[해결방법_섹션]
  1️⃣ 첫 번째 단계
  2️⃣ 두 번째 단계

[추가_정보_섹션]
```

---

## 🧪 3. 테스트 구조 공통 패턴

### 3.1 테스트 시나리오 구조
```python
@dataclass
class TestScenario:
    name: str
    description: str
    test_queries: List[str]
    expected_results: List[Dict[str, Any]]
    success_criteria: Dict[str, Any]
    execution_time_limit: float
```

### 3.2 성공 기준 표준
```python
# 응답 시간: < 5초 (일반), < 3초 (목표)
# 성공률: > 80% (최소), > 95% (목표)
# 메모리: < 500MB (제한)
# 에러 복구: < 60초 (평균)
```

### 3.3 테스트 결과 구조
```python
@dataclass
class TestResult:
    scenario_name: str
    status: str  # "passed" | "failed"
    execution_time: float
    metrics: Dict[str, Any]
    error_details: Optional[str] = None
```

---

## 📊 4. 성능 메트릭 공통 패턴

### 4.1 메트릭 수집 구조
```python
@dataclass
class PerformanceMetrics:
    response_times: List[float]
    memory_usage: List[float]  # MB
    cpu_usage: List[float]     # %
    timestamps: List[datetime]
    error_count: int
    success_count: int
```

### 4.2 성능 등급 기준
```python
# A+: 평균 < 1초, 성공률 > 95%, 메모리 < 500MB
# A:  평균 < 2초, 성공률 > 90%, 메모리 < 500MB  
# B:  평균 < 3초, 성공률 > 85%
# C:  평균 < 5초, 성공률 > 80%
# D:  그 외 (개선 필요)
```

### 4.3 모니터링 데코레이터 패턴
```python
def measure_performance(func):
    """성능 측정 데코레이터"""
    # 시간, 메모리, CPU 측정 로직
    pass
```

---

## 🎯 5. 사용성 분석 공통 패턴

### 5.1 사용성 메트릭 구조
```python
@dataclass
class UsabilityMetrics:
    session_duration: float
    queries_per_session: int
    help_requests: int
    error_recovery_time: List[float]
    query_complexity_scores: List[int]
    satisfaction_indicators: List[str]
```

### 5.2 복잡도 점수 기준
```
1-3점: 기본 쿼리 (노드 목록, Pod 상태)
4-6점: 중간 쿼리 (필터링, 특정 네임스페이스)  
7-10점: 복잡 쿼리 (분석, 최적화, 다중 리소스)
```

### 5.3 사용성 점수 가중치
```python
# 학습 곡선: 25%
# 에러 복구: 20%
# 자립성: 20%
# 만족도: 25%
# 효율성: 10%
```

---

## 💬 6. CLI 인터페이스 공통 패턴

### 6.1 특수 명령어 표준
```python
SPECIAL_COMMANDS = {
    "/help": "도움말 표시",
    "/stats": "세션 통계",
    "/test": "연결 테스트", 
    "/diagnose": "시스템 진단",
    "/health": "상태 확인",
    "/offline": "오프라인 모드 토글",
    "/perf": "성능 모니터링 활성화",
    "/benchmark": "벤치마크 실행",
    "/usability": "사용성 분석",
    "/exit": "종료"
}
```

### 6.2 세션 관리 패턴
```python
class SessionManager:
    def __init__(self):
        self.start_time = datetime.now()
        self.last_activity = datetime.now()
        self.timeout_minutes = 30
        self.context = {}
        self.history = []
    
    def is_expired(self) -> bool:
        return (datetime.now() - self.last_activity).total_seconds() > (self.timeout_minutes * 60)
```

### 6.3 컨텍스트 유지 패턴
```python
# 네임스페이스 추출 패턴
# 이전 결과 참조 패턴  
# 대화 연속성 유지 패턴
```

---

## 🔄 7. 비동기 처리 공통 패턴

### 7.1 타임아웃 처리
```python
async def execute_with_timeout(func, timeout_seconds=30):
    return await asyncio.wait_for(func(), timeout=timeout_seconds)
```

### 7.2 재시도 로직
```python
async def retry_on_failure(func, max_retries=3, delay=1.0):
    for attempt in range(max_retries):
        try:
            return await func()
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            await asyncio.sleep(delay)
```

### 7.3 동시 실행 패턴
```python
# asyncio.gather() 사용
# 결과 및 예외 처리 표준화
```

---

## 📋 8. 파일 구조 표준

### 8.1 계획서 파일 구조
```markdown
# 제목

## 🎯 목표 및 우선순위
## 📋 현재 상황 분석  
## 🛠️ 구체적 작업 내용
## 🧪 테스트 시나리오
## ✅ 성공 기준
## 🔧 기술적 요구사항
## 🚨 위험 요소 및 대응
## 📊 완료 후 다음 단계
## 📝 작업 완료 체크리스트
```

### 8.2 코드 예시 표준
- 핵심 인터페이스만 포함
- 주석으로 구현 의도 명시
- 타입 힌트 포함
- 예외 상황 고려

### 8.3 문서 길이 가이드라인
- 계획서: 400-500라인
- 구현 가이드: 300-400라인
- 공통 패턴: 200-300라인

---

## 💡 9. 네이밍 컨벤션

### 9.1 파일명
```
phase[숫자]_[단계]_[기능명].md
예: phase2_1_error_classification.md
```

### 9.2 클래스명
```python
# PascalCase
class MCPErrorHandler
class PerformanceMonitor  
class UsabilityAnalyzer
```

### 9.3 함수명
```python
# snake_case
def process_user_input()
def calculate_performance_score()
def generate_error_message()
```

---

## 📖 10. 참조 가이드라인

### 10.1 상호 참조 방식
```markdown
세부 구현은 `common_interfaces_and_patterns.md`의 "에러 처리 패턴" 섹션을 참조하세요.
```

### 10.2 의존성 표시
```markdown
**전제조건**: Phase 1.3 완료 (ChatSession 통합 테스트 통과)
**의존성**: common_interfaces_and_patterns.md > 에러 처리 패턴
```

### 10.3 버전 관리
```markdown
**버전**: v1.0
**최종 수정**: 2024-XX-XX
**다음 검토**: Phase 2 완료 후
```

---

이 공통 패턴 파일을 통해 각 Phase별 계획서는 중복을 제거하고 핵심 구현 로직에 집중할 수 있습니다.