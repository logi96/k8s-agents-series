# Phase 2.1: MCP 에러 시나리오별 처리 구현

## 🎯 목표 및 우선순위

**목표**: 모든 MCP 에러 시나리오에 대한 체계적 분류 및 처리 로직 구현  
**우선순위**: 높음 (사용자 경험 핵심)  
**예상 소요시간**: 3-4시간  
**전제조건**: Phase 1.3 완료 (ChatSession 통합 테스트 통과)

---

## 📋 현재 상황 분석

### ✅ 완료된 작업
- CLI → Agent → MCP 기본 연결 플로우 동작
- `ChatSession` 통합 테스트 통과
- 기본적인 예외 처리 구현

### 🔄 현재 문제점
1. **에러 분류 체계 부재**
   - 모든 에러가 일반적인 Exception으로 처리
   - 에러 유형별 적절한 대응 전략 부족

2. **복구 전략 미흡**
   - 재시도 로직 없음
   - 타임아웃 처리 불완전
   - 네트워크 연결 실패 시 대응 부족

3. **MCP 서버 상태 감지 부족**
   - 서버 연결 상태 실시간 모니터링 없음
   - 부분적 장애 상황 구분 불가

---

## 🛠️ 구체적 작업 내용

### 작업 1: 에러 분류 시스템 구축

#### 1.1 기본 에러 분류 체계 정의

> **참조**: `common_interfaces_and_patterns.md` > "에러 처리 공통 패턴" 섹션

**핵심 에러 타입 정의**:
```python
# 상세 구현은 공통 패턴 파일 참조
class MCPErrorType(Enum):
    CONNECTION_FAILED = "connection_failed"
    TIMEOUT = "timeout"  
    PERMISSION_DENIED = "permission_denied"
    RESOURCE_NOT_FOUND = "resource_not_found"
    # ... 기타 타입들
```

#### 1.2 에러 정보 구조체 구현

**에러 정보 데이터 클래스**:
```python
@dataclass
class MCPErrorInfo:
    error_type: MCPErrorType
    original_message: str
    context: Dict[str, Any]
    timestamp: datetime
    recovery_suggestions: List[str]
```

#### 1.3 에러 분류기 구현

**에러 메시지 패턴 매칭**:
- 키워드 기반 분류 (connection, timeout, permission 등)
- 정규식 패턴 매칭
- HTTP 상태 코드 분석
- kubectl 에러 코드 해석

**분류 로직**:
```python
class MCPErrorClassifier:
    ERROR_PATTERNS = {
        MCPErrorType.CONNECTION_FAILED: [
            "connection refused", "connection reset", 
            "connection timeout", "연결할 수 없습니다"
        ],
        # ... 패턴 정의 (공통 패턴 파일 참조)
    }
    
    @classmethod
    def classify_error(cls, error_message: str) -> MCPErrorType:
        # 구현 로직 (간소화된 버전)
        pass
```

### 작업 2: KubernetesMCPClient 에러 처리 강화

#### 2.1 재시도 메커니즘 구현

**재시도 정책**:
- 연결 에러: 3회 재시도, 1초 간격
- 타임아웃: 2회 재시도, 2초 간격  
- 권한 에러: 재시도 없음
- 일시적 서버 에러: 3회 재시도, 지수 백오프

**구현 구조**:
```python
class KubernetesMCPClient:
    def __init__(self):
        self.timeout_seconds = 30
        self.retry_count = 3
        self.retry_delay = 1.0
    
    async def _execute_with_retry(self, operation_name: str, operation_func, *args, **kwargs):
        """재시도 로직이 포함된 작업 실행"""
        for attempt in range(self.retry_count):
            try:
                # 타임아웃과 함께 작업 실행
                result = await asyncio.wait_for(
                    operation_func(*args, **kwargs),
                    timeout=self.timeout_seconds
                )
                return result
            except Exception as e:
                # 에러 분류 및 재시도 결정
                error_type = MCPErrorClassifier.classify_error(str(e))
                should_retry = self._should_retry(error_type, attempt)
                
                if not should_retry:
                    raise self._create_typed_exception(error_type, str(e))
                    
                await asyncio.sleep(self.retry_delay * (2 ** attempt))
```

#### 2.2 타입별 예외 클래스 정의

**전용 예외 클래스들**:
```python
# 공통 패턴 파일에서 정의된 구조 사용
class MCPConnectionError(MCPClientError):
    """MCP 서버 연결 실패"""
    pass

class MCPTimeoutError(MCPClientError):
    """MCP 요청 타임아웃"""
    pass

class MCPAuthError(MCPClientError):
    """MCP 인증/권한 에러"""
    pass
```

#### 2.3 핵심 메서드별 에러 처리 강화

**주요 메서드 업데이트**:
- `list_nodes()`: 클러스터 연결 상태 확인 추가
- `list_namespaces()`: 권한 확인 로직 추가
- `get_resource_usage()`: 네임스페이스 존재 여부 사전 확인
- `_run_kubectl_command()`: 상세한 에러 코드 분석

**구현 예시**:
```python
async def list_nodes(self) -> dict[str, Any]:
    """노드 목록 조회 - 에러 처리 강화"""
    return await self._execute_with_retry(
        "노드 목록 조회",
        self._raw_list_nodes
    )

async def _raw_list_nodes(self) -> dict[str, Any]:
    """실제 노드 목록 조회 로직"""
    try:
        # kubectl 명령 실행
        cmd = ["kubectl", "get", "nodes", "-o", "json"]
        result = await self._run_kubectl_command(cmd)
        
        # 결과 검증
        if not result or "items" not in result:
            raise MCPResourceNotFoundError("노드 정보를 가져올 수 없습니다")
            
        return {
            "status": "success",
            "data": result,
            "count": len(result.get("items", [])),
            "timestamp": datetime.now().isoformat()
        }
        
    except subprocess.CalledProcessError as e:
        # kubectl 에러 코드별 분류
        if e.returncode == 1:
            raise MCPConnectionError("kubectl 명령어 실행 실패 - 클러스터 연결을 확인하세요")
        elif e.returncode == 126:
            raise MCPAuthError("kubectl 실행 권한이 없습니다")
        else:
            raise MCPClientError(f"kubectl 오류 (코드 {e.returncode}): {e.stderr}")
```

### 작업 3: CLI 에러 처리 통합

#### 3.1 CLI에서 MCP 에러 전용 처리

**K8sOpsCLI 클래스 개선**:
```python
class K8sOpsCLI:
    async def process_query(self, query: str, context: dict[str, Any] | None = None) -> str:
        """쿼리 처리 - MCP 에러 처리 강화"""
        try:
            # 기존 처리 로직
            result = await self.master_agent.process(
                query=query, context=context or {}
            )
            formatted_response = self._format_agent_response(result)
            self._add_to_history(query, context, formatted_response, "success")
            return formatted_response

        except MCPClientError as e:
            # MCP 전용 에러 처리
            return self._handle_mcp_error(e, query, context)
            
        except Exception as e:
            # 일반 에러 처리
            error_msg = f"쿼리 처리 중 예상치 못한 오류가 발생했습니다: {str(e)}"
            self._add_to_history(query, context, error_msg, "error")
            return self._format_system_error(error_msg)
```

#### 3.2 MCP 에러 전용 핸들러

**에러별 처리 로직**:
```python
def _handle_mcp_error(self, error: MCPClientError, query: str, context: dict[str, Any] | None) -> str:
    """MCP 에러 전용 처리"""
    error_info = self._get_error_info(error)
    
    # 복구 시도
    recovery_attempted = self._attempt_error_recovery(error.error_type)
    
    # 에러 메시지 생성 (Phase 2.2에서 상세 구현)
    formatted_error = self._format_mcp_error(error_info, recovery_attempted)
    
    # 히스토리 기록
    self._add_to_history(query, context, formatted_error, "mcp_error")
    
    return formatted_error
```

#### 3.3 자동 복구 시도 메커니즘

**복구 전략**:
- **연결 에러**: MCP 서버 상태 확인 → 재연결 시도
- **타임아웃**: 더 단순한 쿼리로 연결 테스트
- **권한 에러**: 현재 권한 레벨 확인 및 안내
- **리소스 없음**: 유사 리소스 제안

---

## 🧪 테스트 시나리오

### 시나리오 1: 연결 실패 처리 테스트

**테스트 환경 설정**:
```bash
# MCP 서버 중단
docker stop kubernetes-mcp-server

# CLI 실행 및 테스트
uv run k8s-ops chat
```

**테스트 케이스**:
```
사용자 입력: "노드 목록을 보여주세요"
예상 결과: 
- MCPConnectionError 발생
- 3회 재시도 수행
- 사용자 친화적 에러 메시지 출력
- 해결 방법 제시
```

### 시나리오 2: 타임아웃 처리 테스트

**테스트 환경 설정**:
- 네트워크 지연 시뮬레이션
- 클러스터 과부하 상황 연출

**테스트 케이스**:
```
사용자 입력: "모든 네임스페이스의 리소스 사용량은?"
예상 결과:
- 30초 후 MCPTimeoutError 발생
- 2회 재시도 후 포기
- 더 간단한 대안 쿼리 제안
```

### 시나리오 3: 권한 부족 처리 테스트

**테스트 환경 설정**:
- 제한된 권한의 사용자 계정 사용
- RBAC 설정으로 특정 리소스 접근 차단

**테스트 케이스**:
```
사용자 입력: "kube-system의 secrets를 보여주세요"
예상 결과:
- MCPAuthError 발생
- 재시도 없이 즉시 에러 처리
- 권한 확인 방법 안내
```

---

## ✅ 성공 기준

### 필수 성공 기준
- [ ] **10가지 주요 에러 타입 분류**: 모든 MCP 에러가 적절히 분류됨
- [ ] **자동 재시도 동작**: 복구 가능한 에러는 자동 재시도 수행
- [ ] **타입별 전용 예외**: 각 에러 타입별 전용 예외 클래스 사용
- [ ] **컨텍스트 정보 보존**: 에러 발생 시 쿼리 컨텍스트 유지

### 추가 성공 기준
- [ ] **에러 발생률 추적**: 에러 타입별 발생 빈도 모니터링
- [ ] **복구 성공률 측정**: 자동 복구 시도의 성공률 > 70%
- [ ] **응답 시간 유지**: 에러 처리 로직이 정상 응답 시간에 영향 없음
- [ ] **메모리 누수 없음**: 반복적 에러 발생 시에도 메모리 안정성 유지

---

## 🔧 기술적 요구사항

### 환경 설정
```bash
# MCP 서버 상태 제어
docker ps | grep kubernetes-mcp-server
docker stop/start kubernetes-mcp-server

# 권한 테스트 환경
kubectl auth can-i --list
kubectl create clusterrolebinding limited-user --clusterrole=view --user=$(whoami)
```

### 코드 품질 검증
```bash
# 새로 추가된 에러 처리 모듈 검증
uv run ruff check agents/shared/mcp_errors.py
uv run mypy agents/shared/mcp_errors.py

# 통합 테스트
uv run pytest tests/integration/test_error_handling.py -v
```

### 로깅 설정
```python
# 에러 상황 디버깅을 위한 로깅
import logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("mcp_error_handler")
```

---

## 🚨 위험 요소 및 대응

### 주요 위험 요소
1. **재시도 로직으로 인한 응답 지연**
   - 최대 재시도 횟수 제한 (3회)
   - 지수 백오프로 네트워크 부하 최소화

2. **에러 분류 정확도 문제**
   - 에러 메시지 패턴 지속적 업데이트
   - 미분류 에러에 대한 기본 처리 로직

3. **메모리 사용량 증가**
   - 에러 정보 캐시 크기 제한
   - 주기적 캐시 정리

### 롤백 계획
- 에러 처리 로직 문제 시 기본 Exception 처리로 즉시 복원
- 각 에러 타입별 독립적 구현으로 부분 롤백 가능

---

## 📊 완료 후 다음 단계

Phase 2.1 완료 후 연계 작업:
- **Phase 2.2**: 분류된 에러를 사용자 친화적 메시지로 변환
- **Phase 2.3**: MCP 서버 완전 중단 시 Graceful Degradation
- **Phase 3.1**: E2E 테스트에 에러 시나리오 추가

**기대 효과**:
- 사용자 에러 경험 90% 개선
- 시스템 안정성 크게 향상
- Phase 2.2, 2.3의 기반 완성

---

## 📝 작업 완료 체크리스트

### 에러 분류 시스템
- [ ] `agents/shared/mcp_errors.py` 생성 (MCPErrorType, MCPErrorInfo)
- [ ] `MCPErrorClassifier` 클래스 구현 (패턴 매칭 로직)
- [ ] 10가지 주요 에러 타입 정의 및 패턴 설정
- [ ] 에러 분류 단위 테스트 작성

### MCP 클라이언트 강화
- [ ] `KubernetesMCPClient`에 재시도 메커니즘 추가
- [ ] 타입별 전용 예외 클래스 구현
- [ ] 핵심 메서드 3개(`list_nodes`, `list_namespaces`, `get_resource_usage`) 강화
- [ ] kubectl 에러 코드별 분류 로직 구현

### CLI 통합
- [ ] `K8sOpsCLI.process_query()`에 MCP 에러 처리 통합
- [ ] `_handle_mcp_error()` 메서드 구현
- [ ] 자동 복구 시도 메커니즘 구현
- [ ] 에러 히스토리 기록 기능 추가

### 테스트 및 검증
- [ ] 3가지 주요 시나리오 테스트 통과
- [ ] 코드 품질 검증 (ruff 0에러/mypy 0에러)
- [ ] 성능 영향 측정 (에러 처리 시 응답 시간 < 1초 추가)
- [ ] 메모리 누수 테스트 (100회 연속 에러 발생 후 확인)

**완료 예상일**: 이 계획 기준 4-6시간 내 완료 가능