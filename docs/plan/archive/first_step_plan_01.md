# CLI ↔ Agent ↔ MCP 연결 완성 - Phase 1.3 실행 계획서

## 🎯 Phase 1.3: ChatSession 통합 테스트

**목표**: CLI 대화형 모드에서 실제 MCP 명령어 실행 및 응답 시간 검증  
**우선순위**: 높음 (Critical Path)  
**예상 소요시간**: 4-6시간  
**담당 팀**: 개발팀 (TeamA 연계)

---

## 📋 현재 상황 분석

### ✅ 완료된 작업 (Phase 1.1, 1.2)
- `K8sOpsCLI._init_master()` 구현 완료
- `K8sMasterOrchestrator` 인스턴스 생성 및 `DummyOpsAgent` 등록
- `process_query()` 메서드에서 실제 `orchestrator.process()` 호출
- 사용자 친화적 응답 포맷팅 (`_format_agent_response()`)
- 타입 안전성 확보 (ruff 0에러/mypy 0에러)

### 🔄 현재 상태 및 문제점
1. **ChatSession 클래스 분석**
   - 위치: `interfaces/cli/main.py` (465-469번째 줄)
   - 현재: `handle_input()` → `process_user_input()` → `cli.process_query()` 플로우
   - 문제: 실제 MCP 호출 시 응답 시간 측정 없음, 에러 처리 부족

2. **MCP 연결 상태**
   - `DummyOpsAgent`는 `KubernetesMCPClient`를 통해 MCP 서버 호출
   - `mcp_client.list_nodes()` 등 기본 메서드 구현됨
   - 실제 K8s 클러스터와의 연동 검증 필요

3. **대화형 플로우**
   - 기본 명령어 처리는 구현됨 (help, history, clear)
   - 연속 대화에서 컨텍스트 유지 검증 필요

---

## 🛠️ 구체적 작업 내용

### 작업 1: 응답 시간 측정 시스템 구축

#### 파일 수정: `interfaces/cli/main.py`

```python
# ChatSession 클래스에 추가할 메서드들

from datetime import datetime
from typing import Dict, List, Tuple
import time

class ChatSession:
    def __init__(self, timeout_minutes: int = 30) -> None:
        # 기존 코드...
        self.response_times: List[float] = []
        self.query_statistics: Dict[str, Any] = {
            "total_queries": 0,
            "successful_queries": 0,
            "failed_queries": 0,
            "average_response_time": 0.0,
            "max_response_time": 0.0,
            "min_response_time": float('inf')
        }

    async def _measure_response_time(self, query: str) -> Tuple[str, float, str]:
        """쿼리 응답 시간 측정 및 통계 수집"""
        start_time = time.time()
        status = "success"
        
        try:
            response = await self.cli.process_query(query, context=self.context)
            self.query_statistics["successful_queries"] += 1
        except Exception as e:
            response = f"❌ 처리 중 오류: {str(e)}"
            status = "error"
            self.query_statistics["failed_queries"] += 1
        
        end_time = time.time()
        response_time = end_time - start_time
        
        # 통계 업데이트
        self.response_times.append(response_time)
        self.query_statistics["total_queries"] += 1
        self._update_statistics(response_time)
        
        return response, response_time, status

    def _update_statistics(self, response_time: float) -> None:
        """응답 시간 통계 업데이트"""
        self.query_statistics["average_response_time"] = sum(self.response_times) / len(self.response_times)
        self.query_statistics["max_response_time"] = max(self.response_times)
        self.query_statistics["min_response_time"] = min(self.response_times)

    def get_session_statistics(self) -> Dict[str, Any]:
        """세션 통계 정보 반환"""
        return {
            **self.query_statistics,
            "session_duration": (datetime.now() - self.last_activity).total_seconds(),
            "success_rate": (self.query_statistics["successful_queries"] / 
                           max(self.query_statistics["total_queries"], 1)) * 100
        }

    async def process_user_input(self, user_input: str) -> str:
        """사용자 입력을 비동기로 처리 - 응답 시간 측정 포함"""
        try:
            response, response_time, status = await self._measure_response_time(user_input)
            
            # 응답 시간이 5초 이상인 경우 경고 표시
            if response_time > 5.0:
                response += f"\n⏱️ 응답 시간: {response_time:.2f}초 (느림)"
            elif response_time > 3.0:
                response += f"\n⏱️ 응답 시간: {response_time:.2f}초"
            
            return response
        except Exception as e:
            return f"처리 중 오류가 발생했습니다: {str(e)}"
```

### 작업 2: 실제 MCP 명령어 테스트 강화

#### 파일 수정: `interfaces/cli/main.py` (_run_chat_loop 함수)

```python
def _run_chat_loop(session: ChatSession) -> None:
    """채팅 루프 실행 - MCP 테스트 명령어 추가"""
    # 시작 시 MCP 연결 상태 확인
    console.print("🔍 MCP 서버 연결 상태를 확인 중...")
    
    while session.is_active and not session.is_expired():
        try:
            user_input = Prompt.ask(CHAT_MESSAGES["input_prompt"])

            if session.is_exit_command(user_input):
                # 세션 종료 시 통계 표시
                stats = session.get_session_statistics()
                console.print(f"\n📊 세션 통계:")
                console.print(f"  - 총 쿼리: {stats['total_queries']}개")
                console.print(f"  - 성공률: {stats['success_rate']:.1f}%")
                console.print(f"  - 평균 응답 시간: {stats['average_response_time']:.2f}초")
                break

            # 특수 명령어 처리
            if user_input.strip().lower() == "/stats":
                stats = session.get_session_statistics()
                console.print(Panel.fit(
                    f"총 쿼리: {stats['total_queries']}\n"
                    f"성공률: {stats['success_rate']:.1f}%\n"
                    f"평균 응답시간: {stats['average_response_time']:.2f}초\n"
                    f"최대 응답시간: {stats['max_response_time']:.2f}초",
                    title="📊 세션 통계"
                ))
                continue

            if user_input.strip().lower() == "/test":
                console.print("🧪 기본 MCP 테스트를 실행합니다...")
                test_queries = [
                    "노드 목록을 보여주세요",
                    "default 네임스페이스의 Pod 상태는?",
                    "클러스터 리소스 사용량은?"
                ]
                for query in test_queries:
                    console.print(f"\n> {query}")
                    response = await session.process_user_input(query)
                    console.print(f"{response}")
                continue

            # 일반 입력 처리
            if session.is_exit_command(user_input):
                break

            # 실제 Agent 처리 (비동기)
            response = await session.process_user_input(user_input)
            console.print(response)

        except (EOFError, KeyboardInterrupt):
            break
        except Exception as e:
            console.print(f"❌ 예상치 못한 오류: {str(e)}")
```

### 작업 3: 대화형 플로우 검증 및 컨텍스트 유지

#### 파일 수정: `interfaces/cli/main.py` (ChatSession 클래스)

```python
class ChatSession:
    def __init__(self, timeout_minutes: int = 30) -> None:
        # 기존 코드...
        self.conversation_context: Dict[str, Any] = {}
        self.last_query_result: Dict[str, Any] = {}

    def _extract_context_from_query(self, query: str) -> Dict[str, Any]:
        """쿼리에서 컨텍스트 정보 추출"""
        context = {}
        
        # 네임스페이스 추출
        if "namespace" in query.lower() or "네임스페이스" in query:
            words = query.split()
            for i, word in enumerate(words):
                if word.lower() in ["namespace", "네임스페이스", "ns"] and i + 1 < len(words):
                    context["namespace"] = words[i + 1]
                    break
        
        # 이전 쿼리 결과 참조
        if any(word in query.lower() for word in ["그것", "그거", "저것", "위의", "앞의"]):
            context.update(self.last_query_result.get("context", {}))
        
        return context

    def _update_conversation_context(self, query: str, response: str) -> None:
        """대화 컨텍스트 업데이트"""
        extracted_context = self._extract_context_from_query(query)
        self.conversation_context.update(extracted_context)
        
        # 마지막 쿼리 결과 저장
        self.last_query_result = {
            "query": query,
            "response": response,
            "context": extracted_context,
            "timestamp": datetime.now().isoformat()
        }

    async def process_user_input(self, user_input: str) -> str:
        """사용자 입력을 비동기로 처리 - 컨텍스트 유지 포함"""
        try:
            # 컨텍스트 추출 및 기존 컨텍스트와 병합
            query_context = self._extract_context_from_query(user_input)
            merged_context = {**self.context, **self.conversation_context, **query_context}
            
            response, response_time, status = await self._measure_response_time_with_context(
                user_input, merged_context
            )
            
            # 컨텍스트 업데이트
            self._update_conversation_context(user_input, response)
            
            # 응답 시간 표시
            if response_time > 5.0:
                response += f"\n⏱️ 응답 시간: {response_time:.2f}초 (느림)"
            elif response_time > 3.0:
                response += f"\n⏱️ 응답 시간: {response_time:.2f}초"
            
            return response
        except Exception as e:
            return f"처리 중 오류가 발생했습니다: {str(e)}"

    async def _measure_response_time_with_context(self, query: str, context: Dict[str, Any]) -> Tuple[str, float, str]:
        """컨텍스트를 포함한 응답 시간 측정"""
        start_time = time.time()
        status = "success"
        
        try:
            response = await self.cli.process_query(query, context=context)
            self.query_statistics["successful_queries"] += 1
        except Exception as e:
            response = f"❌ 처리 중 오류: {str(e)}"
            status = "error"
            self.query_statistics["failed_queries"] += 1
        
        end_time = time.time()
        response_time = end_time - start_time
        
        # 통계 업데이트
        self.response_times.append(response_time)
        self.query_statistics["total_queries"] += 1
        self._update_statistics(response_time)
        
        return response, response_time, status
```

---

## 🧪 테스트 시나리오

### 시나리오 1: 기본 MCP 연결 테스트

```bash
# CLI 실행
uv run k8s-ops chat

# 테스트 쿼리들
사용자 입력: "노드 목록을 보여주세요"
예상 응답: ✅ [성공] dummy-ops-agent + 실제 노드 목록 + MCP 연결 상태

사용자 입력: "default 네임스페이스의 Pod 상태는?"
예상 응답: ✅ [성공] + Pod 목록 + 응답 시간 표시

사용자 입력: "클러스터 리소스 사용량은?"
예상 응답: ✅ [성공] + 리소스 사용률 정보
```

### 시나리오 2: 응답 시간 측정 검증

```bash
# 통계 확인
사용자 입력: "/stats"
예상 응답: 총 쿼리, 성공률, 평균 응답시간 표시

# 자동 테스트 실행
사용자 입력: "/test"
예상 응답: 3개 기본 쿼리 자동 실행 + 각각의 응답 시간 측정
```

### 시나리오 3: 컨텍스트 유지 테스트

```bash
사용자 입력: "kube-system 네임스페이스의 Pod를 보여주세요"
예상 응답: kube-system Pod 목록

사용자 입력: "그 네임스페이스의 서비스는?"
예상 응답: kube-system의 서비스 목록 (컨텍스트 유지 확인)
```

---

## ✅ 성공 기준

### 필수 성공 기준
- [ ] **실제 MCP 호출 성공**: DummyOpsAgent → KubernetesMCPClient → MCP 서버 → K8s 클러스터 전체 플로우 동작
- [ ] **응답 시간 측정**: 모든 쿼리의 응답 시간이 정확히 측정되고 표시됨
- [ ] **기본 성능 달성**: 평균 응답 시간 < 5초 (목표: 3초)
- [ ] **통계 수집**: 쿼리 성공률, 응답 시간 통계가 정확히 수집됨

### 추가 성공 기준
- [ ] **컨텍스트 유지**: 연속된 대화에서 네임스페이스 등 컨텍스트 정보 유지
- [ ] **에러 없는 실행**: 10회 연속 쿼리 처리 시 크래시 없음
- [ ] **세션 관리**: 타임아웃, 정상 종료 시 통계 표시
- [ ] **사용자 편의성**: /stats, /test 등 유용한 명령어 제공

---

## 🔧 기술적 요구사항

### 환경 설정
```bash
# 필수 환경 확인
docker ps | grep kubernetes-mcp-server  # MCP 서버 실행 확인
kubectl get nodes                       # K8s 클러스터 연결 확인
uv --version                           # uv 패키지 매니저 확인
```

### 코드 품질 검증
```bash
# 코드 품질 필수 체크
uv run ruff check interfaces/cli/main.py
uv run mypy interfaces/cli/main.py

# 실행 전 의존성 확인
uv sync
source .venv/bin/activate
```

### 실시간 디버깅
```python
# 로깅 설정 추가 (개발 중)
import logging
logging.basicConfig(level=logging.DEBUG)

# MCP 연결 상태 실시간 확인
async def check_mcp_health():
    from agents.shared.mcp_client import KubernetesMCPClient
    client = KubernetesMCPClient()
    try:
        result = await client.list_nodes()
        print(f"MCP Health: OK - {len(result)} nodes")
    except Exception as e:
        print(f"MCP Health: ERROR - {e}")
```

---

## 🚨 위험 요소 및 대응

### 주요 위험 요소
1. **MCP 서버 연결 실패**
   - 대응: 연결 상태 사전 확인 + Fallback 메시지
2. **응답 시간 초과 (>10초)**
   - 대응: 타임아웃 설정 + 사용자 알림
3. **메모리 누수 (장시간 실행 시)**
   - 대응: 통계 데이터 크기 제한 + 주기적 정리

### 롤백 계획
- 문제 발생 시 이전 버전 (`process_user_input` 원본) 으로 즉시 복원
- 각 기능별 독립적 구현으로 부분 롤백 가능

---

## 📊 완료 후 다음 단계

Phase 1.3 완료 후 자동으로 진행될 작업:
- **Phase 2.1**: MCP 에러 시나리오별 처리 구현
- **Phase 2.2**: 사용자 친화적 에러 메시지 구현
- **Phase 2.3**: Graceful Degradation 구현

**예상 총 소요시간**: Phase 1.3 (4-6시간) + Phase 2.x (8-12시간) + Phase 3.x (6-10시간) = 총 18-28시간

---

## 📝 작업 완료 체크리스트

- [ ] ChatSession 클래스에 응답 시간 측정 기능 추가
- [ ] 통계 수집 및 표시 기능 구현
- [ ] 컨텍스트 유지 메커니즘 구현
- [ ] /stats, /test 특수 명령어 추가
- [ ] MCP 연결 상태 확인 기능 추가
- [ ] 3가지 테스트 시나리오 모두 통과
- [ ] ruff 0에러/mypy 0에러 달성
- [ ] 성능 요구사항 달성 (평균 응답시간 < 5초)
- [ ] 10회 연속 실행 안정성 확인
- [ ] 다음 단계 (Phase 2.1) 준비 완료

**완료 예상일**: 이 계획서 기준 1일 내 완료 가능