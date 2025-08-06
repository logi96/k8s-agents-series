"""CLI Interface Patterns for Agent-Based Automation.

K8s 지능형 운영 시스템에서 추출한 Rich 기반 CLI 패턴들을 범용적으로 사용할 수 있도록 구현한 모듈입니다.

원본: K8s 시스템의 Rich 기반 대화형 CLI
적용 가능: 모든 도메인의 CLI 기반 에이전트 시스템
"""

import asyncio
from abc import ABC, abstractmethod
from typing import Any

try:
    from rich.columns import Columns
    from rich.console import Console
    from rich.layout import Layout
    from rich.markdown import Markdown
    from rich.panel import Panel
    from rich.progress import (
        BarColumn,
        Progress,
        SpinnerColumn,
        TaskProgressColumn,
        TextColumn,
    )
    from rich.prompt import Confirm, Prompt
    from rich.syntax import Syntax
    from rich.table import Table
    from rich.tree import Tree

    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False
    Console = None

from ..core.execution_engine import ExecutionEngine
from ..core.orchestrator import AgentOrchestrator


class CLIInterface(ABC):
    """CLI 인터페이스 기본 클래스.

    다양한 CLI 구현체의 기본이 되는 추상 클래스입니다.
    Rich가 없는 환경에서도 동작하도록 설계되었습니다.
    """

    def __init__(
        self, orchestrator: AgentOrchestrator, execution_engine: ExecutionEngine
    ):
        self.orchestrator = orchestrator
        self.execution_engine = execution_engine
        self.console = Console() if RICH_AVAILABLE else None
        self.running = False

    @abstractmethod
    async def start(self):
        """CLI 인터페이스 시작."""
        pass

    @abstractmethod
    def display_result(self, result: dict[str, Any]):
        """결과 표시."""
        pass

    @abstractmethod
    def get_user_input(self, prompt: str = "Enter command") -> str:
        """사용자 입력 받기."""
        pass

    def stop(self):
        """CLI 인터페이스 중단."""
        self.running = False


class BasicCLI(CLIInterface):
    """기본 텍스트 기반 CLI (Rich 없이도 동작).

    Rich가 설치되지 않은 환경에서도 사용할 수 있는 기본 CLI입니다.
    """

    async def start(self):
        """기본 CLI 시작."""
        self.running = True
        print("=== Agent-Based Automation System ===")
        print("Type 'help' for commands, 'quit' to exit")
        print()

        while self.running:
            try:
                user_input = self.get_user_input("automation> ")

                if user_input.lower() in ["quit", "exit", "q"]:
                    self.running = False
                    print("Goodbye!")
                    break
                elif user_input.lower() == "help":
                    self._show_help()
                elif user_input.lower() == "status":
                    await self._show_status()
                elif user_input.lower() == "agents":
                    self._show_agents()
                elif user_input.startswith("execute "):
                    await self._execute_command(user_input[8:])
                elif user_input.strip():
                    await self._process_query(user_input)

            except KeyboardInterrupt:
                print("\nReceived interrupt signal. Type 'quit' to exit.")
            except Exception as e:
                print(f"Error: {str(e)}")

    def display_result(self, result: dict[str, Any]):
        """결과를 기본 텍스트로 표시."""
        print(f"\nStatus: {result.get('status', 'unknown')}")
        print(f"Query: {result.get('query', 'N/A')}")

        if result.get("involved_agents"):
            print(f"Agents: {', '.join(result['involved_agents'])}")

        if result.get("response"):
            print("\nResponse:")
            print(result["response"])

        if result.get("execution_result"):
            exec_result = result["execution_result"]
            print(f"\nExecution: {exec_result.get('status', 'unknown')}")
            if exec_result.get("progress"):
                print(f"Progress: {exec_result['progress']:.1f}%")

        print("-" * 50)

    def get_user_input(self, prompt: str = "Enter command") -> str:
        """표준 입력으로 사용자 입력 받기."""
        return input(f"{prompt}: ").strip()

    def _show_help(self):
        """도움말 표시."""
        help_text = """
Available Commands:
  help          - Show this help message
  status        - Show system status
  agents        - List available agents
  execute <cmd> - Execute command directly
  quit/exit/q   - Exit the application

Examples:
  데이터베이스 백업해줘
  서버 상태 확인
  execute backup_database.sh
        """
        print(help_text)

    async def _show_status(self):
        """시스템 상태 표시."""
        stats = self.orchestrator.get_orchestrator_stats()
        print("\nSystem Status:")
        print(f"  Total Requests: {stats['total_requests']}")
        print(f"  Success Rate: {stats['success_rate']:.1%}")
        print(f"  Registered Agents: {stats['registered_agents']}")

        active_plans = self.execution_engine.list_active_plans()
        print(f"  Active Executions: {len(active_plans)}")

        for plan in active_plans:
            print(f"    - {plan['name']} ({plan['progress']:.1f}%)")

    def _show_agents(self):
        """등록된 에이전트 목록 표시."""
        capabilities = self.orchestrator.list_capabilities()
        print("\nRegistered Agents:")
        for task_type, agents in capabilities.items():
            print(f"  {task_type}: {', '.join(agents)}")

    async def _execute_command(self, command: str):
        """명령어 직접 실행."""
        print(f"Executing: {command}")
        # 간단한 실행 계획 생성 및 실행
        from ..core.data_models import create_simple_plan

        plan = create_simple_plan("Direct Command", f"Execute: {command}", [command])
        result = await self.execution_engine.execute_plan(plan, auto_approve=True)

        print(f"Execution Status: {result['status']}")
        if result.get("error"):
            print(f"Error: {result['error']}")

    async def _process_query(self, query: str):
        """일반 쿼리 처리."""
        print(f"Processing: {query}")
        result = await self.orchestrator.process(query)
        self.display_result(result)


class RichCLI(CLIInterface):
    """Rich 기반 고급 CLI 인터페이스.

    Rich 라이브러리를 활용한 고급 시각적 CLI 인터페이스입니다.
    """

    def __init__(
        self, orchestrator: AgentOrchestrator, execution_engine: ExecutionEngine
    ):
        super().__init__(orchestrator, execution_engine)
        if not RICH_AVAILABLE:
            raise ImportError(
                "Rich library is required for RichCLI. Install with: pip install rich"
            )

    async def start(self):
        """Rich CLI 시작."""
        self.running = True
        self._show_welcome()

        while self.running:
            try:
                user_input = self.get_user_input()

                if user_input.lower() in ["quit", "exit", "q"]:
                    self.running = False
                    self.console.print("[bold green]Goodbye! 👋[/bold green]")
                    break
                elif user_input.lower() == "help":
                    self._show_help()
                elif user_input.lower() == "status":
                    await self._show_status()
                elif user_input.lower() == "agents":
                    self._show_agents()
                elif user_input.lower() == "clear":
                    self.console.clear()
                elif user_input.startswith("execute "):
                    await self._execute_command(user_input[8:])
                elif user_input.strip():
                    await self._process_query(user_input)

            except KeyboardInterrupt:
                self.console.print(
                    "\n[yellow]Received interrupt signal. Type 'quit' to exit.[/yellow]"
                )
            except Exception as e:
                self.console.print(f"[red]Error: {str(e)}[/red]")

    def _show_welcome(self):
        """환영 메시지 표시."""
        welcome_panel = Panel(
            "[bold blue]🤖 Agent-Based Automation System[/bold blue]\n\n"
            "Type [green]'help'[/green] for commands, [red]'quit'[/red] to exit\n"
            "Example: [italic]'데이터베이스 백업해줘'[/italic]",
            title="Welcome",
            border_style="blue",
        )
        self.console.print(welcome_panel)
        self.console.print()

    def display_result(self, result: dict[str, Any]):
        """Rich 포맷으로 결과 표시."""
        status = result.get("status", "unknown")
        status_color = (
            "green" if status == "success" else "red" if status == "error" else "yellow"
        )

        # 상태 패널
        status_panel = Panel(
            f"[bold {status_color}]Status: {status.upper()}[/bold {status_color}]\n"
            f"Query: [italic]{result.get('query', 'N/A')}[/italic]\n"
            f"Processing Time: {result.get('processing_time', 0):.2f}s",
            title="Execution Result",
            border_style=status_color,
        )
        self.console.print(status_panel)

        # 에이전트 정보
        if result.get("involved_agents"):
            agents_table = Table(title="Involved Agents")
            agents_table.add_column("Agent Name", style="cyan")
            agents_table.add_column("Task Type", style="magenta")

            for agent_name in result["involved_agents"]:
                # 에이전트 응답에서 task_type 찾기
                task_type = "general"
                for agent_resp in result.get("agent_responses", []):
                    if agent_resp.get("agent_name") == agent_name:
                        task_type = agent_resp.get("task_type", "general")
                        break
                agents_table.add_row(agent_name, task_type)

            self.console.print(agents_table)

        # 응답 내용
        if result.get("response"):
            response_panel = Panel(
                Markdown(result["response"]), title="Response", border_style="green"
            )
            self.console.print(response_panel)

        # 실행 결과
        if result.get("execution_result"):
            self._display_execution_result(result["execution_result"])

        self.console.print()

    def _display_execution_result(self, exec_result: dict[str, Any]):
        """실행 결과 상세 표시."""
        status = exec_result.get("status", "unknown")
        progress = exec_result.get("progress", 0)

        exec_table = Table(title="Execution Details")
        exec_table.add_column("Property", style="cyan")
        exec_table.add_column("Value", style="white")

        exec_table.add_row("Status", f"[bold]{status}[/bold]")
        exec_table.add_row("Progress", f"{progress:.1f}%")
        exec_table.add_row(
            "Completed Steps", str(exec_result.get("completed_steps", 0))
        )
        exec_table.add_row("Total Steps", str(exec_result.get("total_steps", 0)))

        if exec_result.get("error"):
            exec_table.add_row("Error", f"[red]{exec_result['error']}[/red]")

        self.console.print(exec_table)

    def get_user_input(self, prompt: str = "automation") -> str:
        """Rich prompt로 사용자 입력 받기."""
        return Prompt.ask(f"[bold blue]{prompt}[/bold blue]").strip()

    def _show_help(self):
        """Rich 포맷 도움말."""
        help_table = Table(title="Available Commands")
        help_table.add_column("Command", style="cyan", no_wrap=True)
        help_table.add_column("Description", style="white")
        help_table.add_column("Example", style="green")

        commands = [
            ("help", "Show this help message", "help"),
            ("status", "Show system status", "status"),
            ("agents", "List available agents", "agents"),
            ("execute <cmd>", "Execute command directly", "execute backup.sh"),
            ("clear", "Clear screen", "clear"),
            ("quit/exit/q", "Exit the application", "quit"),
            ("<query>", "Natural language query", "데이터베이스 백업해줘"),
        ]

        for cmd, desc, example in commands:
            help_table.add_row(cmd, desc, example)

        self.console.print(help_table)

    async def _show_status(self):
        """Rich 포맷 시스템 상태."""
        stats = self.orchestrator.get_orchestrator_stats()

        # 시스템 통계
        stats_table = Table(title="System Statistics")
        stats_table.add_column("Metric", style="cyan")
        stats_table.add_column("Value", style="white")

        stats_table.add_row("Total Requests", str(stats["total_requests"]))
        stats_table.add_row("Successful Requests", str(stats["successful_requests"]))
        stats_table.add_row("Success Rate", f"{stats['success_rate']:.1%}")
        stats_table.add_row("Registered Agents", str(stats["registered_agents"]))

        # 활성 실행 목록
        active_plans = self.execution_engine.list_active_plans()

        if active_plans:
            plans_table = Table(title="Active Executions")
            plans_table.add_column("Plan Name", style="cyan")
            plans_table.add_column("Status", style="yellow")
            plans_table.add_column("Progress", style="green")
            plans_table.add_column("Task Type", style="magenta")

            for plan in active_plans:
                plans_table.add_row(
                    plan["name"],
                    plan["status"],
                    f"{plan['progress']:.1f}%",
                    plan["task_type"],
                )

            columns = Columns([stats_table, plans_table])
            self.console.print(columns)
        else:
            self.console.print(stats_table)
            self.console.print("\n[yellow]No active executions[/yellow]")

    def _show_agents(self):
        """Rich 포맷 에이전트 목록."""
        capabilities = self.orchestrator.list_capabilities()
        agent_stats = self.orchestrator.get_orchestrator_stats()["agent_stats"]

        agents_table = Table(title="Registered Agents")
        agents_table.add_column("Agent Name", style="cyan")
        agents_table.add_column("Capabilities", style="magenta")
        agents_table.add_column("Requests", style="yellow")
        agents_table.add_column("Success Rate", style="green")

        # 에이전트별 통계 매핑
        agent_stat_map = {stat["name"]: stat for stat in agent_stats}

        # 에이전트 목록 구성
        agents_seen = set()
        for task_type, agents in capabilities.items():
            for agent_name in agents:
                if agent_name not in agents_seen:
                    agents_seen.add(agent_name)

                    # 해당 에이전트의 모든 capability 찾기
                    agent_capabilities = []
                    for cap_type, cap_agents in capabilities.items():
                        if agent_name in cap_agents:
                            agent_capabilities.append(cap_type)

                    # 통계 정보
                    stat = agent_stat_map.get(agent_name, {})
                    requests = stat.get("request_count", 0)
                    success_rate = stat.get("success_rate", 0)

                    agents_table.add_row(
                        agent_name,
                        ", ".join(agent_capabilities),
                        str(requests),
                        f"{success_rate:.1%}",
                    )

        self.console.print(agents_table)

    async def _execute_command(self, command: str):
        """Rich 진행률 표시와 함께 명령어 실행."""
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
        ) as progress:

            task = progress.add_task(f"Executing: {command}", total=100)

            try:
                from ..core.data_models import create_simple_plan

                plan = create_simple_plan(
                    "Direct Command", f"Execute: {command}", [command]
                )

                # 진행률 업데이트 시뮬레이션
                for i in range(0, 100, 10):
                    progress.update(task, completed=i)
                    await asyncio.sleep(0.1)

                result = await self.execution_engine.execute_plan(
                    plan, auto_approve=True
                )

                progress.update(task, completed=100)

                # 결과 표시
                status_color = "green" if result["status"] == "completed" else "red"
                self.console.print(
                    f"\n[{status_color}]Execution {result['status']}[/{status_color}]"
                )

                if result.get("error"):
                    self.console.print(f"[red]Error: {result['error']}[/red]")

            except Exception as e:
                progress.update(task, completed=100)
                self.console.print(f"[red]Execution failed: {str(e)}[/red]")

    async def _process_query(self, query: str):
        """Rich 스타일로 쿼리 처리."""
        with self.console.status(f"[bold green]Processing: {query}..."):
            result = await self.orchestrator.process(query)

        self.display_result(result)


class InteractiveCLI(RichCLI):
    """대화형 CLI 인터페이스.

    자동 완성, 명령 히스토리 등의 고급 기능을 제공하는 CLI입니다.
    """

    def __init__(
        self, orchestrator: AgentOrchestrator, execution_engine: ExecutionEngine
    ):
        super().__init__(orchestrator, execution_engine)
        self.command_history: list[str] = []
        self.favorites: list[str] = []

    def get_user_input(self, prompt: str = "automation") -> str:
        """향상된 사용자 입력 (히스토리 지원)."""
        user_input = Prompt.ask(f"[bold blue]{prompt}[/bold blue]").strip()

        if user_input and user_input not in self.command_history:
            self.command_history.append(user_input)
            # 히스토리 크기 제한
            if len(self.command_history) > 100:
                self.command_history = self.command_history[-100:]

        return user_input

    async def start(self):
        """대화형 모드로 시작."""
        self._show_interactive_welcome()
        await super().start()

    def _show_interactive_welcome(self):
        """대화형 모드 환영 메시지."""
        welcome_panel = Panel(
            "[bold blue]🚀 Interactive Agent Automation System[/bold blue]\n\n"
            "✨ Enhanced features:\n"
            "  • Command history\n"
            "  • Favorites\n"
            "  • Auto-suggestions\n\n"
            "Type [green]'help'[/green] for commands, [red]'quit'[/red] to exit",
            title="Interactive Mode",
            border_style="blue",
        )
        self.console.print(welcome_panel)
        self.console.print()


def create_cli_interface(
    interface_type: str = "basic",
    orchestrator: AgentOrchestrator = None,
    execution_engine: ExecutionEngine = None,
) -> CLIInterface:
    """CLI 인터페이스 팩토리 함수.

    Args:
        interface_type: "basic", "rich", "interactive" 중 선택
        orchestrator: 에이전트 오케스트레이터
        execution_engine: 실행 엔진

    Returns:
        선택된 타입의 CLI 인터페이스

    """
    if not orchestrator:
        orchestrator = AgentOrchestrator()

    if not execution_engine:
        execution_engine = ExecutionEngine()

    if interface_type == "basic":
        return BasicCLI(orchestrator, execution_engine)
    elif interface_type == "rich":
        if not RICH_AVAILABLE:
            print("Warning: Rich not available, falling back to basic CLI")
            return BasicCLI(orchestrator, execution_engine)
        return RichCLI(orchestrator, execution_engine)
    elif interface_type == "interactive":
        if not RICH_AVAILABLE:
            print("Warning: Rich not available, falling back to basic CLI")
            return BasicCLI(orchestrator, execution_engine)
        return InteractiveCLI(orchestrator, execution_engine)
    else:
        raise ValueError(f"Unknown interface type: {interface_type}")


# 사용 예제
async def main():
    """CLI 인터페이스 사용 예제."""
    # 에이전트 오케스트레이터와 실행 엔진 설정
    orchestrator = AgentOrchestrator()
    execution_engine = ExecutionEngine()

    # CLI 인터페이스 생성 (자동으로 가장 적합한 타입 선택)
    cli_type = "rich" if RICH_AVAILABLE else "basic"
    cli = create_cli_interface(cli_type, orchestrator, execution_engine)

    # CLI 시작
    await cli.start()


if __name__ == "__main__":
    asyncio.run(main())
