# Phase 2.3: Graceful Degradation 구현

## 🎯 목표 및 우선순위

**목표**: MCP 서버 비활성화 시에도 기본 기능 제공 및 오프라인 모드 도움말 시스템 구현  
**우선순위**: 높음 (시스템 가용성 확보)  
**예상 소요시간**: 2-3시간  
**전제조건**: Phase 2.1, 2.2 완료 (에러 분류 + 사용자 친화적 메시지)

---

## 📋 현재 상황 분석

### ✅ 완료된 작업 (Phase 2.1, 2.2)
- MCP 에러 분류 및 재시도 메커니즘
- 사용자 친화적 에러 메시지 시스템
- Rich 포맷팅 적용된 시각적 피드백

### 🔄 현재 문제점
1. **완전 서비스 중단**
   - MCP 서버 중단 시 CLI 전체 기능 사용 불가
   - 사용자가 할 수 있는 대안 없음

2. **복구 가이드 부족**
   - 문제 해결을 위한 단계별 진단 도구 없음
   - 시스템 상태 확인 방법 모름

3. **학습 기회 상실**
   - 오프라인 상태에서도 kubectl 명령어 학습 불가
   - 기본적인 K8s 지식 습득 기회 제공 안함

---

## 🛠️ 구체적 작업 내용

### 작업 1: 오프라인 모드 응답 시스템 구축

#### 1.1 Fallback 응답 시스템 구조

**기본 아키텍처**:
```
MCP 연결 실패 감지 → 오프라인 모드 자동 전환 → Fallback 응답 제공
                                ↓
                    kubectl 명령어 가이드 + 시스템 진단 도구
```

**Fallback 응답 분류**:
```python
FALLBACK_CATEGORIES = {
    "k8s_resources": {
        "nodes": "노드 정보 확인 가이드",
        "pods": "Pod 상태 확인 가이드", 
        "namespaces": "네임스페이스 관리 가이드",
        "services": "서비스 확인 가이드",
        "deployments": "배포 관리 가이드"
    },
    "troubleshooting": {
        "connection": "연결 문제 해결",
        "performance": "성능 분석 방법",
        "logs": "로그 확인 절차"
    },
    "learning": {
        "kubectl_basics": "kubectl 기본 명령어",
        "k8s_concepts": "쿠버네티스 기본 개념",
        "best_practices": "모범 사례"
    }
}
```

#### 1.2 스마트 쿼리 매칭 시스템

**키워드 기반 매칭**:
```python
class FallbackResponseSystem:
    """오프라인 모드 응답 시스템"""
    
    # 키워드 매핑: 리소스(노드/Pod/네임스페이스/서비스/배포) + 작업(조회/상태/사용량/로그) + 문제해결
    KEYWORD_MAPPINGS = {
        "node": ["nodes", "노드", "워커"], "pod": ["pods", "파드", "컨테이너"],
        "namespace": ["namespaces", "네임스페이스"], "service": ["services", "서비스"],
        "deployment": ["deployments", "배포"], "list": ["목록", "조회", "보여"],
        "status": ["상태", "현황"], "usage": ["사용량", "리소스"], "logs": ["로그", "기록"]
    }
    
    @classmethod
    def match_query_intent(cls, query: str) -> Dict[str, Any]:
        """쿼리 의도 분석 및 매칭"""
        # 리소스 타입 + 작업 타입 감지하여 적절한 kubectl 가이드 매칭
        return cls._analyze_query_patterns(query)
```

#### 1.3 리소스별 kubectl 가이드 생성

**리소스별 kubectl 가이드 템플릿**:
```python
# 노드 가이드: get nodes, describe nodes, top nodes
NODE_GUIDE_TEMPLATE = {
    "title": "🖥️ 노드 정보 확인 가이드",
    "commands": ["kubectl get nodes", "kubectl describe nodes", "kubectl top nodes"],
    "troubleshooting": ["NotReady 상태 → describe로 원인 확인", "리소스 부족 → 노드별 Pod 확인"],
    "next_steps": ["연결 복구 후 상세 분석 가능"]
}

# Pod 가이드: get pods, describe pod, logs
POD_GUIDE_TEMPLATE = {
    "title": "🚀 Pod 상태 확인 가이드", 
    "commands": ["kubectl get pods -A", "kubectl describe pod [Pod명]", "kubectl logs [Pod명]"],
    "common_issues": ["ImagePullBackOff", "CrashLoopBackOff", "Pending", "Evicted"],
    "troubleshooting": ["describe로 Events 확인", "logs로 애플리케이션 오류 확인"]
}
```

### 작업 2: 시스템 진단 도구 구현

#### 2.1 자동 시스템 상태 체크

> **참조**: `common_interfaces_and_patterns.md` > "성능 메트릭 공통 패턴" 섹션

**진단 체크리스트**:
```python
class SystemDiagnostic:
    """시스템 자동 진단 도구"""
    
    # 5가지 핵심 체크: Docker 설치/실행, kubectl 설치, K8s 클러스터 연결, MCP 서버 상태
    DIAGNOSTIC_CHECKS = [
        {"name": "Docker 상태", "command": ["docker", "--version"], "solution": "Docker Desktop 설치/실행"},
        {"name": "kubectl 설치", "command": ["kubectl", "version", "--client"], "solution": "kubectl 설치"},
        {"name": "K8s 클러스터", "command": ["kubectl", "cluster-info"], "solution": "Kubernetes 활성화"},
        {"name": "MCP 서버", "command": ["docker", "ps", "--filter", "name=mcp-server"], "solution": "MCP 서버 시작"}
    ]
    
    async def run_full_diagnostic(self) -> Dict[str, Any]:
        """전체 시스템 진단 실행"""
        # 각 체크 항목 병렬 실행 → 결과 수집 → 종합 상태 판정
        results = await self._execute_diagnostic_checks()
        overall_health = all(result["passed"] for result in results)
        
        return {
            "overall_health": overall_health,
            "checks": results,
            "timestamp": datetime.now().isoformat(),
            "recommendations": self._generate_recommendations(results)
        }
    
    async def _run_single_check(self, check: Dict[str, Any]) -> Dict[str, Any]:
        """개별 체크 실행 - subprocess 실행 + 결과 판정"""
        # 명령 실행 → 성공 기준 확인 → 결과 반환
        return await self._execute_and_evaluate_check(check)
```

#### 2.2 대화형 문제 해결 가이드

**단계별 문제 해결 플로우**:
```python
class InteractiveTroubleshooter:
    """대화형 문제 해결 도구"""
    
    def generate_step_by_step_guide(self, diagnostic_results: Dict[str, Any]) -> str:
        """진단 결과 기반 단계별 해결 가이드"""
        from rich.panel import Panel
        from rich.table import Table
        
        failed_checks = [check for check in diagnostic_results["checks"] if not check["passed"]]
        
        if not failed_checks:
            return self._generate_healthy_system_message()
        
        # 우선순위별 문제 정렬
        prioritized_issues = self._prioritize_issues(failed_checks)
        
        guide_content = "[green]🔧 단계별 문제 해결 가이드[/green]\n\n"
        
        for i, issue in enumerate(prioritized_issues, 1):
            guide_content += f"[yellow]단계 {i}: {issue['name']} 해결[/yellow]\n"
            guide_content += f"문제: {issue.get('error', '상태 확인 실패')}\n"
            guide_content += f"해결: {issue['solution']}\n"
            guide_content += f"확인: [code]{issue['command']}[/code]\n\n"
        
        guide_content += "[blue]💡 모든 단계 완료 후 다시 연결을 시도해보세요[/blue]"
        
        panel = Panel.fit(
            guide_content,
            title="🚨 시스템 복구 가이드",
            border_style="yellow"
        )
        
        return str(panel)
    
    def _prioritize_issues(self, failed_checks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """문제의 우선순위 정렬 - Docker → kubectl → K8s → MCP 순서"""
        # 의존성 순서대로 정렬: Docker 상태 → kubectl 설치 → K8s 클러스터 → MCP 서버
        return self._sort_by_dependency_order(failed_checks)
```

### 작업 3: ChatSession에 Graceful Degradation 통합

#### 3.1 자동 오프라인 모드 전환

**세션 레벨 오프라인 모드 관리**:
```python
class ChatSession:
    def __init__(self, timeout_minutes: int = 30) -> None:
        # 기존 코드...
        self.offline_mode = False
        self.offline_reason = None
        self.fallback_system = FallbackResponseSystem()
        self.diagnostic_tool = SystemDiagnostic()
        self.last_mcp_check = None
        
    async def process_user_input(self, user_input: str) -> str:
        """사용자 입력 처리 - Graceful Degradation 포함"""
        
        # 특수 명령어 처리
        special_response = await self._handle_special_commands(user_input)
        if special_response:
            return special_response
        
        # 오프라인 모드 상태 확인
        if self.offline_mode:
            return self._handle_offline_query(user_input)
        
        # 정상 처리 시도
        try:
            response, response_time, status = await self._measure_response_time_with_context(
                user_input, {**self.context, **self.conversation_context}
            )
            
            # 성공 시 오프라인 모드 해제 (자동 복구)
            if self.offline_mode and status == "success":
                self.offline_mode = False
                self.offline_reason = None
                response = "🟢 연결이 복구되었습니다!\n\n" + response
            
            self._update_conversation_context(user_input, response)
            return response
            
        except Exception as e:
            # MCP 관련 에러 시 자동 오프라인 모드 전환
            return await self._handle_connection_failure(user_input, e)
    
    async def _handle_connection_failure(self, user_input: str, error: Exception) -> str:
        """연결 실패 시 자동 오프라인 모드 전환"""
        error_msg = str(error).lower()
        mcp_keywords = ["connection", "timeout", "server", "mcp", "refused"]
        
        if any(keyword in error_msg for keyword in mcp_keywords):
            # 오프라인 모드로 전환
            self.offline_mode = True
            self.offline_reason = str(error)
            
            # 진단 실행
            diagnostic_results = await self.diagnostic_tool.run_full_diagnostic()
            
            # Fallback 응답 생성
            fallback_response = self.fallback_system.get_fallback_response(user_input)
            
            # 자동 전환 안내 메시지
            transition_message = (
                "[yellow]🔄 연결 문제로 인해 오프라인 모드로 전환되었습니다[/yellow]\n\n"
                f"{fallback_response}\n\n"
                "[cyan]💡 연결 복구를 위해 /diagnose 명령어를 사용해보세요[/cyan]"
            )
            
            return transition_message
        else:
            # 일반 에러 처리
            return f"처리 중 오류가 발생했습니다: {str(error)}"
```

#### 3.2 특수 명령어 확장

**새로운 오프라인 모드 명령어들**:
```python
async def _handle_special_commands(self, user_input: str) -> Optional[str]:
    """특수 명령어 처리"""
    command = user_input.strip().lower()
    
    # 진단 명령어
    if command == "/diagnose":
        diagnostic_results = await self.diagnostic_tool.run_full_diagnostic()
        troubleshooter = InteractiveTroubleshooter()
        return troubleshooter.generate_step_by_step_guide(diagnostic_results)
    
    # 시스템 상태 확인
    if command == "/health":
        diagnostic_results = await self.diagnostic_tool.run_full_diagnostic()
        return self._format_health_status(diagnostic_results)
    
    # 수동 오프라인 모드 토글
    if command == "/offline":
        self.offline_mode = not self.offline_mode
        mode = "활성화" if self.offline_mode else "비활성화"
        status_icon = "🔴" if self.offline_mode else "🟢"
        return f"{status_icon} 오프라인 모드가 {mode}되었습니다"
    
    # kubectl 학습 모드
    if command == "/learn":
        return self._generate_learning_content()
    
    # 연결 복구 시도
    if command == "/reconnect":
        return await self._attempt_reconnection()
    
    return None

def _handle_offline_query(self, user_input: str) -> str:
    """오프라인 모드에서 쿼리 처리"""
    # 쿼리 의도 분석
    intent = self.fallback_system.match_query_intent(user_input)
    
    # 적절한 kubectl 가이드 제공
    if intent["resource_type"]:
        guide = self.fallback_system.get_resource_guide(
            intent["resource_type"], 
            intent["action_type"]
        )
        
        offline_header = (
            "[red]🔴 오프라인 모드[/red] - MCP 서버에 연결할 수 없습니다\n\n"
        )
        
        return offline_header + guide
    else:
        # 일반적인 오프라인 도움말
        return self.fallback_system.get_general_help()

async def _attempt_reconnection(self) -> str:
    """연결 복구 시도"""
    try:
        # 간단한 연결 테스트
        test_response = await self.cli.process_query("노드 상태 확인", test_mode=True)
        
        if "✅" in test_response:
            self.offline_mode = False
            self.offline_reason = None
            return "🟢 연결이 성공적으로 복구되었습니다! 정상 모드로 전환합니다."
        else:
            return "🔴 아직 연결할 수 없습니다. /diagnose로 문제를 확인해보세요."
            
    except Exception as e:
        return f"🔴 연결 테스트 실패: {str(e)}\n/diagnose 명령어로 자세한 진단을 받아보세요."
```

---

## 🧪 테스트 시나리오

### 시나리오 1: 자동 오프라인 모드 전환 테스트

**환경 설정**:
```bash
# 정상 상태에서 시작
uv run k8s-ops chat

# 중간에 MCP 서버 중단
docker stop kubernetes-mcp-server
```

**테스트 진행**:
```
1. 정상 쿼리: "노드 목록을 보여주세요" → 정상 응답
2. 서버 중단 후: "Pod 상태는?" → 자동 오프라인 모드 전환 메시지
3. 오프라인 쿼리: "default 네임스페이스 Pod는?" → kubectl 가이드 제공
4. 서버 재시작: docker start kubernetes-mcp-server
5. 복구 테스트: "/reconnect" → 자동 정상 모드 복귀
```

**예상 결과**:
- 연결 실패 시 즉시 오프라인 모드 전환
- 적절한 kubectl 명령어 가이드 제공
- 서버 복구 후 자동 정상 모드 복귀

### 시나리오 2: 시스템 진단 및 복구 테스트

**테스트 진행**:
```
1. "/diagnose" → 전체 시스템 진단 실행
2. 진단 결과 기반 단계별 해결 가이드 확인
3. 각 단계별 해결 후 "/health"로 상태 재확인
4. 모든 문제 해결 후 "/reconnect"로 복구 시도
```

**예상 결과**:
- 5가지 주요 시스템 구성요소 자동 진단
- 실패한 항목별 우선순위 기반 해결 가이드
- 단계별 해결 후 상태 개선 확인

### 시나리오 3: 학습 모드 테스트

**테스트 진행**:
```
1. 오프라인 상태에서 "/learn" → kubectl 학습 컨텐츠
2. "Pod 관련 명령어 알려줘" → Pod 관리 가이드
3. "서비스 확인하는 방법은?" → 서비스 관련 kubectl 명령어
4. 실제 명령어 터미널에서 실행 후 결과 확인
```

**예상 결과**:
- 리소스별 체계적인 kubectl 명령어 학습
- 실습 가능한 명령어와 예상 출력 제공
- 문제 해결 시나리오별 접근 방법 안내

---

## ✅ 성공 기준

### 필수 성공 기준
- [ ] **자동 모드 전환**: MCP 연결 실패 시 5초 내 오프라인 모드 전환
- [ ] **Fallback 응답 제공**: 5가지 주요 K8s 리소스에 대한 kubectl 가이드
- [ ] **시스템 진단 도구**: 5가지 핵심 구성요소 자동 진단
- [ ] **자동 복구**: 연결 복구 시 자동으로 정상 모드 복귀

### 추가 성공 기준
- [ ] **학습 효과**: 오프라인 상태에서도 K8s 지식 습득 가능
- [ ] **문제 해결 성공률**: 진단 가이드 따라 90% 이상 문제 해결
- [ ] **사용자 만족도**: 오프라인 모드에서도 유용한 도움 제공
- [ ] **복구 시간 단축**: 진단 도구 사용 시 평균 복구 시간 50% 단축

---

## 🔧 기술적 요구사항

### 외부 도구 의존성 최소화
```python
# subprocess를 통한 외부 명령어 실행
import subprocess
import shutil  # 명령어 존재 여부 확인

# 네트워크나 외부 서비스 의존성 없이 로컬 진단만 수행
# MCP 서버 상태만 Docker API로 확인
```

### 성능 최적화
```python
# 진단 명령어 병렬 실행
async def run_parallel_diagnostics():
    tasks = [
        asyncio.create_task(check_docker()),
        asyncio.create_task(check_kubectl()),
        asyncio.create_task(check_cluster()),
        # ... 기타 체크들
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)
```

### 에러 처리 강화
```python
# 진단 도구 자체의 실패 방지
try:
    diagnostic_result = await run_diagnostic()
except Exception as e:
    # 진단 도구 실패 시에도 기본 도움말 제공
    return get_basic_troubleshooting_guide()
```

---

## 🚨 위험 요소 및 대응

### 주요 위험 요소
1. **진단 도구 실행 실패**
   - subprocess 명령어 실행 시 권한 문제
   - 시스템별 명령어 차이 (Linux/macOS/Windows)

2. **무한 오프라인 모드**
   - 연결 복구되었으나 오프라인 모드 유지
   - 사용자가 수동 복구 방법 모름

3. **kubectl 명령어 실행 실패**
   - 사용자가 제시된 명령어 실행 시 에러
   - 권한이나 설정 문제로 실행 불가

### 대응 방안
- 진단 명령어별 개별 타임아웃 및 예외 처리
- 주기적 자동 연결 테스트 (30초마다)
- kubectl 명령어 실행 전 권한 체크 안내

## 📊 완료 후 다음 단계

Phase 2.3 완료 시:
- **Phase 3**: 전체 시스템 E2E 테스트에 오프라인 시나리오 포함
- **사용자 가이드**: 오프라인 모드 사용법 문서화
- **교육 컨텐츠**: kubectl 학습 과정 확장

**예상 연계 효과**:
- 시스템 가용성 99% → 99.9% 향상
- 사용자 이탈율 50% 감소
- K8s 학습 효과를 통한 사용자 역량 향상

---

## 📝 작업 완료 체크리스트

### 핵심 구현 사항
- [ ] **오프라인 응답 시스템**: FallbackResponseSystem 클래스, 5가지 리소스별 kubectl 가이드
- [ ] **시스템 진단 도구**: SystemDiagnostic 클래스, 5가지 핵심 체크, 단계별 해결 가이드
- [ ] **ChatSession 통합**: 자동 오프라인 모드 전환, 5가지 특수 명령어, 자동 복구
- [ ] **테스트 및 검증**: 3가지 주요 시나리오, 진단 정확성 90%+, 전환 안정성

**완료 예상일**: 2-3시간