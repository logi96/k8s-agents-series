# K8s 지능형 운영 시스템 - 사용자 경험 설계

> **K8s 지능형 운영 시스템** - 직관적이고 접근 가능한 사용자 인터페이스 경험  
> 자연어 처리와 시각적 피드백을 통한 사용자 중심 설계

## 📖 문서 네비게이션

- [CLI 구현](01-cli-implementation.md)
- [API 설계](02-api-design.md)
- **[사용자 경험](03-user-experience.md)** ← 현재 문서

---

## 1. 사용자 경험 설계 원칙

### 1.1 핵심 UX 철학

```yaml
사용자 경험 원칙:

1. 자연스러운 상호작용 (Natural Interaction):
   - 일상 언어로 대화하듯 상호작용
   - 기술적 지식 없이도 사용 가능
   - 컨텍스트 인식 및 학습

2. 즉시 피드백 (Immediate Feedback):
   - 실시간 처리 상태 표시
   - 시각적 진행 상황 표시
   - 명확한 성공/실패 표시

3. 안전한 탐험 (Safe Exploration):
   - 위험한 작업 사전 경고
   - 실행 전 미리보기 제공
   - 쉬운 롤백 및 복구

4. 점진적 공개 (Progressive Disclosure):
   - 초보자용 단순 인터페이스
   - 고급 사용자용 상세 옵션
   - 필요에 따른 정보 확장

5. 접근성 우선 (Accessibility First):
   - 다국어 지원 (한국어/영어)
   - 색상에 의존하지 않는 정보 전달
   - 키보드 탐색 지원
```

### 1.2 사용자 페르소나

```yaml
# 주요 사용자 그룹 정의

페르소나 1: 신입 DevOps 엔지니어 (김개발)
- 경험: Kubernetes 기초 지식
- 목표: 빠른 문제 해결 및 학습
- 고민: 복잡한 명령어와 옵션
- 선호: 단계별 가이드, 예시 제공

페르소나 2: 시니어 SRE (박운영)
- 경험: 10년+ 운영 경험  
- 목표: 효율적인 대규모 운영
- 고민: 반복 작업 자동화
- 선호: 고급 옵션, 배치 실행

페르소나 3: 보안 담당자 (이보안)
- 경험: 보안 전문가
- 목표: 컴플라이언스 및 취약점 관리
- 고민: 전사 보안 정책 적용
- 선호: 상세 보고서, 정책 템플릿

페르소나 4: 개발팀 리더 (최팀장)
- 경험: 개발 및 관리 경험
- 목표: 팀 생산성 향상
- 고민: 비용 최적화, 성능 모니터링
- 선호: 대시보드, 트렌드 분석
```

## 2. 대화형 인터페이스 UX

### 2.1 자연어 대화 패턴

```python
# interfaces/ux/src/conversation_patterns.py
from typing import Dict, List, Optional
from dataclasses import dataclass
from enum import Enum

class ConversationTone(Enum):
    PROFESSIONAL = "professional"
    FRIENDLY = "friendly"
    URGENT = "urgent"
    EDUCATIONAL = "educational"

@dataclass
class ConversationContext:
    user_experience_level: str  # beginner, intermediate, expert
    preferred_language: str     # ko, en, auto
    conversation_tone: ConversationTone
    previous_queries: List[str]
    current_namespace: Optional[str]
    user_permissions: List[str]

class ConversationUX:
    """대화형 UX 관리자"""
    
    def __init__(self):
        self.greeting_patterns = self._load_greeting_patterns()
        self.response_templates = self._load_response_templates()
        self.help_suggestions = self._load_help_suggestions()
    
    def generate_contextual_greeting(self, context: ConversationContext) -> str:
        """컨텍스트 기반 인사말 생성"""
        
        greetings = {
            "beginner": {
                "ko": "안녕하세요! K8s 운영을 도와드릴게요. 궁금한 것이 있으면 자연스럽게 말씀해 주세요.",
                "en": "Hello! I'm here to help with your K8s operations. Feel free to ask me anything naturally."
            },
            "intermediate": {
                "ko": "안녕하세요! 어떤 클러스터 작업을 도와드릴까요?",
                "en": "Hi! What cluster operations can I help you with today?"
            },
            "expert": {
                "ko": "준비됐습니다. 무엇을 실행할까요?",
                "en": "Ready. What would you like to execute?"
            }
        }
        
        level = context.user_experience_level
        lang = context.preferred_language if context.preferred_language != "auto" else "ko"
        
        greeting = greetings.get(level, greetings["intermediate"])[lang]
        
        # 이전 세션 컨텍스트 추가
        if context.previous_queries:
            context_addition = {
                "ko": f"\n이전에 {context.current_namespace or '클러스터'}에서 작업하셨네요. 계속 도와드릴까요?",
                "en": f"\nI see you were working on {context.current_namespace or 'the cluster'} before. Shall we continue?"
            }
            greeting += context_addition[lang]
        
        return greeting

    def format_response_for_user(self, 
                                response: str, 
                                context: ConversationContext,
                                response_type: str = "answer") -> Dict[str, Any]:
        """사용자별 맞춤 응답 포맷팅"""
        
        formatted_response = {
            "content": response,
            "tone": context.conversation_tone.value,
            "follow_up_suggestions": [],
            "learning_tips": [],
            "related_commands": [],
            "safety_warnings": []
        }
        
        # 경험 수준별 추가 정보
        if context.user_experience_level == "beginner":
            formatted_response["learning_tips"] = self._generate_learning_tips(response)
            formatted_response["related_commands"] = self._suggest_related_commands(response)
        
        # 위험한 작업 감지 및 경고
        safety_warnings = self._detect_safety_concerns(response)
        if safety_warnings:
            formatted_response["safety_warnings"] = safety_warnings
        
        # 후속 질문 제안
        formatted_response["follow_up_suggestions"] = self._generate_follow_up_suggestions(
            response, context, response_type
        )
        
        return formatted_response

    def _generate_learning_tips(self, response: str) -> List[Dict[str, str]]:
        """초보자용 학습 팁 생성"""
        
        tips = []
        
        # Kubernetes 용어 설명
        k8s_terms = {
            "Pod": "애플리케이션을 실행하는 가장 작은 단위입니다",
            "Deployment": "Pod들을 관리하고 배포하는 리소스입니다",
            "Service": "Pod들에 대한 네트워크 접근을 제공합니다",
            "Namespace": "클러스터 내 리소스를 논리적으로 분리합니다"
        }
        
        for term, explanation in k8s_terms.items():
            if term.lower() in response.lower():
                tips.append({
                    "type": "terminology",
                    "title": f"💡 {term}이란?",
                    "content": explanation
                })
        
        # 명령어 설명
        if "kubectl" in response:
            tips.append({
                "type": "command",
                "title": "🔧 kubectl 명령어",
                "content": "kubectl은 Kubernetes 클러스터를 관리하는 명령줄 도구입니다"
            })
        
        return tips[:3]  # 최대 3개까지

    def _generate_follow_up_suggestions(self, 
                                       response: str, 
                                       context: ConversationContext,
                                       response_type: str) -> List[str]:
        """후속 질문 제안 생성"""
        
        suggestions = []
        
        # 응답 유형별 제안
        if response_type == "analysis":
            suggestions.extend([
                "이 문제를 어떻게 해결할 수 있을까요?",
                "비슷한 문제를 예방하려면 어떻게 해야 하나요?",
                "다른 리소스도 확인해 주세요"
            ])
        
        elif response_type == "optimization":
            suggestions.extend([
                "이 권장사항을 적용해 주세요",
                "예상 절감 효과는 얼마나 되나요?",
                "다른 최적화 방법도 있나요?"
            ])
        
        elif response_type == "troubleshooting":
            suggestions.extend([
                "문제가 해결됐는지 확인해 주세요",
                "로그를 더 자세히 분석해 주세요",
                "근본 원인을 찾아주세요"
            ])
        
        # 컨텍스트 기반 제안
        if context.current_namespace:
            suggestions.append(f"{context.current_namespace} 외 다른 네임스페이스도 확인해 주세요")
        
        # 사용자 경험 수준별 제안
        if context.user_experience_level == "beginner":
            suggestions.append("이것과 관련된 기본 개념을 설명해 주세요")
        elif context.user_experience_level == "expert":
            suggestions.append("이것을 자동화할 수 있는 방법을 알려주세요")
        
        return suggestions[:5]  # 최대 5개까지

    def _detect_safety_concerns(self, response: str) -> List[Dict[str, str]]:
        """안전 관련 우려사항 감지"""
        
        warnings = []
        dangerous_keywords = {
            "delete": "⚠️ 삭제 작업은 되돌릴 수 없습니다",
            "scale": "⚠️ 스케일링은 서비스 가용성에 영향을 줄 수 있습니다", 
            "restart": "⚠️ 재시작은 일시적인 서비스 중단을 발생시킵니다",
            "drain": "⚠️ 노드 드레인은 해당 노드의 모든 Pod를 이동시킵니다"
        }
        
        response_lower = response.lower()
        
        for keyword, warning in dangerous_keywords.items():
            if keyword in response_lower:
                warnings.append({
                    "type": "safety",
                    "level": "high" if keyword in ["delete", "drain"] else "medium",
                    "message": warning,
                    "recommendation": "실행 전 백업을 확인하고 영향 범위를 검토하세요"
                })
        
        return warnings
```

### 2.2 시각적 피드백 시스템

```python
# interfaces/ux/src/visual_feedback.py
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn
from rich.panel import Panel
from rich.table import Table
from rich.tree import Tree
from rich.text import Text
from rich.emoji import Emoji
import asyncio
from typing import Dict, Any, List
import time

class VisualFeedbackManager:
    """시각적 피드백 관리자"""
    
    def __init__(self, console: Console):
        self.console = console
        self.current_operations = {}
        self.feedback_styles = self._load_feedback_styles()
    
    def _load_feedback_styles(self) -> Dict[str, Dict[str, str]]:
        """피드백 스타일 정의"""
        return {
            "success": {
                "color": "green",
                "icon": "✅",
                "border": "green"
            },
            "warning": {
                "color": "yellow", 
                "icon": "⚠️",
                "border": "yellow"
            },
            "error": {
                "color": "red",
                "icon": "❌",
                "border": "red"
            },
            "info": {
                "color": "blue",
                "icon": "ℹ️",
                "border": "blue"
            },
            "processing": {
                "color": "cyan",
                "icon": "🔄",
                "border": "cyan"
            }
        }

    async def show_thinking_animation(self, message: str = "Thinking...") -> str:
        """사고 중 애니메이션"""
        
        thinking_phases = [
            "🤔 분석 중...",
            "🔍 정보 수집 중...", 
            "⚙️ 처리 중...",
            "💡 솔루션 생성 중..."
        ]
        
        operation_id = f"thinking_{int(time.time())}"
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console,
            transient=True
        ) as progress:
            
            task = progress.add_task(thinking_phases[0], total=None)
            
            for i, phase in enumerate(thinking_phases):
                progress.update(task, description=phase)
                await asyncio.sleep(1 + i * 0.5)  # 점진적으로 느려짐
        
        return operation_id

    def show_operation_progress(self, 
                              operation_type: str,
                              steps: List[str],
                              estimated_time: int = None) -> str:
        """작업 진행 상황 표시"""
        
        operation_id = f"{operation_type}_{int(time.time())}"
        
        with Progress(
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeElapsedColumn(),
            console=self.console
        ) as progress:
            
            task = progress.add_task(f"🚀 {operation_type.title()}", total=len(steps))
            
            for i, step in enumerate(steps):
                progress.update(task, description=f"📋 {step}", advance=1)
                time.sleep(1)  # 실제로는 작업 완료를 기다림
        
        return operation_id

    def show_result_summary(self, 
                           result_type: str,
                           summary: Dict[str, Any],
                           details: List[Dict[str, Any]] = None):
        """결과 요약 표시"""
        
        style = self.feedback_styles.get(result_type, self.feedback_styles["info"])
        
        # 요약 패널
        summary_content = self._format_summary_content(summary)
        
        panel = Panel(
            summary_content,
            title=f"{style['icon']} {result_type.title()} Results",
            border_style=style["border"],
            padding=(1, 2)
        )
        
        self.console.print(panel)
        
        # 상세 정보 테이블
        if details:    
            self._show_details_table(details, result_type)

    def _format_summary_content(self, summary: Dict[str, Any]) -> str:
        """요약 내용 포맷팅"""
        
        lines = []
        
        for key, value in summary.items():
            # 키를 사용자 친화적으로 변환
            display_key = key.replace("_", " ").title()
            
            # 값에 따른 아이콘 추가
            if isinstance(value, bool):
                icon = "✅" if value else "❌"
                lines.append(f"{icon} {display_key}: {'Yes' if value else 'No'}")
            elif isinstance(value, (int, float)):
                if "error" in key.lower() or "fail" in key.lower():
                    icon = "❌" if value > 0 else "✅"
                else:
                    icon = "📊"
                lines.append(f"{icon} {display_key}: {value}")
            else:
                lines.append(f"• {display_key}: {value}")
        
        return "\n".join(lines)

    def _show_details_table(self, details: List[Dict[str, Any]], table_type: str):
        """상세 정보 테이블 표시"""
        
        if not details:
            return
        
        table = Table(title=f"📋 {table_type.title()} Details")
        
        # 첫 번째 항목의 키를 기반으로 컬럼 생성
        if details:
            for key in details[0].keys():
                column_name = key.replace("_", " ").title()
                table.add_column(column_name, style="cyan")
        
        # 데이터 행 추가
        for item in details:
            row = []
            for value in item.values():
                if isinstance(value, bool):
                    row.append("✅" if value else "❌")
                elif isinstance(value, (int, float)):
                    row.append(str(value))
                else:
                    row.append(str(value)[:50] + "..." if len(str(value)) > 50 else str(value))
            table.add_row(*row)
        
        self.console.print(table)

    def show_interactive_confirmation(self, 
                                    message: str,
                                    risk_level: str = "medium",
                                    details: List[str] = None) -> bool:
        """대화형 확인 다이얼로그"""
        
        risk_styles = {
            "low": {"color": "green", "icon": "✅"},
            "medium": {"color": "yellow", "icon": "⚠️"},
            "high": {"color": "red", "icon": "🚨"}
        }
        
        style = risk_styles.get(risk_level, risk_styles["medium"])
        
        # 확인 메시지 패널
        panel_content = f"{style['icon']} {message}"
        
        if details:
            panel_content += "\n\n" + "\n".join([f"• {detail}" for detail in details])
        
        panel_content += f"\n\n[{style['color']}]Risk Level: {risk_level.upper()}[/{style['color']}]"
        
        panel = Panel(
            panel_content,
            title="🤔 Confirmation Required",
            border_style=style["color"],
            padding=(1, 2)
        )
        
        self.console.print(panel)
        
        # 사용자 입력 받기
        response = self.console.input("\n[bold]Continue? (y/N): [/bold]").lower()
        return response in ['y', 'yes', '네', '예']

    def show_help_tree(self, help_categories: Dict[str, List[str]]):
        """도움말 트리 구조 표시"""
        
        tree = Tree("🎯 K8s Operations Assistant Help")
        
        for category, items in help_categories.items():
            category_branch = tree.add(f"📂 {category}")
            
            for item in items:
                category_branch.add(f"📄 {item}")
        
        self.console.print(tree)

    def show_error_with_suggestions(self, 
                                  error_message: str,
                                  suggestions: List[str],
                                  error_code: str = None):
        """오류와 함께 제안사항 표시"""
        
        # 오류 패널
        error_panel = Panel(
            f"❌ {error_message}",
            title=f"Error {error_code}" if error_code else "Error",
            border_style="red",
            padding=(1, 2)
        )
        
        self.console.print(error_panel)
        
        # 제안사항
        if suggestions:
            self.console.print("\n[bold yellow]💡 Suggestions:[/bold yellow]")
            for i, suggestion in enumerate(suggestions, 1):
                self.console.print(f"  {i}. {suggestion}")

class ProgressTracker:
    """작업 진행 상황 추적"""
    
    def __init__(self, console: Console):
        self.console = console
        self.active_tasks = {}
    
    async def track_long_operation(self, 
                                  operation_name: str,
                                  steps: List[str],
                                  step_functions: List[callable]) -> Dict[str, Any]:
        """장기 작업 추적"""
        
        results = {}
        
        with Progress(
            TextColumn("[progress.description]{task.description}", justify="left"),
            BarColumn(bar_width=None),
            "[progress.percentage]{task.percentage:>3.1f}%",
            "•",
            TimeElapsedColumn(),
            console=self.console
        ) as progress:
            
            task = progress.add_task(f"🚀 {operation_name}", total=len(steps))
            
            for i, (step_name, step_func) in enumerate(zip(steps, step_functions)):
                progress.update(task, description=f"📋 {step_name}")
                
                try:
                    step_result = await step_func() if asyncio.iscoroutinefunction(step_func) else step_func()
                    results[step_name] = {
                        "status": "success",
                        "result": step_result
                    }
                    progress.update(task, advance=1)
                    
                except Exception as e:
                    results[step_name] = {
                        "status": "error",
                        "error": str(e)
                    }
                    progress.update(task, description=f"❌ {step_name} failed")
                    break
        
        return results
```

## 3. 도움말 및 가이드 시스템

### 3.1 상황별 도움말

```python
# interfaces/ux/src/help_system.py
from typing import Dict, List, Any, Optional
import re
from dataclasses import dataclass

@dataclass
class HelpContext:
    current_command: Optional[str]
    error_occurred: bool
    user_input: str
    namespace: Optional[str]
    user_level: str

class ContextualHelpSystem:
    """상황별 도움말 시스템"""
    
    def __init__(self):
        self.help_database = self._load_help_database()
        self.quick_fixes = self._load_quick_fixes()
        self.examples = self._load_examples()
    
    def _load_help_database(self) -> Dict[str, Any]:
        """도움말 데이터베이스 로드"""
        return {
            "getting_started": {
                "title": "🚀 시작하기",
                "content": [
                    "자연어로 질문하세요: '서비스가 느려졌어'",
                    "특정 리소스 분석: 'nginx pod 상태 확인해줘'",
                    "비용 분석: '이번 달 비용은 얼마야?'",
                    "보안 스캔: '취약점을 찾아줘'"
                ],
                "examples": [
                    "왜 Pod가 재시작돼?",
                    "메모리 사용량이 높은 서비스는?",
                    "배포를 롤백해줘"
                ]
            },
            "troubleshooting": {
                "title": "🔧 문제 해결",
                "content": [
                    "증상을 자세히 설명하세요",
                    "언제부터 문제가 시작됐는지 알려주세요",
                    "영향받는 서비스나 네임스페이스를 명시하세요"
                ],
                "common_issues": {
                    "pod_crashes": {
                        "symptoms": ["Pod가 계속 재시작", "CrashLoopBackOff"],
                        "questions": [
                            "어떤 Pod가 문제인가요?",
                            "언제부터 재시작하기 시작했나요?",
                            "최근에 배포한 변경사항이 있나요?"
                        ]
                    },
                    "performance_issues": {
                        "symptoms": ["응답이 느림", "타임아웃 발생"],
                        "questions": [
                            "어떤 서비스가 느린가요?",
                            "평소 응답 시간은 어떻게 되나요?",
                            "특정 시간대에 더 느린가요?"
                        ]
                    }
                }
            },
            "optimization": {
                "title": "⚡ 최적화",
                "content": [
                    "비용 최적화: 'k8s-ops optimize cost'",
                    "성능 최적화: 'k8s-ops optimize performance'", 
                    "리소스 최적화: 'k8s-ops optimize resources'"
                ],
                "best_practices": [
                    "정기적인 리소스 사용률 모니터링",
                    "미사용 리소스 정리",
                    "적절한 리소스 리미트 설정"
                ]
            }
        }
    
    def generate_contextual_help(self, context: HelpContext) -> Dict[str, Any]:
        """상황별 도움말 생성"""
        
        help_response = {
            "relevant_help": [],
            "quick_actions": [],
            "examples": [],
            "learning_resources": []
        }
        
        # 오류 발생 시 문제 해결 도움말
        if context.error_occurred:
            help_response["relevant_help"].append(
                self._get_error_specific_help(context.user_input)
            )
        
        # 명령어 기반 도움말
        if context.current_command:
            help_response["relevant_help"].append(
                self._get_command_help(context.current_command)
            )
        
        # 사용자 입력 분석 기반 도움말
        input_analysis = self._analyze_user_input(context.user_input)
        help_response["relevant_help"].extend(
            self._get_intent_based_help(input_analysis)
        )
        
        # 사용자 레벨별 추천
        help_response["learning_resources"] = self._get_level_appropriate_resources(
            context.user_level
        )
        
        return help_response
    
    def _analyze_user_input(self, user_input: str) -> Dict[str, Any]:
        """사용자 입력 분석"""
        
        # 의도 분류
        intent_patterns = {
            "troubleshooting": ["문제", "오류", "에러", "느려", "안됨", "실패"],
            "analysis": ["분석", "확인", "보여", "조회", "상태"],
            "optimization": ["최적화", "비용", "절약", "개선", "효율"],
            "deployment": ["배포", "업데이트", "롤백", "버전"],
            "security": ["보안", "취약점", "스캔", "검사"]
        }
        
        detected_intents = []
        for intent, keywords in intent_patterns.items():
            if any(keyword in user_input for keyword in keywords):
                detected_intents.append(intent)
        
        # 리소스 타입 감지
        resource_patterns = {
            "pod": ["pod", "파드"],
            "service": ["service", "서비스", "svc"],
            "deployment": ["deployment", "배포", "deploy"],
            "namespace": ["namespace", "네임스페이스", "ns"]
        }
        
        detected_resources = []
        for resource, keywords in resource_patterns.items():
            if any(keyword in user_input.lower() for keyword in keywords):
                detected_resources.append(resource)
        
        return {
            "intents": detected_intents,
            "resources": detected_resources,
            "urgency": self._detect_urgency(user_input)
        }
    
    def _detect_urgency(self, user_input: str) -> str:
        """긴급도 감지"""
        
        urgent_keywords = ["긴급", "급함", "빨리", "즉시", "urgent", "asap", "critical"]
        high_keywords = ["문제", "오류", "에러", "down", "fail"]
        
        user_input_lower = user_input.lower()
        
        if any(keyword in user_input_lower for keyword in urgent_keywords):
            return "urgent"
        elif any(keyword in user_input_lower for keyword in high_keywords):
            return "high"
        else:
            return "normal"
    
    def generate_smart_suggestions(self, 
                                 user_input: str,
                                 context: HelpContext) -> List[Dict[str, str]]:
        """스마트 제안사항 생성"""
        
        suggestions = []
        
        # 입력 분석
        analysis = self._analyze_user_input(user_input)
        
        # 의도별 제안
        for intent in analysis["intents"]:
            if intent == "troubleshooting":
                suggestions.extend([
                    {
                        "type": "command",
                        "title": "로그 확인",
                        "command": f"kubectl logs -f deployment/{analysis['resources'][0] if analysis['resources'] else 'your-app'}"
                    },
                    {
                        "type": "query",
                        "title": "이벤트 확인",
                        "query": "최근 이벤트를 보여줘"
                    }
                ])
            
            elif intent == "analysis":
                suggestions.extend([
                    {
                        "type": "query",
                        "title": "리소스 사용률 확인",
                        "query": "리소스 사용률을 분석해줘"
                    },
                    {
                        "type": "query", 
                        "title": "성능 분석",
                        "query": "성능 문제를 분석해줘"
                    }
                ])
        
        # 긴급도별 제안
        if analysis["urgency"] == "urgent":
            suggestions.insert(0, {
                "type": "escalation",
                "title": "긴급 상황 에스컬레이션",
                "action": "긴급 대응팀에 알림"
            })
        
        return suggestions[:5]  # 최대 5개 제안

class InteractiveGuide:
    """대화형 가이드"""
    
    def __init__(self):
        self.guided_flows = self._load_guided_flows()
    
    def _load_guided_flows(self) -> Dict[str, Any]:
        """가이드 플로우 정의"""
        return {
            "first_time_setup": {
                "title": "🎯 첫 사용 가이드",
                "steps": [
                    {
                        "title": "환영합니다!",
                        "content": "K8s 지능형 운영 시스템에 오신 것을 환영합니다.",
                        "action": "계속하려면 Enter를 누르세요"
                    },
                    {
                        "title": "기본 설정",
                        "content": "기본 네임스페이스를 설정하시겠습니까?",
                        "action": "input_namespace"
                    },
                    {
                        "title": "첫 번째 질문",
                        "content": "무엇을 도와드릴까요? 자연스럽게 말씀하세요.",
                        "examples": [
                            "클러스터 상태가 어때?",
                            "Pod 목록을 보여줘",
                            "비용을 분석해줘"
                        ]
                    }
                ]
            },
            "troubleshooting_guide": {
                "title": "🔧 문제 해결 가이드",
                "steps": [
                    {
                        "title": "문제 설명",
                        "content": "어떤 문제를 겪고 계신가요?",
                        "input_type": "text",
                        "validation": "required"
                    },
                    {
                        "title": "영향 범위",
                        "content": "어떤 서비스나 네임스페이스가 영향을 받나요?",
                        "input_type": "text"
                    },
                    {
                        "title": "발생 시점",
                        "content": "언제부터 이 문제가 시작됐나요?",
                        "input_type": "select",
                        "options": ["방금", "1시간 전", "오늘", "며칠 전", "잘 모름"]
                    },
                    {
                        "title": "분석 시작",
                        "content": "제공해 주신 정보를 바탕으로 분석을 시작하겠습니다.",
                        "action": "start_analysis"
                    }
                ]
            }
        }
    
    async def run_guided_flow(self, flow_name: str, console: Console) -> Dict[str, Any]:
        """가이드 플로우 실행"""
        
        flow = self.guided_flows.get(flow_name)
        if not flow:
            return {"error": "Unknown flow"}
        
        results = {}
        
        console.print(Panel(
            f"📋 {flow['title']}",
            border_style="cyan"
        ))
        
        for i, step in enumerate(flow["steps"], 1):
            console.print(f"\n[bold cyan]Step {i}: {step['title']}[/bold cyan]")
            console.print(step["content"])
            
            if step.get("examples"):
                console.print("\n[dim]예시:[/dim]")
                for example in step["examples"]:
                    console.print(f"[dim]  • {example}[/dim]")
            
            # 사용자 입력 처리
            if step.get("input_type") == "text":
                user_input = console.input("\n[bold]입력: [/bold]")
                results[f"step_{i}"] = user_input
                
            elif step.get("input_type") == "select":
                console.print("\n[bold]선택하세요:[/bold]")
                for j, option in enumerate(step["options"], 1):
                    console.print(f"  {j}. {option}")
                
                choice = console.input("\n[bold]번호: [/bold]")
                try:
                    choice_idx = int(choice) - 1
                    results[f"step_{i}"] = step["options"][choice_idx]
                except (ValueError, IndexError):
                    results[f"step_{i}"] = step["options"][0]
                    
            elif step.get("action") == "input_namespace":
                namespace = console.input("\n[bold]네임스페이스 (선택사항): [/bold]")
                results["default_namespace"] = namespace if namespace else None
                
            else:
                console.input("\n[dim]계속하려면 Enter를 누르세요...[/dim]")
        
        return results
```

## 4. 접근성 및 국제화

### 4.1 다국어 지원

```python
# interfaces/ux/src/i18n.py
from typing import Dict, Any, Optional
import json
import os
from pathlib import Path

class I18nManager:
    """국제화 관리자"""
    
    def __init__(self, default_language: str = "ko"):
        self.default_language = default_language
        self.current_language = default_language
        self.translations = self._load_translations()
        
    def _load_translations(self) -> Dict[str, Dict[str, str]]:
        """번역 파일 로드"""
        
        translations_dir = Path(__file__).parent / "translations"
        translations = {}
        
        for lang_file in translations_dir.glob("*.json"):
            lang_code = lang_file.stem
            with open(lang_file, 'r', encoding='utf-8') as f:
                translations[lang_code] = json.load(f)
        
        return translations
    
    def t(self, key: str, **kwargs) -> str:
        """번역 함수"""
        
        # 현재 언어에서 번역 찾기
        translation = self._get_translation(key, self.current_language)
        
        # 찾지 못하면 기본 언어에서 찾기
        if not translation and self.current_language != self.default_language:
            translation = self._get_translation(key, self.default_language)
        
        # 여전히 찾지 못하면 키 반환
        if not translation:
            return key
        
        # 변수 치환
        if kwargs:
            try:
                translation = translation.format(**kwargs)
            except KeyError:
                pass
        
        return translation
    
    def _get_translation(self, key: str, language: str) -> Optional[str]:
        """특정 언어에서 번역 조회"""
        
        if language not in self.translations:
            return None
        
        # 중첩 키 지원 (예: "error.validation.required")
        keys = key.split('.')
        current = self.translations[language]
        
        try:
            for k in keys:
                current = current[k]
            return current
        except (KeyError, TypeError):
            return None
    
    def set_language(self, language: str):
        """언어 설정"""
        if language in self.translations:
            self.current_language = language
    
    def get_available_languages(self) -> List[str]:
        """사용 가능한 언어 목록"""
        return list(self.translations.keys())

# 번역 파일 예시
# translations/ko.json
KO_TRANSLATIONS = {
    "common": {
        "yes": "예",
        "no": "아니오",
        "cancel": "취소",
        "confirm": "확인",
        "loading": "로딩 중...",
        "error": "오류",
        "warning": "경고",
        "success": "성공"
    },
    "greetings": {
        "welcome": "K8s 운영 어시스턴트에 오신 것을 환영합니다!",
        "hello": "안녕하세요! 무엇을 도와드릴까요?",
        "goodbye": "안녕히 가세요!"
    },
    "commands": {
        "analyze": "분석",
        "optimize": "최적화", 
        "troubleshoot": "문제 해결",
        "scan": "스캔"
    },
    "errors": {
        "not_found": "리소스를 찾을 수 없습니다",
        "permission_denied": "권한이 없습니다",
        "timeout": "시간 초과",
        "invalid_input": "잘못된 입력입니다"
    },
    "help": {
        "getting_started": "시작하기",
        "commands_list": "명령어 목록",
        "examples": "예시",
        "troubleshooting": "문제 해결"
    }
}

# translations/en.json  
EN_TRANSLATIONS = {
    "common": {
        "yes": "Yes",
        "no": "No", 
        "cancel": "Cancel",
        "confirm": "Confirm",
        "loading": "Loading...",
        "error": "Error",
        "warning": "Warning",
        "success": "Success"
    },
    "greetings": {
        "welcome": "Welcome to K8s Operations Assistant!",
        "hello": "Hello! How can I help you?",
        "goodbye": "Goodbye!"
    },
    "commands": {
        "analyze": "Analyze",
        "optimize": "Optimize",
        "troubleshoot": "Troubleshoot", 
        "scan": "Scan"
    },
    "errors": {
        "not_found": "Resource not found",
        "permission_denied": "Permission denied",
        "timeout": "Timeout",
        "invalid_input": "Invalid input"
    },
    "help": {
        "getting_started": "Getting Started",
        "commands_list": "Commands List",
        "examples": "Examples",
        "troubleshooting": "Troubleshooting"
    }
}
```

### 4.2 접근성 기능

```python
# interfaces/ux/src/accessibility.py
from typing import Dict, List, Any, Optional
from rich.console import Console
from rich.text import Text
import re

class AccessibilityManager:
    """접근성 관리자"""
    
    def __init__(self, console: Console):
        self.console = console
        self.screen_reader_mode = False
        self.high_contrast_mode = False
        self.reduce_motion = False
        self.font_size = "normal"
    
    def enable_screen_reader_mode(self):
        """스크린 리더 모드 활성화"""
        self.screen_reader_mode = True
        self.console.print("[green]✅ Screen reader mode enabled[/green]")
    
    def format_for_screen_reader(self, content: str) -> str:
        """스크린 리더용 콘텐츠 포맷팅"""
        
        if not self.screen_reader_mode:
            return content
        
        # 이모지를 텍스트로 변환
        emoji_map = {
            "✅": "SUCCESS",
            "❌": "ERROR", 
            "⚠️": "WARNING",
            "🔍": "ANALYZING",
            "🚀": "PROCESSING",
            "💡": "TIP",
            "📊": "METRICS",
            "🔧": "TOOLS"
        }
        
        for emoji, text in emoji_map.items():
            content = content.replace(emoji, f"[{text}]")
        
        # 특수 문자 설명 추가
        content = re.sub(r'[•▶▲]', '[BULLET]', content)
        
        # 테이블 구조 설명
        if '|' in content and '---' in content:
            content = "[TABLE START]\n" + content + "\n[TABLE END]"
        
        return content
    
    def announce_navigation(self, section: str, subsection: str = None):
        """네비게이션 안내"""
        
        announcement = f"Now in {section}"
        if subsection:
            announcement += f", {subsection}"
        
        if self.screen_reader_mode:
            self.console.print(f"[dim][NAVIGATION] {announcement}[/dim]")
    
    def provide_keyboard_shortcuts(self) -> Dict[str, str]:
        """키보드 단축키 제공"""
        
        return {
            "Ctrl+C": "Cancel current operation",
            "Ctrl+D": "Exit application",
            "Tab": "Move to next interactive element",
            "Shift+Tab": "Move to previous interactive element",
            "Enter": "Confirm selection",
            "Esc": "Go back or cancel",
            "F1": "Show help",
            "Alt+H": "Show keyboard shortcuts"
        }
    
    def create_accessible_table(self, 
                              data: List[Dict[str, Any]],
                              title: str = None) -> str:
        """접근 가능한 테이블 생성"""
        
        if not data:
            return "No data available"
        
        output = []
        
        if title:
            output.append(f"[TABLE: {title}]")
        
        # 헤더
        headers = list(data[0].keys())
        output.append(f"Headers: {', '.join(headers)}")
        
        # 데이터 행
        for i, row in enumerate(data, 1):
            row_description = f"Row {i}: "
            row_items = []
            for header, value in row.items():
                row_items.append(f"{header} is {value}")
            output.append(row_description + ", ".join(row_items))
        
        return "\n".join(output)
    
    def provide_alternative_text(self, 
                                visual_element: str,
                                element_type: str) -> str:
        """시각적 요소의 대체 텍스트 제공"""
        
        alt_text_map = {
            "progress_bar": "Progress indicator showing completion status",
            "spinner": "Loading indicator",
            "chart": "Data visualization chart",
            "graph": "Graphical representation of data",
            "diagram": "System architecture diagram"
        }
        
        base_text = alt_text_map.get(element_type, "Visual element")
        
        # 구체적인 정보 추가
        if "%" in visual_element:
            percentage = re.search(r'(\d+)%', visual_element)
            if percentage:
                base_text += f" at {percentage.group(1)} percent completion"
        
        return f"[ALT TEXT: {base_text}]"

class ColorBlindAccessibility:
    """색맹 접근성 지원"""
    
    def __init__(self):
        self.color_alternatives = {
            "red": {"symbol": "❌", "pattern": "XXXX"},
            "green": {"symbol": "✅", "pattern": "████"},
            "yellow": {"symbol": "⚠️", "pattern": "////"},
            "blue": {"symbol": "ℹ️", "pattern": "----"}
        }
    
    def add_color_alternatives(self, text: str, use_symbols: bool = True) -> str:
        """색상 정보에 대체 표시 추가"""
        
        # 색상 키워드 감지 및 대체
        for color, alt in self.color_alternatives.items():
            pattern = rf'\[{color}\](.*?)\[/{color}\]'
            replacement = alt["symbol"] if use_symbols else alt["pattern"]
            text = re.sub(pattern, f'{replacement} \\1', text, flags=re.IGNORECASE)
        
        return text

class MotionAccessibility:
    """모션 접근성 지원"""
    
    def __init__(self):
        self.reduce_motion = False
    
    def set_reduce_motion(self, enabled: bool):
        """모션 감소 설정"""
        self.reduce_motion = enabled
    
    def get_animation_duration(self, default_duration: float) -> float:
        """애니메이션 지속 시간 조정"""
        if self.reduce_motion:
            return min(default_duration * 0.1, 0.1)  # 매우 짧게
        return default_duration
    
    def should_show_animation(self) -> bool:
        """애니메이션 표시 여부"""
        return not self.reduce_motion
```

## 5. 사용자 피드백 및 학습

### 5.1 사용자 만족도 측정

```python
# interfaces/ux/src/feedback.py
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import json

class FeedbackCollector:
    """사용자 피드백 수집기"""
    
    def __init__(self):
        self.feedback_storage = []
        self.satisfaction_metrics = {}
        
    async def collect_interaction_feedback(self, 
                                         query: str,
                                         response: str,
                                         user_id: str) -> Dict[str, Any]:
        """상호작용 피드백 수집"""
        
        feedback_request = {
            "query": query,
            "response_preview": response[:100] + "..." if len(response) > 100 else response,
            "timestamp": datetime.now().isoformat()
        }
        
        # 사용자에게 피드백 요청
        print("\n" + "="*50)
        print("🎯 Quick Feedback")
        print("="*50)
        print("How helpful was this response?")
        print("1. Very helpful")
        print("2. Somewhat helpful") 
        print("3. Not helpful")
        print("4. Skip")
        
        rating = input("Rating (1-4): ").strip()
        
        feedback_data = {
            "query": query,
            "response_length": len(response),
            "user_id": user_id,
            "rating": self._parse_rating(rating),
            "timestamp": datetime.now(),
            "follow_up_needed": False
        }
        
        # 추가 피드백 수집
        if rating in ["2", "3"]:
            improvement_suggestion = input("What could be improved? (optional): ").strip()
            if improvement_suggestion:
                feedback_data["improvement_suggestion"] = improvement_suggestion
                feedback_data["follow_up_needed"] = True
        
        # 피드백 저장
        await self._store_feedback(feedback_data)
        
        return feedback_data
    
    def _parse_rating(self, rating_input: str) -> Optional[int]:
        """평점 파싱"""
        try:
            rating = int(rating_input)
            return rating if 1 <= rating <= 4 else None
        except ValueError:
            return None
    
    async def analyze_satisfaction_trends(self, 
                                        days: int = 7) -> Dict[str, Any]:
        """만족도 트렌드 분석"""
        
        cutoff_date = datetime.now() - timedelta(days=days)
        
        recent_feedback = [
            f for f in self.feedback_storage 
            if f.get("timestamp", datetime.min) > cutoff_date and f.get("rating")
        ]
        
        if not recent_feedback:
            return {"error": "No feedback data available"}
        
        # 평균 만족도 계산
        ratings = [f["rating"] for f in recent_feedback if f["rating"] <= 3]
        avg_satisfaction = sum(ratings) / len(ratings) if ratings else 0
        
        # 카테고리별 분석
        category_satisfaction = {}
        for feedback in recent_feedback:
            category = self._categorize_query(feedback["query"])
            if category not in category_satisfaction:
                category_satisfaction[category] = []
            if feedback["rating"] <= 3:
                category_satisfaction[category].append(feedback["rating"])
        
        # 개선 제안 분석
        improvement_suggestions = [
            f["improvement_suggestion"] 
            for f in recent_feedback 
            if f.get("improvement_suggestion")
        ]
        
        return {
            "period_days": days,
            "total_feedback": len(recent_feedback),
            "average_satisfaction": avg_satisfaction,
            "satisfaction_distribution": self._calculate_distribution(ratings),
            "category_satisfaction": {
                cat: sum(ratings) / len(ratings) if ratings else 0
                for cat, ratings in category_satisfaction.items()
            },
            "improvement_suggestions": improvement_suggestions,
            "follow_up_needed": len([f for f in recent_feedback if f.get("follow_up_needed")])
        }
    
    def _categorize_query(self, query: str) -> str:
        """쿼리 카테고리 분류"""
        
        categories = {
            "troubleshooting": ["문제", "오류", "에러", "trouble", "error", "issue"],
            "analysis": ["분석", "상태", "확인", "analyze", "status", "check"],
            "optimization": ["최적화", "비용", "성능", "optimize", "cost", "performance"],
            "deployment": ["배포", "업데이트", "deploy", "update", "rollback"],
            "security": ["보안", "취약점", "스캔", "security", "vulnerability", "scan"]
        }
        
        query_lower = query.lower()
        
        for category, keywords in categories.items():
            if any(keyword in query_lower for keyword in keywords):
                return category
        
        return "general"
    
    def _calculate_distribution(self, ratings: List[int]) -> Dict[str, float]:
        """평점 분포 계산"""
        
        total = len(ratings)
        if total == 0:
            return {}
        
        distribution = {}
        for rating in [1, 2, 3]:
            count = ratings.count(rating)
            distribution[f"rating_{rating}"] = (count / total) * 100
        
        return distribution

class UserBehaviorAnalyzer:
    """사용자 행동 분석기"""
    
    def __init__(self):
        self.user_sessions = {}
        self.interaction_patterns = {}
    
    def track_user_session(self, user_id: str, action: str, context: Dict[str, Any]):
        """사용자 세션 추적"""
        
        if user_id not in self.user_sessions:
            self.user_sessions[user_id] = {
                "start_time": datetime.now(),
                "actions": [],
                "query_count": 0,
                "success_rate": 0
            }
        
        session = self.user_sessions[user_id]
        session["actions"].append({
            "action": action,
            "timestamp": datetime.now(),
            "context": context
        })
        
        if action == "query":
            session["query_count"] += 1
    
    def analyze_user_patterns(self, user_id: str) -> Dict[str, Any]:
        """사용자 패턴 분석"""
        
        if user_id not in self.user_sessions:
            return {"error": "No session data for user"}
        
        session = self.user_sessions[user_id]
        actions = session["actions"]
        
        # 사용 패턴 분석
        common_actions = {}
        for action in actions:
            action_type = action["action"]
            common_actions[action_type] = common_actions.get(action_type, 0) + 1
        
        # 시간대별 사용 패턴
        hourly_usage = {}
        for action in actions:
            hour = action["timestamp"].hour
            hourly_usage[hour] = hourly_usage.get(hour, 0) + 1
        
        # 효율성 메트릭
        avg_session_length = self._calculate_avg_session_length(actions)
        query_success_rate = self._calculate_success_rate(actions)
        
        return {
            "total_actions": len(actions),
            "common_actions": common_actions,
            "hourly_usage_pattern": hourly_usage,
            "avg_session_length_minutes": avg_session_length,
            "query_success_rate": query_success_rate,
            "recommendations": self._generate_user_recommendations(common_actions, hourly_usage)
        }
    
    def _calculate_avg_session_length(self, actions: List[Dict]) -> float:
        """평균 세션 길이 계산"""
        
        if len(actions) < 2:
            return 0
        
        start_time = actions[0]["timestamp"]
        end_time = actions[-1]["timestamp"]
        duration = (end_time - start_time).total_seconds() / 60  # 분 단위
        
        return round(duration, 2)
    
    def _calculate_success_rate(self, actions: List[Dict]) -> float:
        """쿼리 성공률 계산"""
        
        query_actions = [a for a in actions if a["action"] == "query"]
        if not query_actions:
            return 0
        
        successful_queries = len([
            a for a in query_actions 
            if a.get("context", {}).get("success", False)
        ])
        
        return (successful_queries / len(query_actions)) * 100
    
    def _generate_user_recommendations(self, 
                                     common_actions: Dict[str, int],
                                     hourly_usage: Dict[int, int]) -> List[str]:
        """사용자별 추천사항 생성"""
        
        recommendations = []
        
        # 자주 사용하는 기능 기반 추천
        if common_actions.get("troubleshooting", 0) > 5:
            recommendations.append(
                "문제 해결을 자주 하시네요. 예방적 모니터링 설정을 추천드립니다."
            )
        
        if common_actions.get("analysis", 0) > 10:
            recommendations.append(
                "분석을 자주 실행하시네요. 대시보드 설정을 고려해보세요."
            )
        
        # 사용 시간대 기반 추천
        peak_hour = max(hourly_usage.items(), key=lambda x: x[1])[0] if hourly_usage else 0
        
        if 22 <= peak_hour or peak_hour <= 6:
            recommendations.append(
                "야간/새벽 시간대 사용이 많으시네요. 알림 설정을 조정하시겠어요?"
            )
        
        return recommendations
```

---

## 다음 단계

사용자 경험 설계를 완료했습니다. interfaces 폴더의 모든 문서 세분화가 완료되었습니다.

**[development 폴더로 이동하여 개발 환경 구성 확인 →](../development/01-environment-setup.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: UX 디자이너, 프론트엔드 개발자, 접근성 전문가
- **필수 배경 지식**: UX 설계 원칙, 접근성 표준, 다국어 지원
- **예상 읽기 시간**: 16분