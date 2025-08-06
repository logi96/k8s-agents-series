# K8s 지능형 운영 시스템 - CLI 인터페이스 구현

> **K8s 지능형 운영 시스템** - Rich CLI 인터페이스 및 대화형 명령줄 도구  
> 자연어 처리와 구조화된 명령을 결합한 직관적인 CLI 경험

## 📖 문서 네비게이션

- **[CLI 구현](01-cli-implementation.md)** ← 현재 문서
- [API 설계](02-api-design.md)
- [사용자 경험](03-user-experience.md)

---

## 1. CLI 아키텍처 개요

### 1.1 핵심 설계 원칙

```yaml
CLI 설계 철학:

1. 자연어 우선 (Natural Language First):
   - "왜 서비스가 느려?" → 성능 분석 실행
   - "이번 달 비용은 얼마야?" → 비용 분석 실행
   - "배포 롤백해줘" → 롤백 프로세스 실행

2. 구조화된 명령 지원:
   - k8s-ops analyze --namespace production
   - k8s-ops optimize cost --apply
   - k8s-ops scan --target nginx:latest

3. 컨텍스트 인식:
   - 이전 대화 기억
   - 현재 클러스터 상태 인식
   - 사용자 권한 고려

4. 즉시 피드백:
   - 실시간 프로그레스 표시
   - 시각적 결과 포맷팅
   - 색상 코딩된 상태 표시
```

### 1.2 CLI 구조

```python
# interfaces/cli/src/main.py - 메인 CLI 구조
import typer
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich.markdown import Markdown
import asyncio
from typing import Optional
from datetime import datetime
import json

app = typer.Typer(
    name="k8s-ops",
    help="Kubernetes Intelligent Operations Assistant",
    add_completion=True,
    context_settings={"help_option_names": ["-h", "--help"]}
)
console = Console()

class K8sOpsCLI:
    """메인 CLI 클래스"""
    
    def __init__(self):
        self.master_agent = None
        self.history = []
        self.config = self._load_config()
        self.session_id = self._generate_session_id()
        
    async def _init_master(self):
        """마스터 에이전트 초기화"""
        if not self.master_agent:
            from k8s_ops.agents.master import MasterOrchestrator
            self.master_agent = MasterOrchestrator(
                session_id=self.session_id,
                config=self.config
            )
            console.print("[green]✓[/green] Master agent initialized")
            
    async def process_query(self, query: str, context: Dict = None) -> str:
        """자연어 쿼리 처리"""
        await self._init_master()
        
        # 히스토리에 추가
        self.history.append({
            "timestamp": datetime.now().isoformat(),
            "query": query,
            "context": context,
            "response": None
        })
        
        try:
            response = await self.master_agent.process(query, context)
            self.history[-1]["response"] = response
            self.history[-1]["status"] = "success"
            
            return response
            
        except Exception as e:
            error_response = f"Error processing query: {str(e)}"
            self.history[-1]["response"] = error_response
            self.history[-1]["status"] = "error"
            raise

    def _load_config(self) -> Dict:
        """CLI 설정 로드"""
        config_path = Path.home() / ".k8s-ops" / "config.yaml"
        if config_path.exists():
            with open(config_path) as f:
                return yaml.safe_load(f)
        return self._get_default_config()

    def _get_default_config(self) -> Dict:
        """기본 설정 반환"""
        return {
            "cli": {
                "default_namespace": None,
                "default_output_format": "table",
                "history_limit": 100,
                "auto_complete": True
            },
            "display": {
                "theme": "dark",
                "show_timestamps": True,
                "show_progress": True,
                "rich_formatting": True
            },
            "agents": {
                "master_timeout": 300,
                "retry_attempts": 3
            },
            "logging": {
                "level": "INFO",
                "file": str(Path.home() / ".k8s-ops" / "cli.log")
            }
        }

cli = K8sOpsCLI()
```

## 2. 대화형 채팅 모드

### 2.1 채팅 인터페이스 구현

```python
@app.command()
def chat(
    namespace: Optional[str] = typer.Option(
        None, "--namespace", "-n", 
        help="Set default namespace for this session"
    ),
    context: Optional[str] = typer.Option(
        None, "--context", "-c",
        help="Initial context for the conversation"
    ),
    verbose: bool = typer.Option(
        False, "--verbose", "-v",
        help="Show detailed processing information"
    )
):
    """대화형 채팅 모드로 K8s 운영 어시스턴트와 대화"""
    
    # 세션 초기화
    if namespace:
        cli.config["cli"]["default_namespace"] = namespace
    
    # 환영 메시지
    console.print(Panel.fit(
        "[bold blue]🚀 Kubernetes Intelligent Operations Assistant[/bold blue]\n\n"
        "[dim]Natural Language Commands:[/dim]\n"
        "• '서비스가 느려졌어' → Performance analysis\n"
        "• '비용을 줄이고 싶어' → Cost optimization\n"
        "• '보안 스캔해줘' → Security analysis\n\n"
        "[dim]System Commands:[/dim]\n"
        "• 'help' - Show available commands\n"
        "• 'history' - Show conversation history\n"
        "• 'status' - Show system status\n"
        "• 'exit' - Quit the application",
        border_style="blue",
        title="🎯 K8s Operations Assistant"
    ))
    
    # 초기 컨텍스트 설정
    session_context = {
        "namespace": namespace,
        "initial_context": context,
        "verbose": verbose,
        "conversation_start": datetime.now().isoformat()
    }
    
    # 대화 루프
    conversation_count = 0
    
    while True:
        try:
            # 프롬프트 표시
            prompt_style = "[bold green]You:[/bold green] "
            if namespace:
                prompt_style = f"[bold green]You[/bold green][dim]@{namespace}[/dim][bold green]:[/bold green] "
            
            query = console.input(f"\n{prompt_style}")
            
            # 종료 명령 처리
            if query.lower() in ['exit', 'quit', 'q', 'bye']:
                farewell_message = generate_farewell_message(conversation_count)
                console.print(f"[yellow]{farewell_message}[/yellow]")
                break
                
            # 시스템 명령 처리
            if query.lower() == 'help':
                show_interactive_help()
                continue
                
            if query.lower() == 'history':
                show_conversation_history()
                continue
                
            if query.lower() == 'status':
                await show_system_status()
                continue
                
            if query.lower() == 'clear':
                console.clear()
                continue
                
            if query.lower().startswith('context'):
                update_session_context(query, session_context)
                continue
            
            # 빈 입력 처리
            if not query.strip():
                console.print("[dim]Please enter a command or question[/dim]")
                continue
                
            # 쿼리 처리
            conversation_count += 1
            await process_interactive_query(query, session_context, verbose)
            
        except KeyboardInterrupt:
            console.print("\n[yellow]💡 Use 'exit' to quit gracefully[/yellow]")
        except Exception as e:
            console.print(f"[red]❌ Error: {str(e)}[/red]")
            if verbose:
                console.print_exception()

async def process_interactive_query(query: str, context: Dict, verbose: bool):
    """대화형 쿼리 처리"""
    
    # 처리 시작 시간
    start_time = time.time()
    
    # 진행 상황 표시
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True
    ) as progress:
        
        thinking_task = progress.add_task("🤔 Thinking...", total=None)
        
        try:
            # 쿼리 전처리
            preprocessed_query = preprocess_query(query, context)
            if verbose:
                console.print(f"[dim]Preprocessed: {preprocessed_query}[/dim]")
            
            progress.update(thinking_task, description="🔍 Analyzing request...")
            
            # 마스터 에이전트 처리
            response = await cli.process_query(preprocessed_query, context)
            
            progress.update(thinking_task, description="✅ Processing complete")
            
        except Exception as e:
            progress.update(thinking_task, description="❌ Processing failed")
            raise
    
    # 처리 시간 계산
    processing_time = time.time() - start_time
    
    # 응답 출력
    console.print(f"\n[bold blue]🤖 Assistant:[/bold blue]")
    
    # Rich 포맷팅된 응답 패널
    response_panel = Panel(
        Markdown(response),
        border_style="blue",
        padding=(1, 2),
        title=f"Response ({processing_time:.1f}s)" if verbose else None
    )
    
    console.print(response_panel)
    
    # 후속 질문 제안
    suggest_follow_up_questions(query, response)

def preprocess_query(query: str, context: Dict) -> str:
    """쿼리 전처리 및 컨텍스트 추가"""
    
    # 네임스페이스 컨텍스트 추가
    if context.get("namespace") and "namespace" not in query.lower():
        query += f" in namespace {context['namespace']}"
    
    # 한국어 자연어 처리
    korean_patterns = {
        "느려": "performance issues",
        "비용": "cost analysis", 
        "돈": "cost analysis",
        "보안": "security scan",
        "배포": "deployment",
        "롤백": "rollback",
        "스케일": "scaling",
        "Pod": "pods",
        "서비스": "services"
    }
    
    for ko, en in korean_patterns.items():
        if ko in query:
            query = f"{query} (translate: {en})"
            break
    
    return query

def suggest_follow_up_questions(original_query: str, response: str):
    """후속 질문 제안"""
    
    # 응답 내용 기반 제안
    suggestions = []
    
    if "performance" in response.lower():
        suggestions.extend([
            "Show me detailed performance metrics",
            "What's causing the performance issue?",
            "How can I optimize this further?"
        ])
    
    if "cost" in response.lower():
        suggestions.extend([
            "Apply the cost optimization recommendations",
            "Show me cost trends over time",
            "What's the biggest cost driver?"
        ])
    
    if "security" in response.lower():
        suggestions.extend([
            "Fix the critical security issues",
            "Show me security compliance status", 
            "Scan all images in the cluster"
        ])
    
    if suggestions:
        console.print("\n[dim]💡 You might also want to ask:[/dim]")
        for i, suggestion in enumerate(suggestions[:3], 1):
            console.print(f"[dim]  {i}. {suggestion}[/dim]")
```

### 2.2 시스템 명령 구현

```python
def show_interactive_help():
    """대화형 도움말 표시"""
    
    help_content = """
# 🎯 K8s Operations Assistant - Interactive Help

## 🗣️ Natural Language Commands
Just talk to me naturally! I understand Korean and English:

### Performance & Troubleshooting
- "서비스가 느려졌어" / "My service is slow"
- "왜 Pod가 재시작돼?" / "Why are pods restarting?"
- "메모리 사용량이 높아" / "High memory usage"
- "CPU 사용률을 보여줘" / "Show CPU usage"

### Cost & Resource Management  
- "이번 달 비용은 얼마야?" / "What's this month's cost?"
- "비용을 줄이고 싶어" / "I want to reduce costs"
- "유휴 리소스를 찾아줘" / "Find idle resources"
- "리소스를 최적화해줘" / "Optimize resources"

### Security & Compliance
- "보안 스캔해줘" / "Run security scan"
- "취약점을 찾아줘" / "Find vulnerabilities"  
- "컴플라이언스 체크" / "Check compliance"
- "네트워크 정책 검토" / "Review network policies"

### Deployment & Operations
- "새 버전 배포해줘" / "Deploy new version"
- "롤백해줘" / "Rollback deployment"
- "스케일 업해줘" / "Scale up"
- "설정을 업데이트해줘" / "Update configuration"

## ⚡ System Commands
- **help** - Show this help message
- **history** - Show conversation history
- **status** - Show system and cluster status
- **context <namespace>** - Change default namespace
- **clear** - Clear the screen
- **exit** - Quit the application

## 🔧 Command Line Options
When starting chat mode:
- `-n, --namespace` - Set default namespace
- `-c, --context` - Set initial context
- `-v, --verbose` - Show detailed processing info

## 💡 Tips
- I remember our conversation context
- I can handle follow-up questions
- Use specific names when possible (e.g., "nginx pod" vs "pod")
- I can apply changes if you confirm with "yes" or "apply"
"""
    
    console.print(Panel(
        Markdown(help_content),
        title="🎯 Interactive Help",
        border_style="cyan",
        padding=(1, 2)
    ))

async def show_system_status():
    """시스템 상태 표시"""
    
    with console.status("Checking system status..."):
        # 클러스터 연결 상태 확인
        cluster_status = await check_cluster_connectivity()
        
        # 에이전트 상태 확인
        agent_status = await check_agent_status()
        
        # MCP 서버 상태 확인
        mcp_status = await check_mcp_servers()
        
        # 최근 활동 확인
        recent_activity = get_recent_activity()
    
    # 상태 테이블 생성
    status_table = Table(title="🔍 System Status")
    status_table.add_column("Component", style="cyan")
    status_table.add_column("Status", style="green")
    status_table.add_column("Details", style="dim")
    
    # 클러스터 상태
    cluster_icon = "✅" if cluster_status["connected"] else "❌"
    status_table.add_row(
        "Kubernetes Cluster",
        f"{cluster_icon} {cluster_status['status']}",
        cluster_status['details']
    )
    
    # 에이전트 상태
    for agent_name, status in agent_status.items():
        icon = "✅" if status["healthy"] else "❌"
        status_table.add_row(
            f"Agent: {agent_name}",
            f"{icon} {status['status']}",
            status['details']
        )
    
    # MCP 서버 상태
    for server_name, status in mcp_status.items():
        icon = "✅" if status["connected"] else "❌"
        status_table.add_row(
            f"MCP: {server_name}",
            f"{icon} {status['status']}",
            status['details']
        )
    
    console.print(status_table)
    
    # 최근 활동 요약
    if recent_activity:
        console.print(f"\n[dim]📈 Recent Activity:[/dim]")
        for activity in recent_activity[:5]:
            timestamp = datetime.fromisoformat(activity['timestamp']).strftime("%H:%M:%S")
            console.print(f"[dim]  {timestamp} - {activity['description']}[/dim]")

def show_conversation_history():
    """대화 히스토리 표시"""
    
    if not cli.history:
        console.print("[yellow]📝 No conversation history yet[/yellow]")
        return
    
    # 히스토리 테이블
    history_table = Table(title="📝 Conversation History")
    history_table.add_column("Time", style="cyan", width=10)
    history_table.add_column("Query", style="green", width=50)
    history_table.add_column("Status", style="yellow", width=10)
    history_table.add_column("Duration", style="dim", width=10)
    
    for entry in cli.history[-20:]:  # 최근 20개 항목
        time_str = datetime.fromisoformat(entry["timestamp"]).strftime("%H:%M:%S")
        
        # 쿼리 텍스트 줄이기
        query = entry["query"]
        if len(query) > 47:
            query = query[:44] + "..."
        
        # 상태 아이콘
        status_icon = "✅" if entry.get("status") == "success" else "❌" if entry.get("status") == "error" else "⏳"
        
        # 처리 시간 (추정)
        duration = entry.get("duration", "N/A")
        
        history_table.add_row(time_str, query, status_icon, str(duration))
    
    console.print(history_table)
    
    # 통계 정보
    total_queries = len(cli.history)
    successful_queries = len([h for h in cli.history if h.get("status") == "success"])
    
    console.print(f"\n[dim]📊 Session Stats: {successful_queries}/{total_queries} successful queries[/dim]")

def update_session_context(command: str, context: Dict):
    """세션 컨텍스트 업데이트"""
    
    # context 명령 파싱
    parts = command.split()
    if len(parts) < 2:
        console.print("[yellow]Usage: context <namespace>[/yellow]")
        return
    
    new_namespace = parts[1]
    context["namespace"] = new_namespace
    cli.config["cli"]["default_namespace"] = new_namespace
    
    console.print(f"[green]✅ Default namespace changed to: {new_namespace}[/green]")

def generate_farewell_message(conversation_count: int) -> str:
    """작별 메시지 생성"""
    
    if conversation_count == 0:
        return "👋 Thanks for trying K8s Operations Assistant!"
    elif conversation_count < 5:
        return f"👋 Goodbye! We had {conversation_count} great conversations today."
    else:
        return f"👋 Thanks for the productive session! We handled {conversation_count} queries together. See you next time!"
```

## 3. 구조화된 명령 구현

### 3.1 분석 명령

```python
@app.command()
def analyze(
    target: Optional[str] = typer.Argument(None, help="Analysis target (pods, services, deployments, all)"),
    namespace: Optional[str] = typer.Option(None, "--namespace", "-n", help="Target namespace"),
    resource: Optional[str] = typer.Option(None, "--resource", "-r", help="Specific resource name"),
    output: str = typer.Option("table", "--output", "-o", help="Output format: table, json, yaml, markdown"),
    watch: bool = typer.Option(False, "--watch", "-w", help="Watch for changes"),
    interval: int = typer.Option(30, "--interval", "-i", help="Watch interval in seconds"),
    save: Optional[str] = typer.Option(None, "--save", "-s", help="Save results to file")
):
    """클러스터 리소스 및 성능 분석"""
    
    # 쿼리 구성
    query_parts = ["Analyze"]
    
    if target:
        query_parts.append(f"{target}")
    else:
        query_parts.append("cluster resources and performance")
        
    if resource:
        query_parts.append(f"named {resource}")
        
    if namespace:
        query_parts.append(f"in namespace {namespace}")
    else:
        query_parts.append("across all namespaces")
        
    query = " ".join(query_parts)
    
    # 실시간 모니터링 모드
    if watch:
        console.print(f"[yellow]👀 Watching {target or 'resources'} every {interval}s (Ctrl+C to stop)...[/yellow]")
        
        watch_results = []
        iteration = 0
        
        try:
            while True:
                iteration += 1
                
                with console.status(f"[{iteration}] Analyzing..."):
                    response = asyncio.run(cli.process_query(query))
                    timestamp = datetime.now().isoformat()
                
                # 화면 갱신
                console.clear()
                console.print(f"[bold cyan]📊 K8s Analysis - Watch Mode[/bold cyan] [dim](Update #{iteration} at {datetime.now().strftime('%H:%M:%S')})[/dim]\n")
                
                formatted_output = format_output(response, output)
                console.print(formatted_output)
                
                # 결과 저장 (watch 모드용)
                watch_results.append({
                    "timestamp": timestamp,
                    "iteration": iteration,
                    "response": response
                })
                
                # 간격 대기
                time.sleep(interval)
                
        except KeyboardInterrupt:
            console.print(f"\n[yellow]⏹️  Watch mode stopped after {iteration} iterations[/yellow]")
            
            # watch 결과 저장
            if save:
                save_watch_results(watch_results, save)
                console.print(f"[green]💾 Watch results saved to {save}[/green]")
    
    # 단일 실행 모드
    else:
        with console.status("🔍 Analyzing cluster..."):
            response = asyncio.run(cli.process_query(query))
            
        formatted_output = format_output(response, output)
        console.print(formatted_output)
        
        # 결과 저장
        if save:
            save_analysis_result(response, save, output)
            console.print(f"[green]💾 Results saved to {save}[/green]")

@app.command()
def optimize(
    target: str = typer.Argument(..., help="Optimization target: cost, performance, security, resources"),
    namespace: Optional[str] = typer.Option(None, "--namespace", "-n", help="Target namespace"),
    apply: bool = typer.Option(False, "--apply", help="Apply recommendations automatically"),
    dry_run: bool = typer.Option(True, "--dry-run/--no-dry-run", help="Show changes without applying"),
    severity: str = typer.Option("medium", "--severity", help="Minimum recommendation severity: low, medium, high, critical"),
    interactive: bool = typer.Option(True, "--interactive/--batch", help="Ask for confirmation before changes"),
    report: Optional[str] = typer.Option(None, "--report", help="Generate detailed report file")
):
    """최적화 분석 실행 및 권장사항 적용"""
    
    # 지원되는 최적화 대상
    optimization_targets = {
        "cost": "Analyze cluster costs and provide optimization recommendations",
        "performance": "Analyze performance bottlenecks and suggest improvements", 
        "security": "Scan for security vulnerabilities and compliance issues",
        "resources": "Analyze resource utilization and suggest right-sizing"
    }
    
    if target not in optimization_targets:
        console.print(f"[red]❌ Unknown optimization target: {target}[/red]")
        console.print(f"Available targets: {', '.join(optimization_targets.keys())}")
        raise typer.Exit(1)
    
    # 쿼리 구성
    query = optimization_targets[target]
    
    if namespace:
        query += f" in namespace {namespace}"
    
    if severity != "medium":
        query += f" with {severity} priority recommendations"
    
    # 분석 실행
    console.print(f"[cyan]🎯 Running {target} optimization analysis...[/cyan]")
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        
        analysis_task = progress.add_task("🔍 Analyzing current state...", total=100)
        
        # 현재 상태 분석
        progress.update(analysis_task, advance=20)
        response = asyncio.run(cli.process_query(query))
        
        progress.update(analysis_task, advance=40, description="📊 Generating recommendations...")
        
        # 권장사항 파싱
        recommendations = parse_recommendations(response)
        
        progress.update(analysis_task, advance=30, description="✅ Analysis complete")
        progress.update(analysis_task, advance=10)
    
    # 결과 출력
    console.print(Panel(
        Markdown(response),
        title=f"🎯 {target.capitalize()} Optimization Report",
        border_style="green" if recommendations else "yellow"
    ))
    
    # 권장사항 적용 처리
    if recommendations and not dry_run:
        console.print(f"\n[bold yellow]📋 Found {len(recommendations)} recommendations[/bold yellow]")
        
        if interactive:
            # 대화형 적용
            await apply_recommendations_interactively(recommendations, target)
        elif apply:
            # 자동 적용
            await apply_recommendations_automatically(recommendations, target)
    
    elif dry_run and recommendations:
        show_dry_run_summary(recommendations, target)
    
    # 상세 보고서 생성
    if report:
        generate_optimization_report(response, recommendations, report, target)
        console.print(f"[green]📄 Detailed report saved to {report}[/green]")

async def apply_recommendations_interactively(recommendations: List[Dict], target: str):
    """대화형 권장사항 적용"""
    
    console.print("\n[bold cyan]🤖 Interactive Recommendation Application[/bold cyan]")
    
    applied_count = 0
    skipped_count = 0
    
    for i, rec in enumerate(recommendations, 1):
        console.print(f"\n[bold]Recommendation {i}/{len(recommendations)}:[/bold]")
        console.print(f"[green]Action:[/green] {rec['action']}")
        console.print(f"[yellow]Impact:[/yellow] {rec['impact']}")
        console.print(f"[blue]Risk:[/blue] {rec['risk_level']}")
        
        if rec['risk_level'] == 'high':
            console.print("[red]⚠️  High risk change - please review carefully[/red]")
        
        # 사용자 확인
        choices = ["yes", "no", "skip", "quit"]
        choice = typer.prompt(
            "Apply this recommendation? (yes/no/skip/quit)",
            type=typer.Choice(choices)
        )
        
        if choice == "quit":
            break
        elif choice == "yes":
            try:
                apply_query = f"Apply this {target} optimization: {rec['action']}"
                result = await cli.process_query(apply_query)
                console.print(f"[green]✅ Applied successfully[/green]")
                applied_count += 1
            except Exception as e:
                console.print(f"[red]❌ Failed to apply: {str(e)}[/red]")
        elif choice == "skip":
            skipped_count += 1
            console.print("[yellow]⏭️  Skipped[/yellow]")
        else:  # no
            console.print("[dim]❌ Not applied[/dim]")
    
    # 적용 결과 요약
    console.print(f"\n[bold green]📊 Application Summary:[/bold green]")
    console.print(f"✅ Applied: {applied_count}")
    console.print(f"⏭️  Skipped: {skipped_count}")
    console.print(f"❌ Not Applied: {len(recommendations) - applied_count - skipped_count}")

def show_dry_run_summary(recommendations: List[Dict], target: str):
    """Dry run 요약 표시"""
    
    console.print(f"\n[bold yellow]🔍 Dry Run - {target.capitalize()} Optimization Preview[/bold yellow]")
    
    summary_table = Table()
    summary_table.add_column("Priority", style="cyan")
    summary_table.add_column("Action", style="green")
    summary_table.add_column("Expected Impact", style="yellow")
    summary_table.add_column("Risk", style="red")
    
    for rec in recommendations:
        risk_style = "red" if rec['risk_level'] == 'high' else "yellow" if rec['risk_level'] == 'medium' else "green"
        summary_table.add_row(
            rec['priority'],
            rec['action'][:50] + "..." if len(rec['action']) > 50 else rec['action'],
            rec['impact'],
            f"[{risk_style}]{rec['risk_level']}[/{risk_style}]"
        )
    
    console.print(summary_table)
    console.print(f"\n[dim]💡 Use --apply to execute these recommendations[/dim]")
    console.print(f"[dim]💡 Use --interactive for step-by-step approval[/dim]")
```

### 3.2 보안 스캔 명령

```python
@app.command()
def scan(
    target: str = typer.Argument("cluster", help="Scan target: 'cluster', image name, or 'all'"),
    namespace: Optional[str] = typer.Option(None, "--namespace", "-n", help="Namespace to scan"),
    severity: str = typer.Option("HIGH", "--severity", "-s", help="Minimum severity: LOW, MEDIUM, HIGH, CRITICAL"),
    scan_type: str = typer.Option("all", "--type", help="Scan type: vuln, config, secret, all"),
    fix: bool = typer.Option(False, "--fix", help="Show fix recommendations"),
    output: str = typer.Option("table", "--output", "-o", help="Output format"),
    report: Optional[str] = typer.Option(None, "--report", help="Save detailed report"),
    continuous: bool = typer.Option(False, "--continuous", help="Run continuous security monitoring"),
    baseline: Optional[str] = typer.Option(None, "--baseline", help="Compare against security baseline")
):
    """보안 스캔 실행"""
    
    # 스캔 대상 검증
    if target == "cluster":
        query = "Run comprehensive security scan on Kubernetes cluster"
        if namespace:
            query += f" in namespace {namespace}"
    elif target == "all":
        query = "Scan all container images and cluster configurations for security vulnerabilities"
    else:
        # 특정 이미지 스캔
        query = f"Scan container image {target} for vulnerabilities with minimum severity {severity}"
    
    # 스캔 옵션 추가
    if scan_type != "all":
        query += f" focusing on {scan_type} issues"
    
    if fix:
        query += " and provide detailed fix recommendations with remediation steps"
    
    if baseline:
        query += f" and compare results against baseline {baseline}"
    
    # 연속 모니터링 모드
    if continuous:
        await run_continuous_security_monitoring(query, namespace, severity)
        return
    
    # 스캔 실행
    console.print(f"[cyan]🔒 Running security scan on {target}...[/cyan]")
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        
        scan_task = progress.add_task("🔍 Initializing security scan...", total=100)
        
        # 스캔 실행
        progress.update(scan_task, advance=20, description="📡 Connecting to security services...")
        response = asyncio.run(cli.process_query(query))
        
        progress.update(scan_task, advance=60, description="🔎 Analyzing security findings...")
        
        # 보안 결과 파싱
        security_findings = parse_security_findings(response)
        
        progress.update(scan_task, advance=15, description="📊 Generating security report...")
        
        # 심각도별 분류
        findings_by_severity = classify_findings_by_severity(security_findings)
        
        progress.update(scan_task, advance=5, description="✅ Security scan complete")
    
    # 결과 출력
    display_security_results(response, security_findings, findings_by_severity, output)
    
    # 상세 보고서 생성
    if report:
        generate_security_report(security_findings, report, target)
        console.print(f"[green]📄 Security report saved to {report}[/green]")

async def run_continuous_security_monitoring(query: str, namespace: str, severity: str):
    """연속 보안 모니터링"""
    
    console.print("[yellow]🛡️  Starting continuous security monitoring...[/yellow]")
    console.print("[dim]Press Ctrl+C to stop monitoring[/dim]\n")
    
    monitoring_interval = 300  # 5분
    iteration = 0
    previous_findings = set()
    
    try:
        while True:
            iteration += 1
            current_time = datetime.now().strftime("%H:%M:%S")
            
            console.print(f"[cyan]🔍 Security Check #{iteration} at {current_time}[/cyan]")
            
            with console.status("Scanning for security issues..."):
                response = await cli.process_query(query)
            
            # 새로운 보안 이슈 탐지
            current_findings = extract_security_issues(response)
            new_findings = current_findings - previous_findings
            resolved_findings = previous_findings - current_findings
            
            if new_findings:
                console.print(f"[red]🚨 {len(new_findings)} new security issues detected![/red]")
                for finding in new_findings:
                    console.print(f"  • {finding}")
            
            if resolved_findings:
                console.print(f"[green]✅ {len(resolved_findings)} security issues resolved[/green]")
                for finding in resolved_findings:
                    console.print(f"  • {finding}")
            
            if not new_findings and not resolved_findings:
                console.print("[dim]🔒 No security changes detected[/dim]")
            
            previous_findings = current_findings
            
            # 대기
            console.print(f"[dim]⏰ Next scan in {monitoring_interval//60} minutes...\n[/dim]")
            await asyncio.sleep(monitoring_interval)
            
    except KeyboardInterrupt:
        console.print(f"\n[yellow]⏹️  Continuous monitoring stopped after {iteration} scans[/yellow]")

def display_security_results(response: str, findings: List[Dict], findings_by_severity: Dict, output_format: str):
    """보안 결과 표시"""
    
    # 심각도에 따른 색상 선택
    severity_colors = {
        "CRITICAL": "red",
        "HIGH": "red", 
        "MEDIUM": "yellow",
        "LOW": "green"
    }
    
    max_severity = get_max_severity(findings_by_severity)
    border_color = severity_colors.get(max_severity, "yellow")
    
    # 결과 패널
    console.print(Panel(
        Markdown(response),
        title="🔒 Security Scan Results",
        border_style=border_color
    ))
    
    # 심각도별 요약 테이블
    if findings_by_severity:
        summary_table = Table(title="📊 Security Findings Summary")
        summary_table.add_column("Severity", style="cyan")
        summary_table.add_column("Count", style="yellow")
        summary_table.add_column("Examples", style="dim")
        
        for severity in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]:
            if severity in findings_by_severity:
                count = len(findings_by_severity[severity])
                examples = ", ".join([f['title'][:30] for f in findings_by_severity[severity][:2]])
                if len(findings_by_severity[severity]) > 2:
                    examples += "..."
                
                summary_table.add_row(
                    f"[{severity_colors[severity]}]{severity}[/{severity_colors[severity]}]",
                    str(count),
                    examples
                )
        
        console.print(summary_table)
    
    # 중요 권장사항
    if max_severity in ["CRITICAL", "HIGH"]:
        console.print("\n[bold red]🚨 Immediate Action Required:[/bold red]")
        critical_recs = get_critical_recommendations(findings_by_severity)
        for i, rec in enumerate(critical_recs[:3], 1):
            console.print(f"  {i}. {rec}")
```

### 3.3 문제 해결 명령

```python
@app.command()
def troubleshoot(
    problem: str = typer.Argument(..., help="Describe the problem you're experiencing"),
    namespace: Optional[str] = typer.Option(None, "--namespace", "-n", help="Target namespace"),
    resource: Optional[str] = typer.Option(None, "--resource", "-r", help="Specific resource name"),
    logs: bool = typer.Option(True, "--logs/--no-logs", help="Include log analysis"),
    events: bool = typer.Option(True, "--events/--no-events", help="Include event analysis"),
    metrics: bool = typer.Option(True, "--metrics/--no-metrics", help="Include metrics analysis"),
    duration: str = typer.Option("1h", "--duration", "-d", help="Analysis time window"),
    interactive: bool = typer.Option(True, "--interactive/--batch", help="Interactive troubleshooting"),
    context: Optional[str] = typer.Option(None, "--context", "-c", help="Additional context")
):
    """특정 문제 해결 및 진단"""
    
    # 문제 설명 구성
    query = f"Troubleshoot this problem: {problem}"
    
    if namespace:
        query += f" in namespace {namespace}"
    
    if resource:
        query += f" affecting resource {resource}"
    
    if context:
        query += f". Additional context: {context}"
    
    # 분석 옵션 추가
    analysis_options = []
    if logs:
        analysis_options.append("analyze logs")
    if events:
        analysis_options.append("check Kubernetes events")
    if metrics:
        analysis_options.append("examine performance metrics")
    
    if analysis_options:
        query += f". Please {', '.join(analysis_options[:-1])}"
        if len(analysis_options) > 1:
            query += f" and {analysis_options[-1]}"
        else:
            query += f" {analysis_options[0]}"
    
    query += f" for the past {duration}"
    
    # 대화형 문제 해결
    if interactive:
        await run_interactive_troubleshooting(query, problem, namespace, resource)
    else:
        # 배치 모드 문제 해결
        await run_batch_troubleshooting(query, problem)

async def run_interactive_troubleshooting(query: str, problem: str, namespace: str, resource: str):
    """대화형 문제 해결"""
    
    console.print(f"[cyan]🔧 Interactive Troubleshooting: {problem}[/cyan]\n")
    
    # 1단계: 초기 진단
    console.print("[bold blue]Step 1: Initial Diagnosis[/bold blue]")
    
    with console.status("🔍 Gathering diagnostic information..."):
        initial_response = await cli.process_query(query)
    
    console.print(Panel(
        Markdown(initial_response),
        title="🔍 Initial Diagnosis",
        border_style="blue"
    ))
    
    # 진단 결과에서 가능한 원인 추출
    possible_causes = extract_possible_causes(initial_response)
    
    if possible_causes:
        console.print(f"\n[bold yellow]🎯 Identified {len(possible_causes)} possible causes:[/bold yellow]")
        for i, cause in enumerate(possible_causes, 1):
            console.print(f"  {i}. {cause['description']} (Confidence: {cause['confidence']})")
    
    # 2단계: 상세 조사
    console.print(f"\n[bold blue]Step 2: Detailed Investigation[/bold blue]")
    
    investigation_queries = generate_investigation_queries(possible_causes, namespace, resource)
    
    for i, inv_query in enumerate(investigation_queries, 1):
        console.print(f"\n[cyan]Investigation {i}: {inv_query['title']}[/cyan]")
        
        should_investigate = typer.confirm(f"Run this investigation?", default=True)
        if should_investigate:
            with console.status(f"Investigating {inv_query['title'].lower()}..."):
                inv_response = await cli.process_query(inv_query['query'])
            
            console.print(Panel(
                Markdown(inv_response),
                title=f"🔎 {inv_query['title']}",
                border_style="cyan"
            ))
            
            # 추가 질문 제안
            follow_up = suggest_follow_up_investigation(inv_response)
            if follow_up:
                console.print(f"[dim]💡 Suggested follow-up: {follow_up}[/dim]")
    
    # 3단계: 해결책 제안
    console.print(f"\n[bold blue]Step 3: Solution Recommendations[/bold blue]")
    
    solution_query = f"Based on the troubleshooting analysis for '{problem}', provide specific step-by-step solution recommendations"
    if namespace:
        solution_query += f" for namespace {namespace}"
    
    with console.status("🛠️  Generating solution recommendations..."):
        solution_response = await cli.process_query(solution_query)
    
    console.print(Panel(
        Markdown(solution_response),
        title="🛠️  Solution Recommendations",
        border_style="green"
    ))
    
    # 해결책 적용 여부 확인
    solutions = extract_solutions(solution_response)
    if solutions:
        apply_solutions = typer.confirm("\nWould you like to apply any of these solutions?")
        if apply_solutions:
            await apply_troubleshooting_solutions(solutions)

async def run_batch_troubleshooting(query: str, problem: str):
    """배치 모드 문제 해결"""
    
    console.print(f"[cyan]🔧 Batch Troubleshooting: {problem}[/cyan]")
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        
        diagnosis_task = progress.add_task("🔍 Running comprehensive diagnosis...", total=100)
        
        # 진단 실행
        progress.update(diagnosis_task, advance=30)
        response = await cli.process_query(query)
        
        progress.update(diagnosis_task, advance=40, description="📊 Analyzing findings...")
        
        # 결과 분석
        findings = analyze_troubleshooting_results(response)
        
        progress.update(diagnosis_task, advance=20, description="🛠️  Generating solutions...")
        
        # 해결책 생성
        solutions = generate_solutions(findings)
        
        progress.update(diagnosis_task, advance=10, description="✅ Troubleshooting complete")
    
    # 결과 출력
    console.print(Panel(
        Markdown(response),
        title="🔧 Troubleshooting Analysis",
        border_style="yellow"
    ))
    
    # 해결책 요약
    if solutions:
        console.print("\n[bold green]🛠️  Recommended Solutions:[/bold green]")
        for i, solution in enumerate(solutions, 1):
            console.print(f"  {i}. {solution['title']}")
            console.print(f"     [dim]{solution['description']}[/dim]")

def extract_possible_causes(response: str) -> List[Dict]:
    """응답에서 가능한 원인 추출"""
    # 응답 텍스트를 파싱하여 가능한 원인들을 추출
    # 실제 구현에서는 NLP나 패턴 매칭을 사용
    return [
        {"description": "High resource utilization", "confidence": "85%"},
        {"description": "Network connectivity issues", "confidence": "70%"},
        {"description": "Configuration errors", "confidence": "60%"}
    ]

def generate_investigation_queries(causes: List[Dict], namespace: str, resource: str) -> List[Dict]:
    """원인별 조사 쿼리 생성"""
    queries = []
    
    for cause in causes:
        if "resource" in cause['description'].lower():
            queries.append({
                "title": "Resource Utilization Analysis",
                "query": f"Analyze resource utilization for {resource or 'all resources'}" + 
                        (f" in namespace {namespace}" if namespace else "")
            })
        elif "network" in cause['description'].lower():
            queries.append({
                "title": "Network Connectivity Check", 
                "query": f"Check network connectivity and DNS resolution" +
                        (f" in namespace {namespace}" if namespace else "")
            })
        elif "configuration" in cause['description'].lower():
            queries.append({
                "title": "Configuration Validation",
                "query": f"Validate configuration for {resource or 'resources'}" +
                        (f" in namespace {namespace}" if namespace else "")
            })
    
    return queries
```

## 4. 출력 포맷팅 및 저장

### 4.1 출력 포맷 핸들러

```python
def format_output(content: str, format_type: str) -> str:
    """다양한 형식으로 출력 포맷팅"""
    
    if format_type == "json":
        return format_as_json(content)
    elif format_type == "yaml":
        return format_as_yaml(content)
    elif format_type == "table":
        return format_as_table(content)
    elif format_type == "markdown":
        return content  # 이미 마크다운
    else:
        return content

def format_as_json(content: str) -> str:
    """JSON 형식으로 포맷팅"""
    try:
        # 구조화된 데이터 추출 시도
        data = extract_structured_data(content)
        if data:
            return json.dumps(data, indent=2, ensure_ascii=False)
        
        # 기본 JSON 래핑
        return json.dumps({
            "response": content,
            "timestamp": datetime.now().isoformat(),
            "format": "json"
        }, indent=2, ensure_ascii=False)
        
    except Exception as e:
        return json.dumps({
            "error": f"JSON formatting failed: {str(e)}",
            "original_content": content
        }, indent=2)

def format_as_yaml(content: str) -> str:
    """YAML 형식으로 포맷팅"""
    try:
        import yaml
        
        data = extract_structured_data(content)
        if data:
            return yaml.dump(data, default_flow_style=False, allow_unicode=True)
        
        return yaml.dump({
            "response": content,
            "timestamp": datetime.now().isoformat(),
            "format": "yaml"
        }, default_flow_style=False, allow_unicode=True)
        
    except Exception as e:
        return f"YAML formatting failed: {str(e)}\n\nOriginal content:\n{content}"

def format_as_table(content: str) -> str:
    """테이블 형식으로 포맷팅"""
    try:
        # 테이블 데이터 추출
        tables = extract_table_data(content)
        
        if tables:
            formatted_output = ""
            for table in tables:
                rich_table = Table(title=table.get("title", "Results"))
                
                # 컬럼 추가
                for col in table["columns"]:
                    rich_table.add_column(col["name"], style=col.get("style", ""))
                
                # 데이터 추가  
                for row in table["rows"]:
                    rich_table.add_row(*row)
                
                # 테이블을 문자열로 변환
                with console.capture() as capture:
                    console.print(rich_table)
                formatted_output += capture.get() + "\n"
            
            return formatted_output
        
        # 테이블 형식이 없으면 패널로 래핑
        with console.capture() as capture:
            console.print(Panel(content, border_style="blue"))
        return capture.get()
        
    except Exception as e:
        return f"Table formatting failed: {str(e)}\n\nOriginal content:\n{content}"

def extract_structured_data(content: str) -> Dict:
    """텍스트에서 구조화된 데이터 추출"""
    # 마크다운 테이블, 목록, 코드 블록 등을 파싱
    data = {
        "summary": extract_summary(content),
        "metrics": extract_metrics(content),
        "recommendations": extract_recommendations(content),
        "tables": extract_table_data(content)
    }
    
    return {k: v for k, v in data.items() if v}

def extract_table_data(content: str) -> List[Dict]:
    """마크다운 테이블 추출"""
    tables = []
    
    # 마크다운 테이블 패턴 매칭
    table_pattern = r'\|.*\|\s*\n\|[-:]+\|.*\n(\|.*\|\s*\n)*'
    matches = re.findall(table_pattern, content, re.MULTILINE)
    
    for match in matches:
        table = parse_markdown_table(match)
        if table:
            tables.append(table)
    
    return tables

def save_analysis_result(content: str, filepath: str, format_type: str):
    """분석 결과를 파일로 저장"""
    
    try:
        # 파일 경로 준비
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        # 형식에 따른 확장자 자동 추가
        if not path.suffix:
            extensions = {
                "json": ".json",
                "yaml": ".yaml", 
                "markdown": ".md",
                "table": ".txt"
            }
            path = path.with_suffix(extensions.get(format_type, ".txt"))
        
        # 포맷팅된 내용 저장
        formatted_content = format_output(content, format_type)
        
        # 메타데이터 추가
        metadata = {
            "generated_at": datetime.now().isoformat(),
            "format": format_type,
            "tool": "k8s-ops CLI",
            "version": "1.0.0"
        }
        
        if format_type == "json":
            # JSON에 메타데이터 포함
            data = json.loads(formatted_content)
            data["metadata"] = metadata
            formatted_content = json.dumps(data, indent=2, ensure_ascii=False)
        elif format_type == "yaml":
            # YAML에 메타데이터 포함
            formatted_content = f"# Metadata\nmetadata:\n{yaml.dump(metadata, default_flow_style=False)}\n---\n{formatted_content}"
        elif format_type == "markdown":
            # 마크다운에 메타데이터 헤더 추가
            metadata_header = "\n".join([f"- **{k}**: {v}" for k, v in metadata.items()])
            formatted_content = f"---\n## Analysis Metadata\n{metadata_header}\n\n---\n\n{formatted_content}"
        
        # 파일 저장
        with open(path, 'w', encoding='utf-8') as f:
            f.write(formatted_content)
            
        return str(path)
        
    except Exception as e:
        console.print(f"[red]Failed to save results: {str(e)}[/red]")
        return None
```

## 5. CLI 설정 및 환경

### 5.1 설정 파일 관리

```yaml
# ~/.k8s-ops/config.yaml - CLI 설정 파일
cli:
  default_namespace: production
  default_output_format: table
  history_limit: 100
  auto_complete: true
  save_history: true
  
display:
  theme: dark  # dark, light, auto
  show_timestamps: true
  show_progress: true
  rich_formatting: true
  color_scheme: default  # default, solarized, monokai
  
agents:
  master_timeout: 300  # seconds
  retry_attempts: 3
  concurrent_queries: false
  
logging:
  level: INFO  # DEBUG, INFO, WARNING, ERROR
  file: ~/.k8s-ops/cli.log
  rotate: true
  max_size: 10MB
  
integrations:
  slack:
    webhook_url: null
    channel: "#k8s-alerts"
  teams:
    webhook_url: null
  email:
    smtp_server: null
    recipients: []
    
security:
  require_confirmation: true
  dangerous_operations: ["delete", "scale down", "restart"]
  max_resource_changes: 10
  
performance:
  cache_responses: true
  cache_ttl: 300  # seconds
  max_concurrent_requests: 5
```

### 5.2 자동 완성 및 명령 히스토리

```python
# interfaces/cli/src/completion.py
def setup_auto_completion():
    """자동 완성 설정"""
    
    # Typer 자동 완성 활성화
    app.add_completion()
    
    # 커스텀 완성 함수들
    @app.completion("namespace")
    def complete_namespace():
        """네임스페이스 자동 완성"""
        try:
            result = subprocess.run(
                ["kubectl", "get", "namespaces", "-o", "jsonpath={.items[*].metadata.name}"],
                capture_output=True, text=True
            )
            if result.returncode == 0:
                return result.stdout.split()
        except:
            pass
        return ["default", "kube-system", "production"]
    
    @app.completion("resource")
    def complete_resource():
        """리소스 타입 자동 완성"""
        return ["pods", "services", "deployments", "configmaps", "secrets", "ingress"]
    
    @app.completion("output")
    def complete_output():
        """출력 형식 자동 완성"""
        return ["table", "json", "yaml", "markdown"]

# 명령 히스토리 관리
class CommandHistory:
    def __init__(self, history_file: str = None):
        self.history_file = history_file or str(Path.home() / ".k8s-ops" / "history.json")
        self.history = self._load_history()
    
    def _load_history(self) -> List[Dict]:
        """히스토리 파일 로드"""
        try:
            if Path(self.history_file).exists():
                with open(self.history_file, 'r') as f:
                    return json.load(f)
        except Exception as e:
            console.print(f"[yellow]Warning: Could not load history: {e}[/yellow]")
        return []
    
    def add_command(self, command: str, args: Dict, success: bool):
        """명령 히스토리 추가"""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "command": command,
            "args": args,
            "success": success
        }
        
        self.history.append(entry)
        
        # 히스토리 크기 제한
        max_history = 1000
        if len(self.history) > max_history:
            self.history = self.history[-max_history:]
        
        self._save_history()
    
    def _save_history(self):
        """히스토리 파일 저장"""
        try:
            Path(self.history_file).parent.mkdir(parents=True, exist_ok=True)
            with open(self.history_file, 'w') as f:
                json.dump(self.history, f, indent=2)
        except Exception as e:
            console.print(f"[yellow]Warning: Could not save history: {e}[/yellow]")
```

---

## 다음 단계

CLI 구현을 완료했다면, 다음으로 API 설계를 살펴보세요.

**[API 설계 →](02-api-design.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: CLI 개발자, Python 개발자, DevOps 엔지니어
- **필수 배경 지식**: Python, Typer/Rich 라이브러리, CLI 도구 설계
- **예상 읽기 시간**: 20분