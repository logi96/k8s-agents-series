# Phase 2.2: 사용자 친화적 에러 메시지 구현

## 🎯 목표 및 우선순위

**목표**: 기술적 에러를 이해하기 쉬운 한국어 메시지로 변환하고 Rich 포맷팅으로 시각적 개선  
**우선순위**: 높음 (사용자 경험 직접 영향)  
**예상 소요시간**: 2-3시간  
**전제조건**: Phase 2.1 완료 (에러 분류 시스템 구축)

---

## 📋 현재 상황 분석

### ✅ 완료된 작업 (Phase 2.1)
- MCP 에러 분류 시스템 구축
- 타입별 전용 예외 클래스 정의
- 자동 재시도 메커니즘 구현
- 에러 컨텍스트 정보 수집

### 🔄 현재 문제점
1. **기술적 에러 메시지**
   - "ConnectionRefusedError", "TimeoutError" 등 개발자 중심 메시지
   - 일반 사용자가 이해하기 어려운 전문 용어 사용

2. **해결 방법 부재**
   - 에러 발생 시 해결책 제시 없음
   - 사용자가 직접 문제를 해결해야 함

3. **시각적 피드백 부족**
   - 단조로운 텍스트 출력
   - 에러 심각도나 유형 미구분

---

## 🛠️ 구체적 작업 내용

### 작업 1: 에러 메시지 템플릿 시스템 구축

#### 1.1 메시지 템플릿 구조 정의

> **참조**: `common_interfaces_and_patterns.md` > "Rich 포맷팅 공통 패턴" 섹션

**기본 메시지 구조**:
```
[상태_아이콘] [사용자_친화적_제목]

[문제_상황_설명]

🔧 해결 방법:
  1️⃣ 첫 번째 해결 단계
  2️⃣ 두 번째 해결 단계
  3️⃣ 세 번째 해결 단계

⏱️ 예상 해결 시간: [시간_정보]
💡 팁: [추가_도움말]
```

#### 1.2 에러 타입별 메시지 템플릿

**연결 실패 메시지**:
```python
CONNECTION_ERROR_TEMPLATE = {
    "icon": "🔌",
    "title": "K8s 클러스터 연결 실패",
    "description": "MCP 서버 또는 Kubernetes 클러스터에 연결할 수 없습니다",
    "solutions": [
        "Docker Desktop이 실행 중인지 확인하세요",
        "Kubernetes가 활성화되어 있는지 확인하세요 (Settings → Kubernetes)",
        "MCP 서버 실행 상태를 확인하세요: docker ps | grep kubernetes-mcp-server"
    ],
    "estimated_time": "1-2분",
    "tip": "보통 Docker Desktop 재시작으로 해결됩니다"
}
```

**타임아웃 메시지**:
```python
TIMEOUT_ERROR_TEMPLATE = {
    "icon": "⏱️",
    "title": "요청 처리 시간 초과",
    "description": "클러스터 응답이 너무 느립니다",
    "solutions": [
        "클러스터 상태를 확인하세요: kubectl get nodes",
        "더 간단한 명령어로 시도해보세요",
        "잠시 후 다시 시도해보세요"
    ],
    "estimated_time": "즉시 재시도 가능",
    "tip": "\"노드 상태는?\" 처럼 간단한 질문부터 시작해보세요"
}
```

**권한 부족 메시지**:
```python
PERMISSION_ERROR_TEMPLATE = {
    "icon": "🔒",
    "title": "접근 권한 부족",
    "description": "해당 리소스에 접근할 권한이 없습니다",
    "solutions": [
        "현재 컨텍스트를 확인하세요: kubectl config current-context",
        "권한을 확인하세요: kubectl auth can-i --list",
        "관리자에게 필요한 권한을 요청하세요"
    ],
    "estimated_time": "관리자 승인 필요",
    "tip": "일반적으로 클러스터 관리자만 모든 리소스에 접근할 수 있습니다"
}
```

#### 1.3 동적 메시지 생성기

**메시지 포맷터 클래스**:
```python
class ErrorMessageFormatter:
    """에러 메시지 포맷터"""
    
    @staticmethod
    def format_connection_error(context: Dict[str, Any] = None) -> str:
        """연결 오류 메시지 포맷팅"""
        template = CONNECTION_ERROR_TEMPLATE
        
        # 컨텍스트에 따른 동적 조정
        if context and context.get("mcp_server_status") == "stopped":
            template["solutions"].insert(0, "MCP 서버를 시작하세요: docker start kubernetes-mcp-server")
        
        return cls._render_template(template)
    
    @staticmethod
    def format_timeout_error(timeout_seconds: int = 30, context: Dict[str, Any] = None) -> str:
        """타임아웃 오류 메시지 포맷팅"""
        template = TIMEOUT_ERROR_TEMPLATE.copy()
        template["title"] = f"요청 처리 시간 초과 ({timeout_seconds}초)"
        
        # 복잡한 쿼리인 경우 추가 안내
        if context and context.get("query_complexity", 0) > 7:
            template["solutions"].insert(1, "쿼리를 더 간단하게 나누어 시도해보세요")
        
        return cls._render_template(template)
    
    @staticmethod
    def _render_template(template: Dict[str, Any]) -> str:
        """템플릿을 Rich 포맷팅된 문자열로 변환"""
        from rich.panel import Panel
        
        content = f"[red]{template['icon']} {template['title']}[/red]\n\n"
        content += f"[yellow]원인:[/yellow] {template['description']}\n\n"
        content += "[green]해결 방법:[/green]\n"
        
        for i, solution in enumerate(template['solutions'], 1):
            content += f"  {i}️⃣ {solution}\n"
        
        content += f"\n[blue]⏱️ 예상 해결 시간:[/blue] {template['estimated_time']}"
        
        if template.get('tip'):
            content += f"\n[cyan]💡 팁:[/cyan] {template['tip']}"
        
        panel = Panel.fit(
            content,
            title="오류",
            border_style="red"
        )
        return str(panel)
```

### 작업 2: Rich 포맷팅 적용

#### 2.1 색상 및 스타일 표준화

> **참조**: `common_interfaces_and_patterns.md` > "Rich 포맷팅 공통 패턴" 섹션

**에러 심각도별 색상 체계**:
- Critical(bright_red), High(red), Medium(yellow), Low(blue), Info(cyan)

**아이콘 표준화**:  
- 연결실패(🔌), 타임아웃(⏱️), 권한거부(🔒), 리소스없음(🔍), 클러스터불가(🚫), 서버오류(🔥), 네트워크오류(🌐), 알수없음(❓)

#### 2.2 패널 및 테이블 활용

**에러 요약 테이블**:
- Rich Table 활용하여 최근 5개 에러 표시
- 컬럼: 시간, 오류유형, 상태, 복구시도
- 색상: cyan, red, yellow, green

#### 2.3 상호작용적 도움말

**단계별 가이드 생성**:
- Rich Panel + Columns 활용
- 연결실패: Docker 확인 → K8s 활성화 → MCP 서버 확인 → 재시작
- 4단계 시각적 가이드 생성

### 작업 3: CLI 통합 및 사용자 경험 개선

#### 3.1 CLI 응답 포맷팅 업그레이드

**K8sOpsCLI 에러 포맷팅 개선**:
```python
class K8sOpsCLI:
    def _format_mcp_error(self, error: MCPClientError, context: Dict[str, Any] = None) -> str:
        """MCP 에러를 Rich 포맷팅으로 표시"""
        # 에러 타입별 전용 포맷터 사용 → 안전한 기본 메시지 폴백
        return self._apply_error_type_formatter(error, context)
    
    def _format_generic_error(self, error: MCPClientError, context: Dict[str, Any] = None) -> str:
        """일반 에러 포맷팅 - Rich 패널로 3단계 해결방법 제시"""
        return self._create_generic_error_panel(error)
```

#### 3.2 성공 응답 포맷팅 개선

**성공 메시지도 Rich 포맷팅 적용**:
```python
def _format_agent_response(self, result: dict[str, Any]) -> str:
    """에이전트 응답을 사용자 친화적으로 포맷팅 - Rich 적용"""
    from rich.panel import Panel
    from rich.progress import Progress
    
    status = result.get("status", "unknown")
    agent_name = result.get("agent_name", "K8s Assistant")
    summary = result.get("summary", "")
    
    if status == "success":
        response_text = f"[green]✅ {agent_name}[/green]\n"
        if summary:
            response_text += f"{summary}\n"
        
        # 실행 시간 표시
        execution_time = result.get("execution_time", 0)
        if execution_time:
            response_text += f"\n[blue]⚡ 실행 시간: {execution_time:.2f}초[/blue]"
        
        # MCP 연결 상태 표시
        data = result.get("data", {})
        if isinstance(data, dict) and "mcp_connection" in data:
            mcp_status = data["mcp_connection"]
            status_icon = "🟢" if mcp_status == "active" else "🟡"
            response_text += f"\n[dim]{status_icon} MCP 연결: {mcp_status}[/dim]"
        
        # 추가 정보나 추천사항
        recommendations = result.get("recommendations", [])
        if recommendations:
            response_text += "\n\n[cyan]💡 추천 사항:[/cyan]"
            for i, rec in enumerate(recommendations[:3], 1):
                response_text += f"\n  {i}. {rec}"
        
        panel = Panel.fit(
            response_text,
            title="완료",
            border_style="green"
        )
        return str(panel)
    
    # 에러 응답은 MCP 에러 핸들러에서 처리됨
    return f"🤖 {agent_name}: {summary}"
```

#### 3.3 도움말 시스템 강화

**통합 도움말 메시지**:
```python
def format_help_message() -> str:
    """개선된 도움말 메시지"""
    from rich.panel import Panel
    from rich.columns import Columns
    
    basic_commands = Panel(
        "[blue]기본 명령어:[/blue]\n"
        "• 노드 목록 보여줘\n"
        "• default 네임스페이스 Pod 상태는?\n" 
        "• 리소스 사용량은?\n"
        "• 네임스페이스 목록 알려줘",
        title="🎯 기본 사용법",
        border_style="blue"
    )
    
    special_commands = Panel(
        "[yellow]특수 명령어:[/yellow]\n"
        "• [code]/stats[/code] - 세션 통계\n"
        "• [code]/test[/code] - 연결 테스트\n"
        "• [code]/diagnose[/code] - 시스템 진단\n"
        "• [code]/help[/code] - 이 도움말",
        title="🔧 시스템 명령어",
        border_style="yellow"
    )
    
    error_help = Panel(
        "[red]오류 발생 시:[/red]\n"
        "• 에러 메시지의 해결 방법을 따라하세요\n"
        "• /diagnose로 시스템 상태 확인\n"
        "• 간단한 명령어부터 다시 시도\n"
        "• 문제 지속 시 재시작 권장",
        title="🚨 문제 해결",
        border_style="red"
    )
    
    columns = Columns([basic_commands, special_commands, error_help], equal=True)
    
    main_panel = Panel(
        f"{str(columns)}\n\n[green]💬 자연어로 편하게 대화하세요![/green]\n"
        "[dim]\"쿠버네티스 클러스터 상태가 어때?\" 같이 자연스럽게 질문해보세요.[/dim]",
        title="🤖 K8s Operations Assistant 도움말",
        border_style="green"
    )
    
    return str(main_panel)
```

---

## 🧪 테스트 시나리오

### 시나리오 1: 연결 실패 메시지 테스트

**환경 설정**:
```bash
docker stop kubernetes-mcp-server
uv run k8s-ops chat
```

**테스트 실행**:
```
사용자 입력: "노드 목록을 보여주세요"
```

**예상 결과**:
- 🔌 아이콘과 "K8s 클러스터 연결 실패" 제목
- 명확한 원인 설명
- 3-4단계 해결 방법 제시
- 예상 해결 시간 안내
- Rich 포맷팅된 패널 출력

### 시나리오 2: 권한 부족 메시지 테스트

**환경 설정**:
```bash
kubectl create clusterrolebinding test-user --clusterrole=view --user=$(whoami)
```

**테스트 실행**:
```
사용자 입력: "kube-system secrets를 보여주세요"
```

**예상 결과**:
- 🔒 아이콘과 "접근 권한 부족" 제목
- 권한 확인 방법 안내
- 관리자 요청 절차 설명
- 재시도 권장하지 않음 표시

### 시나리오 3: 도움말 시스템 테스트

**테스트 실행**:
```
사용자 입력: "/help"
```

**예상 결과**:
- 3개 컬럼 레이아웃 (기본 명령어, 특수 명령어, 문제 해결)
- Rich 포맷팅된 패널들
- 색상 구분된 섹션들
- 자연어 사용 안내

---

## ✅ 성공 기준

### 필수 성공 기준
- [ ] **8가지 주요 에러 타입 메시지**: 모든 주요 에러에 대한 한국어 메시지
- [ ] **Rich 포맷팅 적용**: 모든 에러 메시지에 색상, 아이콘, 패널 적용
- [ ] **해결 방법 제시**: 각 에러마다 구체적인 3-4단계 해결 방법
- [ ] **시각적 일관성**: 통일된 색상 체계 및 레이아웃

### 추가 성공 기준
- [ ] **컨텍스트 기반 메시지**: 상황에 따른 동적 메시지 조정
- [ ] **다국어 확장성**: 메시지 템플릿 구조로 향후 영어 지원 가능
- [ ] **접근성 고려**: 색맹 사용자도 아이콘으로 구분 가능
- [ ] **모바일 호환성**: 터미널 폭이 좁아도 읽기 쉬운 포맷

---

## 🔧 기술적 요구사항

### Rich 라이브러리 설정
```bash
# Rich 라이브러리 버전 확인 및 업데이트
uv show rich
# 필요시: uv add rich>=13.0.0
```

### 메시지 템플릿 관리
```python
# 메시지 외부화 (향후 다국어 지원)
ERROR_MESSAGES_KR = {
    "connection_failed": {
        "title": "K8s 클러스터 연결 실패",
        "description": "MCP 서버 또는 Kubernetes 클러스터에 연결할 수 없습니다",
        # ... 기타 메시지들
    }
}
```

### 테스트 자동화
```bash
# 메시지 포맷팅 단위 테스트
uv run pytest tests/unit/test_error_formatting.py -v

# 시각적 출력 테스트 (수동)
uv run python scripts/test_error_messages.py
```

---

## 🚨 위험 요소 및 대응

### 주요 위험 요소
1. **Rich 포맷팅 성능 영향**
   - 복잡한 패널 생성으로 인한 지연
   - 메모리 사용량 증가

2. **터미널 호환성 문제**
   - 일부 터미널에서 색상 미지원
   - 폰트나 아이콘 표시 문제

3. **메시지 길이 과다**
   - 너무 상세한 설명으로 인한 가독성 저하
   - 스크롤 필요한 긴 메시지

### 대응 방안
- Rich 포맷팅 실패 시 기본 텍스트로 폴백
- 터미널 기능 감지 후 적응적 출력
- 메시지 길이 제한 (최대 10줄)

---

## 📊 완료 후 다음 단계

Phase 2.2 완료 후:
- **Phase 2.3**: Graceful Degradation에서 오프라인 메시지 활용
- **Phase 3.3**: 사용성 분석에서 메시지 효과성 측정
- **사용자 피드백**: 실제 사용자 테스트를 통한 메시지 개선

**기대 효과**:
- 사용자 에러 경험 만족도 90% 이상
- 에러 복구 시간 50% 단축
- 도움말 요청 빈도 30% 감소

---

## 📝 작업 완료 체크리스트

### 메시지 템플릿 시스템
- [ ] `interfaces/cli/error_messages.py` 생성
- [ ] 8가지 에러 타입별 메시지 템플릿 정의
- [ ] `ErrorMessageFormatter` 클래스 구현
- [ ] 동적 메시지 생성 로직 구현

### Rich 포맷팅 적용
- [ ] 색상 및 아이콘 표준화 (공통 패턴 파일 기준)
- [ ] 패널, 테이블, 컬럼 레이아웃 구현
- [ ] 에러 요약 테이블 기능 구현
- [ ] 단계별 가이드 생성 기능 구현

### CLI 통합
- [ ] `K8sOpsCLI._format_mcp_error()` 메서드 업그레이드
- [ ] 성공 응답 포맷팅 개선
- [ ] 통합 도움말 시스템 구현 (`/help` 명령어)
- [ ] 포맷팅 실패 시 안전한 폴백 메커니즘

### 테스트 및 검증
- [ ] 3가지 주요 시나리오 시각적 테스트 통과
- [ ] 터미널 호환성 테스트 (최소 3개 터미널)
- [ ] 메시지 가독성 사용자 테스트
- [ ] 성능 영향 측정 (포맷팅 시간 < 0.1초)

**완료 예상일**: 이 계획 기준 2-3시간 내 완료 가능