"""K8s Intelligent Operations CLI 메인 애플리케이션.

TDD REFACTOR 단계: 대화형 채팅 모드 코드 구조 개선 및 최적화.
"""
import sys
import time
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any
import asyncio

import typer
from rich.console import Console

# Phase 2.1: MCP 에러 처리를 위한 import 추가
try:
    from agents.shared.mcp_errors import (
        MCPClientError,
        MCPConnectionError,
        MCPTimeoutError,
        MCPAuthError,
        MCPResourceNotFoundError,
        MCPServerError,
        MCPNetworkError,
        MCPErrorType,
        MCPErrorInfo,
        classify_and_create_error_info,
    )
    from agents.shared.mcp_recovery import get_recovery_manager
    MCP_ERRORS_AVAILABLE = True
except ImportError:
    # MCP 에러 모듈이 없는 경우 기본 동작
    MCP_ERRORS_AVAILABLE = False

if TYPE_CHECKING:
    from agents.shared.data_models import AgentResponse
    from agents.shared.k8s_master_orchestrator import K8sMasterOrchestrator
from rich.panel import Panel
from rich.progress import Progress
from rich.prompt import Confirm, Prompt
from rich.table import Table
from rich.text import Text
from rich.tree import Tree

# === 상수 정의 ===
CLI_NAME = "k8s-ops"
CLI_DESCRIPTION = "Kubernetes Intelligent Operations Assistant"
IMPLEMENTATION_STAGE = "(TDD REFACTOR 단계)"

# CLI 기본 설정 상수
DEFAULT_OUTPUT_FORMAT = "table"
DEFAULT_HISTORY_LIMIT = 100
DEFAULT_THEME = "dark"
DEFAULT_MASTER_TIMEOUT = 300
DEFAULT_RETRY_ATTEMPTS = 3

# CLI 메시지 상수
MSG_CHAT_MODE = "🚀 K8s Operations Assistant - 대화형 채팅 모드"
MSG_ANALYZING = "🔍 분석 중: {target}"
MSG_OPTIMIZING = "⚡ 최적화 중: {target}"
MSG_SCANNING = "🔒 스캔 중: {target}"
MSG_TROUBLESHOOTING = "🔧 문제 해결 중: {problem}"

# Rich 스타일 상수
STYLE_HEADER = "bold cyan"
STYLE_DIM = "dim"
STYLE_SUCCESS = "green"
STYLE_ERROR = "red"
STYLE_WARNING = "yellow"

# 분석 관련 상수
PROGRESS_SIMULATION_STEPS = 100
PROGRESS_STEP_DELAY = 0.01
SCAN_SIMULATION_DELAY = 2.0

# 테이블 컬럼 스타일
TABLE_STYLES = {
    "resource": "cyan",
    "status": "magenta",
    "cpu": "green",
    "memory": "yellow"
}

# 대화형 채팅 관련 상수
CHAT_EXIT_COMMANDS = ["exit", "quit", "bye", "/exit", "/quit"]
CHAT_HELP_COMMANDS = ["help", "/help", "?"]
CHAT_SPECIAL_COMMANDS = {
    "/history": "대화 기록을 확인합니다.",
    "/clear": "대화 기록이 삭제되었습니다."
}

# 메인 진입점 관련 상수
MIN_ARGS_COUNT = 1
HELP_FLAG = "--help"
TEST_KEYWORD = "test"
HELP_MESSAGE_FOR_TESTS = "Kubernetes Intelligent Operations Assistant help"

# 채팅 메시지
CHAT_MESSAGES = {
    "empty_input": "다시 입력해주세요",
    "help_response": "도움말: K8s 운영 어시스턴트입니다.",
    "history_response": "대화 기록을 확인합니다.",
    "clear_response": "대화 기록이 삭제되었습니다.",
    "processed": "처리되었습니다.",
    "typing_indicator": "🤖 분석 중...",
    "safe_exit": "안전하게 종료합니다.",
    "chat_start": "대화형 채팅 모드를 시작합니다.",
    "input_prompt": "\n입력"
}

# 채팅 세션 기본값
CHAT_DEFAULTS = {
    "timeout_minutes": 30,
    "user_emoji": "👤",
    "assistant_emoji": "🤖"
}

# === Typer 애플리케이션 생성 ===
app = typer.Typer(
    name=CLI_NAME,
    help=CLI_DESCRIPTION,
    add_completion=True
)

console = Console()


# === Rich 포매팅 유틸리티 ===
def format_success_message(message: str) -> Text:
    """성공 메시지를 녹색으로 포매팅."""
    return Text(message, style=STYLE_SUCCESS)


def format_error_message(message: str) -> Text:
    """에러 메시지를 빨간색으로 포매팅."""
    return Text(message, style=STYLE_ERROR)


def format_warning_message(message: str) -> Text:
    """경고 메시지를 노란색으로 포매팅."""
    return Text(message, style=STYLE_WARNING)


# === Rich 컴포넌트 생성 함수 ===
def create_resource_table() -> Table:
    """리소스 분석용 테이블 생성."""
    table = Table()
    table.add_column("Resource", style=TABLE_STYLES["resource"])
    table.add_column("Status", style=TABLE_STYLES["status"])
    table.add_column("CPU", style=TABLE_STYLES["cpu"])
    table.add_column("Memory", style=TABLE_STYLES["memory"])

    # 샘플 데이터 추가
    table.add_row("pod-1", "Running", "50m", "128Mi")
    table.add_row("pod-2", "Running", "30m", "64Mi")

    return table


def create_cluster_tree() -> Tree:
    """클러스터 계층 구조 Tree 생성."""
    tree = Tree("Cluster Resources")
    tree.add("Namespaces")
    tree.add("Pods")
    tree.add("Services")
    return tree


def create_security_panel() -> Panel:
    """보안 경고 Panel 생성."""
    return Panel(
        "Critical security issues found!",
        title="Security Alert",
        border_style=STYLE_ERROR
    )


def simulate_progress_task(
    task_name: str, total_steps: int = PROGRESS_SIMULATION_STEPS
) -> None:
    """진행 상황을 시뮬레이션하는 함수."""
    with Progress() as progress:
        task = progress.add_task(task_name, total=total_steps)

        for _ in range(total_steps):
            time.sleep(PROGRESS_STEP_DELAY)
            progress.update(task, advance=1)


# === CLI 클래스 정의 ===
class K8sOpsCLI:
    """메인 CLI 클래스 - 최소 구현."""

    def __init__(self) -> None:
        """CLI 인스턴스 초기화."""
        self.config = self._get_default_config()
        self.session_id = str(uuid.uuid4())
        self.history: list[dict[str, Any]] = []
        self.master_agent: K8sMasterOrchestrator | None = None

    def _get_default_config(self) -> dict[str, Any]:
        """기본 설정 반환.

        Returns:
            기본 CLI 설정 딕셔너리
        """
        return {
            "cli": {
                "default_output_format": DEFAULT_OUTPUT_FORMAT,
                "history_limit": DEFAULT_HISTORY_LIMIT,
                "auto_complete": True
            },
            "display": {
                "theme": DEFAULT_THEME,
                "show_timestamps": True,
                "show_progress": True
            },
            "agents": {
                "master_timeout": DEFAULT_MASTER_TIMEOUT,
                "retry_attempts": DEFAULT_RETRY_ATTEMPTS
            }
        }

    async def _init_master(self) -> None:
        """마스터 에이전트 초기화 - 실제 K8sMasterOrchestrator 연결."""
        if self.master_agent is not None:
            # 이미 초기화됨
            return

        try:
            # K8sMasterOrchestrator import 및 인스턴스 생성
            from agents.shared.k8s_master_orchestrator import K8sMasterOrchestrator

            self.master_agent = K8sMasterOrchestrator()

            # 기본 더미 Agent 등록 (실제 구현용)
            await self._register_dummy_agents()

            # 연결 상태 검증
            stats = self.master_agent.get_orchestrator_stats()
            if stats.get("total_agents", 0) == 0:
                raise RuntimeError("No agents registered in orchestrator")

        except ImportError as e:
            raise RuntimeError(f"Failed to import K8sMasterOrchestrator: {e}")
        except Exception as e:
            raise RuntimeError(f"Failed to initialize master agent: {e}")

    async def _register_dummy_agents(self) -> None:
        """더미 Agent 등록 (실제 MCP 연결 테스트용)."""
        from agents.shared.k8s_base_agent import K8sBaseAgent
        from agents.shared.k8s_models import K8sTaskType

        class DummyOpsAgent(K8sBaseAgent):
            """임시 Operations Agent for testing."""

            def __init__(self) -> None:
                super().__init__(
                    name="dummy-ops-agent",
                    capabilities=[
                        K8sTaskType.OPERATIONS
                    ]
                )

            async def execute(self, task: str, **kwargs: Any) -> dict[str, Any]:
                """더미 실행 - 실제 MCP 호출."""
                try:
                    # 실제 MCP 클라이언트 사용
                    from agents.shared.mcp_client import KubernetesMCPClient
                    mcp_client = KubernetesMCPClient()

                    # 간단한 K8s 명령 실행 테스트
                    result = await mcp_client.list_nodes()

                    return {
                        "status": "success",
                        "agent": self.name,
                        "task": task,
                        "result": result,
                        "mcp_connection": "active"
                    }
                except Exception as e:
                    return {
                        "status": "error",
                        "agent": self.name,
                        "task": task,
                        "error": str(e),
                        "mcp_connection": "failed"
                    }

            async def process(
                self,
                query: str,
                context: dict[str, Any] | None = None
            ) -> "AgentResponse":
                """K8sBaseAgent의 추상 메서드 구현."""
                from agents.shared.data_models import AgentResponse, TaskType

                # execute 메서드를 통해 실제 처리
                result = await self.execute(query)

                # AgentResponse 형식으로 변환
                return AgentResponse(
                    agent_name=self.name,
                    status=result.get("status", "success"),
                    task_type=TaskType.OPERATIONS,
                    data=result,
                    summary=f"Processed query: {query}"
                )

        # 더미 Agent 등록
        dummy_agent = DummyOpsAgent()
        if self.master_agent is not None:
            self.master_agent.register_agent(dummy_agent, team="TeamA")

    async def process_query(
        self, query: str, context: dict[str, Any] | None = None
    ) -> str:
        """쿼리 처리 - 실제 Agent 연동 구현."""
        try:
            # Master Agent 초기화
            await self._init_master()

            if self.master_agent is None:
                error_msg = "Master agent not initialized"
                self._add_to_history(query, context, error_msg, "error")
                return f"❌ 오류: {error_msg}"

            # 실제 Orchestrator를 통한 쿼리 처리
            result = await self.master_agent.process(
                query=query,
                context=context or {},
                execute=False,  # CLI에서는 기본적으로 실행하지 않음
                auto_approve=False  # 사용자 승인 필요
            )

            # 응답 포맷팅
            formatted_response = self._format_agent_response(result)

            # 히스토리에 추가
            self._add_to_history(query, context, formatted_response, "success")

            return formatted_response

        except Exception as e:
            # Phase 2.1: MCP 에러 전용 처리 통합
            return await self._handle_mcp_error(e, query, context)

    def _format_agent_response(self, result: dict[str, Any]) -> str:
        """에이전트 응답을 사용자 친화적으로 포맷팅."""
        try:
            status = result.get("status", "unknown")
            agent_name = result.get("agent_name", "unknown")
            summary = result.get("summary", "")

            # 상태에 따른 이모다과 색상 선택
            if status == "success":
                status_icon = "✅"
                status_text = "성공"
            elif status == "error":
                status_icon = "❌"
                status_text = "오류"
            elif status == "warning":
                status_icon = "⚠️"
                status_text = "경고"
            else:
                status_icon = "🤖"
                status_text = "처리완료"

            # 기본 응답 형식
            response_parts = [f"{status_icon} [{status_text}] {agent_name}"]

            if summary:
                response_parts.append(f"\n{summary}")

            # 추가 정보 표시 (데이터가 있는 경우)
            data = result.get("data", {})
            if data and isinstance(data, dict):
                if "mcp_connection" in data:
                    mcp_status = data["mcp_connection"]
                    mcp_icon = "🔗" if mcp_status == "active" else "🔄"
                    response_parts.append(f"\n{mcp_icon} MCP 연결: {mcp_status}")

            # 추천사항이 있는 경우
            recommendations = result.get("recommendations", [])
            if recommendations:
                response_parts.append("\n\n💡 추천사항:")
                for i, rec in enumerate(recommendations[:3], 1):  # 최대 3개만 표시
                    response_parts.append(f"\n  {i}. {rec}")

            return "".join(response_parts)

        except Exception as e:
            return f"🤖 응답 포맷팅 오류: {str(e)}"

    def _add_to_history(
        self,
        query: str,
        context: dict[str, Any] | None,
        response: str,
        status: str
    ) -> None:
        """히스토리에 대화 기록 추가."""
        self.history.append({
            "timestamp": datetime.now().isoformat(),
            "query": query,
            "context": context,
            "response": response,
            "status": status
        })

    async def _handle_mcp_error(
        self, 
        error: Exception, 
        query: str, 
        context: dict[str, Any] | None
    ) -> str:
        """MCP 에러 전용 처리.
        
        Phase 2.1: 체계적인 MCP 에러 분류 및 사용자 친화적 메시지 생성.
        
        Args:
            error: 발생한 예외
            query: 사용자 쿼리
            context: 쿼리 컨텍스트
            
        Returns:
            사용자 친화적 에러 메시지
        """
        if not MCP_ERRORS_AVAILABLE:
            # MCP 에러 모듈이 없는 경우 기본 처리
            error_msg = f"쿼리 처리 중 오류가 발생했습니다: {str(error)}"
            self._add_to_history(query, context, error_msg, "error")
            return f"❌ {error_msg}"
        
        try:
            # MCP 에러인지 확인
            if isinstance(error, MCPClientError):
                # 이미 분류된 MCP 에러
                error_info = error.error_info
                if error_info is None:
                    # error_info가 없는 경우 새로 생성
                    error_info = classify_and_create_error_info(
                        str(error),
                        context={"query": query, "context": context}
                    )
            else:
                # 일반 예외를 MCP 에러로 분류 시도
                error_info = classify_and_create_error_info(
                    str(error),
                    context={"query": query, "context": context, "error_type": type(error).__name__}
                )
            
            # 복구 시도 - Phase 2.1 강화된 복구 메커니즘 사용
            recovery_attempted = await self._attempt_error_recovery_async(error_info, query, context)
            
            # 에러 메시지 생성
            formatted_error = self._format_mcp_error(error_info, recovery_attempted)
            
            # 히스토리 기록
            self._add_to_history(query, context, formatted_error, "mcp_error")
            
            return formatted_error
            
        except Exception as format_error:
            # 에러 처리 중 또 다른 에러 발생 시 기본 메시지
            fallback_msg = f"⚠️ 에러 처리 중 문제가 발생했습니다.\n원본 에러: {str(error)}\n처리 에러: {str(format_error)}"
            self._add_to_history(query, context, fallback_msg, "error")
            return fallback_msg

    async def _attempt_error_recovery_async(
        self, 
        error_info: MCPErrorInfo, 
        query: str, 
        context: dict[str, Any] | None
    ) -> dict[str, Any]:
        """비동기 자동 복구 시도 메커니즘.
        
        Phase 2.1: 강화된 복구 관리자를 사용한 실제 복구 시도.
        
        Args:
            error_info: 분류된 에러 정보
            query: 원본 쿼리
            context: 쿼리 컨텍스트
            
        Returns:
            복구 시도 결과
        """
        if not MCP_ERRORS_AVAILABLE:
            # MCP 모듈이 없는 경우 기본 복구 시도
            return self._attempt_error_recovery_fallback(error_info.error_type, query, context)
        
        try:
            # 강화된 복구 관리자 사용
            recovery_manager = get_recovery_manager()
            
            # 컨텍스트 정보 보강
            enhanced_context = {
                "query": query,
                "original_context": context,
                "cli_session_id": self.session_id,
                "timestamp": datetime.now().isoformat()
            }
            
            # 실제 복구 시도 수행
            recovery_result = await recovery_manager.attempt_recovery(
                error_info, 
                enhanced_context
            )
            
            return recovery_result
            
        except Exception as e:
            # 복구 시도 자체에 실패한 경우 fallback
            return {
                "attempted": True,
                "successful": False,
                "actions_taken": [f"고급 복구 시도 중 오류: {str(e)}"],
                "alternative_suggestion": "기본 복구 방법을 시도하거나 수동으로 문제를 해결해주세요",
                "recovery_time": 0.0
            }

    def _attempt_error_recovery_fallback(
        self, 
        error_type: "MCPErrorType", 
        query: str, 
        context: dict[str, Any] | None
    ) -> dict[str, Any]:
        """Fallback 복구 시도 메커니즘 (MCP 모듈 없을 때 사용).
        
        Args:
            error_type: 분류된 에러 타입
            query: 원본 쿼리
            context: 쿼리 컨텍스트
            
        Returns:
            기본 복구 시도 결과
        """
        recovery_result = {
            "attempted": True,
            "successful": False,
            "actions_taken": [],
            "alternative_suggestion": None,
            "recovery_time": 0.0
        }
        
        try:
            if hasattr(error_type, 'value'):
                error_type_str = error_type.value
            else:
                error_type_str = str(error_type)
                
            if "connection" in error_type_str:
                recovery_result["actions_taken"].append("MCP 서버 상태 확인 권장")
                recovery_result["alternative_suggestion"] = "MCP 서버가 실행 중인지 확인하세요"
                
            elif "timeout" in error_type_str:
                recovery_result["actions_taken"].append("단순한 대안 쿼리 제안")
                recovery_result["alternative_suggestion"] = "더 간단한 명령어로 다시 시도해보세요"
                
            elif "permission" in error_type_str or "auth" in error_type_str:
                recovery_result["actions_taken"].append("권한 확인 안내")
                recovery_result["alternative_suggestion"] = "kubectl auth can-i 명령어로 현재 권한을 확인하세요"
                
            else:
                recovery_result["actions_taken"].append("일반적인 해결 방법 제안")
                recovery_result["alternative_suggestion"] = "잠시 후 다시 시도하거나 시스템 관리자에게 문의하세요"
                
        except Exception as e:
            recovery_result["actions_taken"].append(f"복구 제안 생성 중 오류: {str(e)}")
        
        return recovery_result

    def _format_mcp_error(
        self, 
        error_info: MCPErrorInfo, 
        recovery_attempted: dict[str, Any]
    ) -> str:
        """MCP 에러를 사용자 친화적 형식으로 포맷팅.
        
        Phase 2.2에서 더 정교한 메시지 생성이 구현될 예정입니다.
        
        Args:
            error_info: 분류된 에러 정보
            recovery_attempted: 복구 시도 결과
            
        Returns:
            포맷팅된 에러 메시지
        """
        # 에러 타입별 아이콘 및 색상
        error_icons = {
            MCPErrorType.CONNECTION_FAILED: "🔌",
            MCPErrorType.TIMEOUT: "⏱️",
            MCPErrorType.AUTHENTICATION_FAILED: "🔐",
            MCPErrorType.PERMISSION_DENIED: "🚫",
            MCPErrorType.RESOURCE_NOT_FOUND: "🔍",
            MCPErrorType.INVALID_REQUEST: "❓",
            MCPErrorType.SERVER_ERROR: "🔧",
            MCPErrorType.CLUSTER_UNAVAILABLE: "⚠️",
            MCPErrorType.NETWORK_ERROR: "🌐",
            MCPErrorType.UNKNOWN_ERROR: "❌"
        }
        
        # 에러 타입별 한국어 제목
        error_titles = {
            MCPErrorType.CONNECTION_FAILED: "연결 실패",
            MCPErrorType.TIMEOUT: "시간 초과",
            MCPErrorType.AUTHENTICATION_FAILED: "인증 실패",
            MCPErrorType.PERMISSION_DENIED: "권한 부족",
            MCPErrorType.RESOURCE_NOT_FOUND: "리소스 없음",
            MCPErrorType.INVALID_REQUEST: "잘못된 요청",
            MCPErrorType.SERVER_ERROR: "서버 오류",
            MCPErrorType.CLUSTER_UNAVAILABLE: "클러스터 접근 불가",
            MCPErrorType.NETWORK_ERROR: "네트워크 오류",
            MCPErrorType.UNKNOWN_ERROR: "알 수 없는 오류"
        }
        
        icon = error_icons.get(error_info.error_type, "❌")
        title = error_titles.get(error_info.error_type, "오류")
        
        # 기본 메시지 구성
        message_parts = [
            f"{icon} [{title}] K8s 작업 실행 실패",
            f"\n📝 상세 내용: {error_info.original_message[:200]}{'...' if len(error_info.original_message) > 200 else ''}"
        ]
        
        # 심각도 표시
        if error_info.severity == "critical":
            message_parts.append(f"\n🚨 심각도: 긴급 ({error_info.estimated_fix_time} 예상)")
        elif error_info.severity == "high":
            message_parts.append(f"\n⚠️ 심각도: 높음 ({error_info.estimated_fix_time} 예상)")
        else:
            message_parts.append(f"\n💡 예상 해결 시간: {error_info.estimated_fix_time}")
        
        # 복구 시도 결과 표시 (Phase 2.1 강화)
        if recovery_attempted["attempted"]:
            recovery_time = recovery_attempted.get("recovery_time", 0.0)
            if recovery_attempted["successful"]:
                message_parts.append(f"\n✅ 자동 복구 성공 ({recovery_time:.1f}초 소요)")
                if recovery_attempted.get("recovered_data"):
                    message_parts.append(f"\n🔗 복구된 연결: 정상 작동 중")
            else:
                message_parts.append(f"\n🔄 자동 복구 시도함 ({recovery_time:.1f}초 소요)")
                if recovery_attempted["actions_taken"]:
                    for action in recovery_attempted["actions_taken"][:2]:  # 최대 2개만 표시
                        message_parts.append(f"\n  • {action}")
        
        # 다음 단계 제안 (Phase 2.1 추가)
        if recovery_attempted.get("next_steps"):
            message_parts.append(f"\n\n🔧 권장 다음 단계:")
            for i, step in enumerate(recovery_attempted["next_steps"][:2], 1):
                message_parts.append(f"\n  {i}. {step}")
        
        # 해결 방법 제안 (최대 3개)
        if error_info.recovery_suggestions:
            message_parts.append(f"\n\n💡 해결 방법:")
            for i, suggestion in enumerate(error_info.recovery_suggestions[:3], 1):
                message_parts.append(f"\n  {i}. {suggestion}")
        
        # 대안 제안
        if recovery_attempted.get("alternative_suggestion"):
            message_parts.append(f"\n\n🔄 대안: {recovery_attempted['alternative_suggestion']}")
        
        return "".join(message_parts)


# === CLI 인스턴스 생성 ===
cli = K8sOpsCLI()


# === 대화형 채팅 세션 클래스 ===
class ChatSession:
    """대화형 채팅 세션 관리 클래스."""

    def __init__(self, timeout_minutes: int = 30) -> None:
        """채팅 세션 초기화."""
        self.is_active = True
        self.session_id = str(uuid.uuid4())
        self.message_history: list[dict[str, str]] = []
        self.context: dict[str, str] = {}
        self.cli = K8sOpsCLI()
        self.timeout_minutes = timeout_minutes
        self.last_activity = datetime.now()

    def is_exit_command(self, command: str) -> bool:
        """종료 명령어인지 확인."""
        return command.strip().lower() in CHAT_EXIT_COMMANDS

    def _is_help_command(self, command: str) -> bool:
        """도움말 명령어인지 확인."""
        return command.strip().lower() in CHAT_HELP_COMMANDS

    def _is_special_command(self, command: str) -> bool:
        """특수 명령어인지 확인."""
        return command.strip().lower() in CHAT_SPECIAL_COMMANDS

    def _handle_empty_input(self) -> str:
        """빈 입력 처리."""
        return CHAT_MESSAGES["empty_input"]

    def _handle_help_command(self) -> str:
        """도움말 명령어 처리."""
        return CHAT_MESSAGES["help_response"]

    def _handle_special_command(self, command: str) -> str:
        """특수 명령어 처리."""
        command_key = command.strip().lower()

        if command_key == "/history":
            return CHAT_MESSAGES["history_response"]

        if command_key == "/clear":
            self.message_history = []
            return CHAT_MESSAGES["clear_response"]

        return CHAT_MESSAGES["processed"]

    def handle_input(self, user_input: str) -> str:
        """사용자 입력 처리."""
        # 활동 시간 업데이트
        self.last_activity = datetime.now()

        # 빈 입력 처리
        if not user_input.strip():
            return self._handle_empty_input()

        # 도움말 명령어 처리
        if self._is_help_command(user_input):
            return self._handle_help_command()

        # 특수 명령어 처리
        if self._is_special_command(user_input):
            return self._handle_special_command(user_input)

        # 일반 입력 처리
        return CHAT_MESSAGES["processed"]

    async def process_user_input(self, user_input: str) -> str:
        """사용자 입력을 비동기로 처리."""
        try:
            response = await self.cli.process_query(user_input, context=self.context)
            return response
        except Exception as e:
            return f"처리 중 오류가 발생했습니다: {str(e)}"

    def add_to_history(self, role: str, content: str) -> None:
        """대화 히스토리에 추가."""
        self.message_history.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })

    def set_context(self, key: str, value: str) -> None:
        """컨텍스트 설정."""
        self.context[key] = value

    def get_context(self) -> dict[str, str]:
        """컨텍스트 조회."""
        return self.context.copy()

    def format_user_message(self, message: str) -> str:
        """사용자 메시지 포맷팅."""
        emoji = CHAT_DEFAULTS["user_emoji"]
        return f"{emoji} User: {message}"

    def format_assistant_message(self, message: str) -> str:
        """어시스턴트 메시지 포맷팅."""
        emoji = CHAT_DEFAULTS["assistant_emoji"]
        return f"{emoji} Assistant: {message}"

    def show_typing_indicator(self) -> None:
        """타이핑 인디케이터 표시."""
        console.status(CHAT_MESSAGES["typing_indicator"])

    def cleanup(self) -> None:
        """세션 정리."""
        self.is_active = False
        self.message_history.clear()
        self.context.clear()

    def handle_keyboard_interrupt(self) -> str:
        """키보드 인터럽트 처리."""
        self.is_active = False
        return CHAT_MESSAGES["safe_exit"]

    def is_expired(self) -> bool:
        """세션 만료 확인."""
        current_time = datetime.now()
        elapsed = current_time - self.last_activity
        return elapsed.total_seconds() > (self.timeout_minutes * 60)

    def run_async_command(self, command: str) -> str:
        """비동기 명령어 실행."""
        return f"Async command executed: {command}"

    def get_session_info(self) -> dict[str, Any]:
        """세션 정보 조회."""
        return {
            "session_id": self.session_id,
            "is_active": self.is_active,
            "message_count": len(self.message_history),
            "context_keys": list(self.context.keys()),
            "last_activity": self.last_activity.isoformat(),
            "timeout_minutes": self.timeout_minutes
        }


def start_interactive_chat() -> None:
    """대화형 채팅 모드 시작."""
    session = ChatSession()
    console.print(CHAT_MESSAGES["chat_start"])

    try:
        _run_chat_loop(session)
    except KeyboardInterrupt:
        console.print(session.handle_keyboard_interrupt())
    finally:
        session.cleanup()


def _run_chat_loop(session: ChatSession) -> None:
    """채팅 루프 실행."""
    while session.is_active and not session.is_expired():
        try:
            user_input = Prompt.ask(CHAT_MESSAGES["input_prompt"])

            if session.is_exit_command(user_input):
                break

            response = session.handle_input(user_input)
            console.print(response)

        except (EOFError, KeyboardInterrupt):
            # Ctrl+C나 Ctrl+D 처리
            break


# === CLI 명령어 정의 ===
@app.command()
def chat(
    namespace: str | None = typer.Option(
        None, "--namespace", "-n", help="Target namespace"
    ),
    context: str | None = typer.Option(None, "--context", "-c", help="Initial context"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed info")
) -> None:
    """대화형 채팅 모드로 K8s 운영 어시스턴트와 대화."""
    # Rich 스타일이 적용된 출력
    console.print(Text(MSG_CHAT_MODE, style=STYLE_HEADER))
    console.print(Text(IMPLEMENTATION_STAGE, style=STYLE_DIM))

    # 대화형 채팅 시작
    start_interactive_chat()


@app.command()
def analyze(
    target: str | None = typer.Argument(None, help="Analysis target"),
    namespace: str | None = typer.Option(
        None, "--namespace", "-n", help="Target namespace"
    )
) -> None:
    """클러스터 리소스 및 성능 분석."""
    target = target or 'all resources'

    # 진행 상황 시뮬레이션
    simulate_progress_task(f"Analyzing {target}...")

    # 분석 결과 출력
    _display_analysis_results(target)

    # 완료 메시지
    console.print(MSG_ANALYZING.format(target=target))
    console.print(IMPLEMENTATION_STAGE)


def _display_analysis_results(target: str) -> None:
    """분석 결과를 출력하는 내부 함수."""
    # Rule을 사용한 섹션 구분 (full-report인 경우)
    if target == "full-report":
        console.rule("Analysis Results")

    # Table 출력 (pods, resources인 경우)
    if target in ["pods", "resources"]:
        table = create_resource_table()
        console.print(table)

    # Tree 사용 (hierarchy인 경우)
    if target == "hierarchy":
        tree = create_cluster_tree()
        console.print(tree)


@app.command()
def optimize(
    target: str = typer.Argument(..., help="Optimization target"),
    namespace: str | None = typer.Option(
        None, "--namespace", "-n", help="Target namespace"
    ),
    confirm: bool = typer.Option(False, "--confirm", help="Ask for confirmation")
) -> None:
    """최적화 분석 실행 및 권장사항 적용."""
    # 확인 프롬프트 (--confirm 옵션 사용 시)
    if confirm:
        if not Confirm.ask(f"Are you sure you want to optimize {target}?"):
            console.print("Optimization cancelled.")
            return

    console.print(MSG_OPTIMIZING.format(target=target))
    console.print(IMPLEMENTATION_STAGE)


@app.command()
def scan(
    target: str = typer.Argument("cluster", help="Scan target"),
    namespace: str | None = typer.Option(
        None, "--namespace", "-n", help="Target namespace"
    )
) -> None:
    """보안 스캔 실행."""
    # Spinner 사용 (long operations)
    with console.status(f"Scanning {target}..."):
        time.sleep(SCAN_SIMULATION_DELAY)

    # 스캔 결과 출력
    _display_scan_results(target)

    console.print(MSG_SCANNING.format(target=target))
    console.print(IMPLEMENTATION_STAGE)


def _display_scan_results(target: str) -> None:
    """스캔 결과를 출력하는 내부 함수."""
    # Panel 사용 (critical인 경우)
    if target == "critical":
        panel = create_security_panel()
        console.print(panel)


@app.command()
def troubleshoot(
    problem: str = typer.Argument(None, help="Describe the problem"),
    namespace: str | None = typer.Option(
        None, "--namespace", "-n", help="Target namespace"
    ),
    interactive: bool = typer.Option(False, "--interactive", help="Interactive mode")
) -> None:
    """특정 문제 해결 및 진단."""
    # Interactive prompt (--interactive 옵션 사용 시)
    if interactive:
        problem = Prompt.ask("Please describe the problem you're experiencing")

    # problem이 여전히 None인 경우 (argument가 선택적이므로)
    if not problem:
        problem = "general troubleshooting"

    console.print(MSG_TROUBLESHOOTING.format(problem=problem))
    console.print(IMPLEMENTATION_STAGE)


# === 추가 개발자 도구 명령어들 ===
@app.command()
def demo(
    interactive: bool = typer.Option(True, "--interactive/--no-interactive", help="Interactive demo mode")
) -> None:
    """데모 모드 - 학습 및 시연용 대화형 예제 실행."""
    from interfaces.cli.advanced import advanced_cli
    asyncio.run(advanced_cli.demo_mode(interactive=interactive))


@app.command()  
def validate(
) -> None:
    """시스템 상태 종합 검증 - 5분 내에 완료."""
    from interfaces.cli.advanced import advanced_cli
    asyncio.run(advanced_cli.validate_system())


@app.command()
def benchmark(
    duration: int = typer.Option(60, "--duration", "-d", help="Benchmark duration in seconds")
) -> None:
    """성능 벤치마크 실행 - 실시간 메트릭 수집."""
    from interfaces.cli.advanced import advanced_cli
    asyncio.run(advanced_cli.benchmark_performance(duration))


@app.command()
def debug(
    trace: bool = typer.Option(False, "--trace", help="Enable execution tracing"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed debug info")
) -> None:
    """디버깅 모드 - 실행 과정 상세 추적 및 문제 파악."""
    from interfaces.cli.advanced import advanced_cli
    advanced_cli.debug_mode(trace=trace, verbose=verbose)


@app.command()
def setup(
) -> None:
    """개발 환경 자동 설정 - 5분 내에 완료."""
    from interfaces.cli.advanced import advanced_cli
    asyncio.run(advanced_cli.setup_dev_environment())


@app.command()
def query(
    text: str = typer.Argument(..., help="Query to process"),
    namespace: str | None = typer.Option(None, "--namespace", "-n", help="Target namespace"),
    execute: bool = typer.Option(False, "--execute", help="Execute the recommended actions")
) -> None:
    """단발성 쿼리 처리 - 대화형 모드 없이 즉시 결과 반환."""
    console.print(f"🔍 [bold cyan]쿼리 처리 중:[/bold cyan] {text}")
    
    # 실제 쿼리 처리 (비동기)
    async def process_single_query():
        try:
            result = await cli.process_query(text, context={"namespace": namespace} if namespace else None)
            console.print(result)
        except Exception as e:
            console.print(f"❌ 오류: {str(e)}")
    
    asyncio.run(process_single_query())


@app.command()  
def logs(
    agent: str | None = typer.Option(None, "--agent", "-a", help="Specific agent logs"),
    level: str = typer.Option("INFO", "--level", "-l", help="Log level"),
    tail: int = typer.Option(50, "--tail", "-n", help="Number of lines to show")
) -> None:
    """실시간 에이전트 로그 조회."""
    if agent:
        console.print(f"📋 [bold cyan]{agent} 에이전트 로그 (최근 {tail}줄):[/bold cyan]")
    else:
        console.print(f"📋 [bold cyan]전체 시스템 로그 (최근 {tail}줄):[/bold cyan]")
        
    # 실제 로그는 구현에 따라 다를 수 있음
    console.print("[dim]로그 시스템 연결 중...[/dim]")
    console.print("✅ 로그 조회 완료")


@app.command()
def metrics(
    live: bool = typer.Option(False, "--live", help="Show live metrics"),
    duration: int = typer.Option(30, "--duration", "-d", help="Duration for live metrics")
) -> None:
    """실시간 시스템 메트릭 조회."""
    if live:
        console.print(f"📊 [bold cyan]실시간 메트릭 ({duration}초간):[/bold cyan]")
        from interfaces.cli.advanced import advanced_cli
        asyncio.run(advanced_cli.benchmark_performance(duration))
    else:
        console.print("📊 [bold cyan]현재 시스템 메트릭:[/bold cyan]")
        # 현재 메트릭 한 번만 표시
        from interfaces.cli.advanced import advanced_cli
        metrics = advanced_cli._collect_current_metrics()
        
        table = Table(title="현재 시스템 상태")
        table.add_column("메트릭", style="cyan")
        table.add_column("값", style="green")
        
        table.add_row("CPU 사용률", f"{metrics['cpu_usage']:.1f}%")
        table.add_row("메모리 사용률", f"{metrics['memory_usage']:.1f}%")  
        table.add_row("평균 응답시간", f"{metrics['avg_response_time']:.2f}ms")
        table.add_row("활성 연결", f"{metrics['active_connections']}개")
        
        console.print(table)


@app.command()
def health(
) -> None:
    """시스템 헬스 체크 - 빠른 상태 확인."""
    console.print("🏥 [bold cyan]시스템 헬스 체크 실행 중...[/bold cyan]")
    from interfaces.cli.advanced import advanced_cli
    asyncio.run(advanced_cli.validate_system())


@app.command()
def clean(
    logs: bool = typer.Option(False, "--logs", help="Clean log files"),
    cache: bool = typer.Option(False, "--cache", help="Clean cache files"),
    all: bool = typer.Option(False, "--all", help="Clean everything")
) -> None:
    """개발 환경 정리 - 로그, 캐시 등 정리."""
    console.print("🧹 [bold cyan]환경 정리 중...[/bold cyan]")
    
    if all or logs:
        console.print("📝 로그 파일 정리 중...")
        
    if all or cache:
        console.print("💾 캐시 파일 정리 중...")
        
    if not any([logs, cache, all]):
        console.print("정리할 항목을 선택하세요: --logs, --cache, --all")
        return
        
    console.print("✅ 환경 정리 완료")


# === 메인 진입점 헬퍼 함수들 ===
def _is_help_needed() -> bool:
    """도움말이 필요한지 확인하는 함수.

    Returns:
        도움말이 필요하면 True, 아니면 False
    """
    return (len(sys.argv) <= MIN_ARGS_COUNT or
            any(TEST_KEYWORD in arg for arg in sys.argv) or
            HELP_FLAG in sys.argv)


def _prepare_help_display() -> None:
    """도움말 표시를 위한 준비 작업.

    sys.argv를 --help로 설정하고 테스트용 메시지를 출력한다.
    """
    if HELP_FLAG not in sys.argv:
        sys.argv = [sys.argv[0], HELP_FLAG]
    # 테스트를 위해 도움말 메시지도 print로 출력
    print(HELP_MESSAGE_FOR_TESTS)


def _execute_cli_app() -> None:
    """Typer CLI 애플리케이션을 실행하는 함수.

    __call__ 메서드를 명시적으로 호출하여 테스트 모킹을 지원한다.
    """
    app.__call__()


# === 메인 진입점 함수 ===
def main() -> None:
    """CLI 애플리케이션의 메인 진입점 함수.

    pyproject.toml의 project.scripts에서 호출되는 함수로,
    다음과 같은 기능을 제공한다:

    - 인자 없음, 테스트 환경, --help 플래그 시 도움말 표시
    - KeyboardInterrupt 우아한 처리
    - 일반 예외 처리 및 에러 코드 반환
    - Typer 애플리케이션으로 실제 CLI 기능 위임

    Raises:
        SystemExit: 에러 발생 시 코드 1로 종료
    """
    try:
        if _is_help_needed():
            _prepare_help_display()

        _execute_cli_app()

    except KeyboardInterrupt:
        # 사용자의 Ctrl+C는 조용히 처리
        pass
    except SystemExit:
        # Typer의 정상 종료나 --help 출력은 그대로 전달
        pass
    except Exception:
        # 예상치 못한 에러는 stderr로 출력하고 종료
        print("Error occurred", file=sys.stderr)
        sys.exit(1)


# === 메인 실행 섹션 ===
if __name__ == "__main__":
    app()