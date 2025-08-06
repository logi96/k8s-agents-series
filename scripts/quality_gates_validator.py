#!/usr/bin/env python3
"""
K8s Intelligent Operations System - Quality Gates Validator
============================================================

Phase 2 품질 기준 자동 검증 스크립트

Usage:
    python scripts/quality_gates_validator.py --phase 2
    python scripts/quality_gates_validator.py --phase 2 --team A
    python scripts/quality_gates_validator.py --generate-report
"""

import asyncio
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

app = typer.Typer(help="K8s 지능형 운영 시스템 품질 검증 도구")
console = Console()

class QualityGatesValidator:
    """품질 기준 검증 클래스"""
    
    def __init__(self, phase: int = 2):
        self.phase = phase
        self.project_root = Path(__file__).parent.parent
        self.results: Dict[str, Any] = {
            "timestamp": datetime.now().isoformat(),
            "phase": phase,
            "overall_status": "PENDING",
            "gates": {}
        }
        
    def validate_phase_2(self) -> Dict[str, Any]:
        """Phase 2 품질 기준 검증"""
        console.print(f"\n🎯 [bold blue]Phase {self.phase} 품질 기준 검증 시작[/bold blue]")
        
        # 1. 코드 커버리지 검증
        coverage_result = self._check_code_coverage()
        
        # 2. PEE 사이클 완성도 검증  
        pee_cycle_result = self._check_pee_cycle_completion()
        
        # 3. MCP 클라이언트 구현 상태 검증
        mcp_client_result = self._check_mcp_clients()
        
        # 4. 단위 테스트 통과율 검증
        unit_test_result = self._run_unit_tests()
        
        # 5. 통합 테스트 검증
        integration_test_result = self._run_integration_tests()
        
        # 6. 에이전트별 특화 기능 검증
        agent_specific_result = self._check_agent_specific_features()
        
        # 결과 종합
        self.results["gates"] = {
            "code_coverage": coverage_result,
            "pee_cycle_completion": pee_cycle_result,
            "mcp_clients": mcp_client_result,
            "unit_tests": unit_test_result,
            "integration_tests": integration_test_result,
            "agent_specific": agent_specific_result
        }
        
        # 전체 통과 여부 결정
        self._determine_overall_status()
        
        return self.results
        
    def _check_code_coverage(self) -> Dict[str, Any]:
        """코드 커버리지 80% 이상 확인"""
        console.print("📊 코드 커버리지 검증 중...")
        
        try:
            # pytest coverage 실행
            result = subprocess.run([
                "python", "-m", "pytest", 
                "--cov=agents", 
                "--cov-report=json:coverage.json",
                "--cov-fail-under=80",
                "-q"
            ], cwd=self.project_root, capture_output=True, text=True)
            
            coverage_file = self.project_root / "coverage.json"
            if coverage_file.exists():
                with open(coverage_file) as f:
                    coverage_data = json.load(f)
                
                total_coverage = coverage_data["totals"]["percent_covered"]
                
                return {
                    "status": "PASS" if total_coverage >= 80 else "FAIL",
                    "coverage_percentage": total_coverage,
                    "target": 80,
                    "details": {
                        "covered_lines": coverage_data["totals"]["covered_lines"],
                        "total_lines": coverage_data["totals"]["num_statements"]
                    }
                }
            else:
                return {
                    "status": "ERROR",
                    "error": "Coverage report not generated",
                    "stderr": result.stderr
                }
                
        except Exception as e:
            return {
                "status": "ERROR", 
                "error": str(e)
            }
            
    def _check_pee_cycle_completion(self) -> Dict[str, Any]:
        """PEE 사이클 완성도 검증"""
        console.print("🔄 PEE 사이클 완성도 검증 중...")
        
        base_agent_file = self.project_root / "agents/shared/k8s_base_agent.py"
        agents_to_check = ["ops_agent", "security_agent", "deployment_agent"]
        
        results = {
            "base_agent_pee_framework": self._check_file_exists(base_agent_file),
            "agents_implementation": {}
        }
        
        for agent in agents_to_check:
            agent_file = self.project_root / f"agents/{agent}.py"
            if not agent_file.exists():
                # TeamA/B/C 구조일 수도 있음
                for team in ["teamA", "teamB", "teamC"]:
                    team_agent_file = self.project_root / f"agents/{team}/{agent}.py"
                    if team_agent_file.exists():
                        agent_file = team_agent_file
                        break
                        
            implementation_status = self._check_agent_pee_implementation(agent_file)
            results["agents_implementation"][agent] = implementation_status
            
        # 완성도 계산
        total_agents = len(agents_to_check)
        completed_agents = sum(1 for agent_result in results["agents_implementation"].values() 
                             if agent_result["status"] == "COMPLETE")
        completion_percentage = (completed_agents / total_agents) * 100
        
        results["completion_percentage"] = completion_percentage
        results["status"] = "PASS" if completion_percentage >= 75 else "FAIL"
        results["target"] = 75
        
        return results
        
    def _check_agent_pee_implementation(self, agent_file: Path) -> Dict[str, Any]:
        """개별 에이전트의 PEE 사이클 구현 상태 확인"""
        if not agent_file.exists():
            return {
                "status": "NOT_FOUND",
                "file_path": str(agent_file)
            }
            
        try:
            with open(agent_file) as f:
                content = f.read()
                
            # 필수 메서드 구현 확인
            required_methods = [
                "create_plan", 
                "execute_plan_step"
            ]
            
            implemented_methods = []
            for method in required_methods:
                if f"def {method}" in content and "pass" not in content.split(f"def {method}")[1].split("\n")[1]:
                    implemented_methods.append(method)
                    
            completion = len(implemented_methods) / len(required_methods)
            
            return {
                "status": "COMPLETE" if completion == 1.0 else "PARTIAL",
                "completion_percentage": completion * 100,
                "implemented_methods": implemented_methods,
                "missing_methods": [m for m in required_methods if m not in implemented_methods]
            }
            
        except Exception as e:
            return {
                "status": "ERROR",
                "error": str(e)
            }
            
    def _check_mcp_clients(self) -> Dict[str, Any]:
        """MCP 클라이언트 구현 상태 확인"""
        console.print("🔌 MCP 클라이언트 구현 상태 검증 중...")
        
        expected_clients = {
            "kubescape_mcp": "mcp_wrappers/kubescape_mcp.py",
            "kom_mcp": "mcp_wrappers/kom_mcp.py", 
            "kubernetes_mcp": "mcp_wrappers/kubernetes_mcp.py"
        }
        
        results = {}
        for client_name, client_path in expected_clients.items():
            client_file = self.project_root / client_path
            results[client_name] = {
                "exists": client_file.exists(),
                "path": str(client_file)
            }
            
            if client_file.exists():
                # 기본 구현 확인
                try:
                    with open(client_file) as f:
                        content = f.read()
                    
                    results[client_name]["has_client_class"] = "MCPClient" in content
                    results[client_name]["has_async_methods"] = "async def" in content
                    results[client_name]["implementation_level"] = "BASIC" if len(content) > 1000 else "MINIMAL"
                    
                except Exception as e:
                    results[client_name]["error"] = str(e)
                    
        # 전체 상태 결정
        implemented_count = sum(1 for client in results.values() if client.get("exists", False))
        total_count = len(expected_clients)
        
        return {
            "status": "PASS" if implemented_count == total_count else "FAIL",
            "implemented_count": implemented_count,
            "total_count": total_count,
            "completion_percentage": (implemented_count / total_count) * 100,
            "clients": results
        }
        
    def _run_unit_tests(self) -> Dict[str, Any]:
        """단위 테스트 실행 및 결과 확인"""
        console.print("🧪 단위 테스트 실행 중...")
        
        try:
            result = subprocess.run([
                "python", "-m", "pytest",
                "-m", "unit",
                "--tb=short",
                "-q",
                "--json-report", 
                "--json-report-file=test_results_unit.json"
            ], cwd=self.project_root, capture_output=True, text=True)
            
            # JSON 결과 파일 읽기
            results_file = self.project_root / "test_results_unit.json"
            if results_file.exists():
                with open(results_file) as f:
                    test_data = json.load(f)
                    
                return {
                    "status": "PASS" if result.returncode == 0 else "FAIL",
                    "total_tests": test_data["summary"]["total"],
                    "passed": test_data["summary"]["passed"],
                    "failed": test_data["summary"]["failed"],
                    "skipped": test_data["summary"]["skipped"],
                    "duration": test_data["summary"]["duration"],
                    "success_rate": (test_data["summary"]["passed"] / test_data["summary"]["total"]) * 100 if test_data["summary"]["total"] > 0 else 0
                }
            else:
                return {
                    "status": "ERROR",
                    "error": "Test results file not found",
                    "stdout": result.stdout,
                    "stderr": result.stderr
                }
                
        except Exception as e:
            return {
                "status": "ERROR",
                "error": str(e)
            }
            
    def _run_integration_tests(self) -> Dict[str, Any]:
        """통합 테스트 실행"""
        console.print("🔗 통합 테스트 실행 중...")
        
        try:
            # MCP 서버가 실행 중인지 확인
            mcp_available = self._check_mcp_servers_available()
            
            if not mcp_available:
                return {
                    "status": "SKIP",
                    "reason": "MCP servers not available",
                    "recommendation": "Start MCP servers before running integration tests"
                }
                
            result = subprocess.run([
                "python", "-m", "pytest",
                "-m", "integration",
                "--tb=short",
                "-q"
            ], cwd=self.project_root, capture_output=True, text=True, timeout=300)
            
            return {
                "status": "PASS" if result.returncode == 0 else "FAIL",
                "output": result.stdout,
                "errors": result.stderr if result.stderr else None
            }
            
        except subprocess.TimeoutExpired:
            return {
                "status": "TIMEOUT",
                "error": "Integration tests timed out (5 minutes)"
            }
        except Exception as e:
            return {
                "status": "ERROR",
                "error": str(e)
            }
            
    def _check_mcp_servers_available(self) -> bool:
        """MCP 서버 가용성 확인"""
        # 간단한 연결 테스트
        try:
            # kubernetes-mcp-server 확인 (일반적으로 stdio 모드)
            kubernetes_mcp_path = Path.home() / "Documents/AGA/test/mcp-server-kubernetes/dist/index.js"
            kubernetes_available = kubernetes_mcp_path.exists()
            
            # kubescape-mcp-server는 HTTP 포트 8080
            import socket
            kubescape_available = self._is_port_open("localhost", 8080)
            
            return kubernetes_available or kubescape_available
            
        except Exception:
            return False
            
    def _is_port_open(self, host: str, port: int) -> bool:
        """포트가 열려있는지 확인"""
        try:
            with socket.create_connection((host, port), timeout=1):
                return True
        except (socket.error, socket.timeout):
            return False
            
    def _check_agent_specific_features(self) -> Dict[str, Any]:
        """에이전트별 특화 기능 검증"""
        console.print("🎯 에이전트별 특화 기능 검증 중...")
        
        # 각 팀별 특화 기능 확인
        teams = {
            "teamA": {
                "agent": "OpsAgent",
                "features": ["performance_analysis", "cost_optimization", "kom_mcp_integration"],
                "completion_target": 85
            },
            "teamB": {
                "agent": "SecurityAgent", 
                "features": ["vulnerability_scanning", "compliance_checking", "kubescape_mcp_integration"],
                "completion_target": 90
            },
            "teamC": {
                "agent": "DeploymentAgent",
                "features": ["deployment_management", "rollback_automation", "kubernetes_mcp_integration"],
                "completion_target": 95
            }
        }
        
        results = {}
        for team, team_info in teams.items():
            results[team] = self._check_team_features(team, team_info)
            
        return results
        
    def _check_team_features(self, team: str, team_info: Dict[str, Any]) -> Dict[str, Any]:
        """팀별 특화 기능 검증"""
        features = team_info["features"]
        feature_results = {}
        
        for feature in features:
            # 기본적인 구현 확인 (실제로는 더 정교한 검증 필요)
            feature_results[feature] = {
                "implemented": False,  # TODO: 실제 구현 상태 확인
                "tested": False,       # TODO: 테스트 존재 확인  
                "documented": False    # TODO: 문서화 확인
            }
            
        implemented_count = sum(1 for f in feature_results.values() if f["implemented"])
        completion_percentage = (implemented_count / len(features)) * 100
        
        return {
            "agent": team_info["agent"],
            "completion_percentage": completion_percentage,
            "target": team_info["completion_target"],
            "status": "PASS" if completion_percentage >= team_info["completion_target"] else "FAIL",
            "features": feature_results
        }
        
    def _check_file_exists(self, file_path: Path) -> Dict[str, Any]:
        """파일 존재 여부 및 기본 정보 확인"""
        if file_path.exists():
            stat = file_path.stat()
            return {
                "exists": True,
                "size": stat.st_size,
                "modified": datetime.fromtimestamp(stat.st_mtime).isoformat()
            }
        else:
            return {
                "exists": False,
                "path": str(file_path)
            }
            
    def _determine_overall_status(self):
        """전체 통과 여부 결정"""
        gates = self.results["gates"]
        
        # Critical gates (반드시 통과해야 함)
        critical_gates = ["code_coverage", "unit_tests"]
        critical_passed = all(gates[gate]["status"] == "PASS" for gate in critical_gates)
        
        # High priority gates (80% 이상 통과)
        high_gates = ["pee_cycle_completion", "mcp_clients"]  
        high_passed = sum(1 for gate in high_gates if gates[gate]["status"] == "PASS")
        high_ratio = high_passed / len(high_gates)
        
        # Medium priority gates (60% 이상 통과)
        medium_gates = ["integration_tests", "agent_specific"]
        medium_passed = sum(1 for gate in medium_gates 
                           if gates[gate]["status"] in ["PASS", "SKIP"])
        medium_ratio = medium_passed / len(medium_gates)
        
        # 전체 점수 계산
        total_score = 0
        if critical_passed:
            total_score += 40  # Critical: 40점
        total_score += high_ratio * 40      # High: 40점
        total_score += medium_ratio * 20    # Medium: 20점
        
        # 80점 이상이면 통과
        if total_score >= 80:
            self.results["overall_status"] = "PASS"
        elif total_score >= 60:
            self.results["overall_status"] = "WARNING"  
        else:
            self.results["overall_status"] = "FAIL"
            
        self.results["total_score"] = total_score
        self.results["score_breakdown"] = {
            "critical_passed": critical_passed,
            "high_ratio": high_ratio,
            "medium_ratio": medium_ratio
        }
        
    def generate_report(self) -> str:
        """검증 결과 리포트 생성"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = self.project_root / f"quality_gates_report_phase{self.phase}_{timestamp}.md"
        
        # 리포트 내용 생성
        report_content = self._generate_report_content()
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report_content)
            
        return str(report_file)
        
    def _generate_report_content(self) -> str:
        """리포트 내용 생성"""
        results = self.results
        timestamp = results["timestamp"]
        status = results["overall_status"]
        score = results.get("total_score", 0)
        
        # 상태에 따른 이모지
        status_emoji = {
            "PASS": "✅",
            "WARNING": "⚠️", 
            "FAIL": "❌"
        }
        
        report = f"""# K8s Intelligent Operations System - Phase {self.phase} 품질 검증 리포트

**검증 일시**: {timestamp}  
**전체 상태**: {status_emoji.get(status, '🔍')} **{status}**  
**전체 점수**: {score:.1f}/100점

## 🎯 Executive Summary

"""
        
        if status == "PASS":
            report += f"✅ **검증 통과** - Phase {self.phase} 품질 기준을 만족합니다.\n\n"
        elif status == "WARNING":  
            report += f"⚠️ **주의 필요** - 일부 품질 기준이 미달됩니다. 개선이 필요합니다.\n\n"
        else:
            report += f"❌ **검증 실패** - Phase {self.phase} 품질 기준에 미달합니다. 즉시 개선이 필요합니다.\n\n"
            
        # 각 게이트별 상세 결과
        report += "## 📊 품질 게이트 상세 결과\n\n"
        
        for gate_name, gate_result in results["gates"].items():
            gate_status = gate_result.get("status", "UNKNOWN")
            gate_emoji = status_emoji.get(gate_status, "🔍")
            
            report += f"### {gate_emoji} {gate_name.replace('_', ' ').title()}\n\n"
            
            if gate_name == "code_coverage":
                coverage = gate_result.get("coverage_percentage", 0)
                target = gate_result.get("target", 80)
                report += f"- **커버리지**: {coverage:.1f}% (목표: {target}%)\n"
                
            elif gate_name == "pee_cycle_completion":
                completion = gate_result.get("completion_percentage", 0)
                target = gate_result.get("target", 75)
                report += f"- **완성도**: {completion:.1f}% (목표: {target}%)\n"
                
            elif gate_name == "unit_tests":
                if "total_tests" in gate_result:
                    total = gate_result["total_tests"]
                    passed = gate_result["passed"]
                    success_rate = gate_result.get("success_rate", 0)
                    report += f"- **테스트 결과**: {passed}/{total} 통과 ({success_rate:.1f}%)\n"
                    
            report += f"- **상태**: {gate_status}\n\n"
            
        # 권장사항
        report += "## 💡 개선 권장사항\n\n"
        
        if status != "PASS":
            report += self._generate_recommendations()
            
        # 다음 단계
        report += "## 🚀 다음 단계\n\n"
        report += self._generate_next_steps()
        
        return report
        
    def _generate_recommendations(self) -> str:
        """개선 권장사항 생성"""
        recommendations = []
        gates = self.results["gates"]
        
        # 실패한 게이트에 대한 권장사항
        if gates.get("code_coverage", {}).get("status") == "FAIL":
            recommendations.append("**코드 커버리지 개선**: 테스트 케이스를 추가하여 80% 이상 달성")
            
        if gates.get("pee_cycle_completion", {}).get("status") == "FAIL":
            recommendations.append("**PEE 사이클 완성**: create_plan(), execute_plan_step() 메서드 구현")
            
        if gates.get("mcp_clients", {}).get("status") == "FAIL":
            recommendations.append("**MCP 클라이언트 구현**: kubescape_mcp, kom_mcp 클라이언트 완성")
            
        if not recommendations:
            recommendations.append("현재 모든 주요 기준을 만족하고 있습니다.")
            
        return "\n".join(f"- {rec}" for rec in recommendations) + "\n\n"
        
    def _generate_next_steps(self) -> str:
        """다음 단계 제안"""
        status = self.results["overall_status"]
        
        if status == "PASS":
            return f"""- Phase {self.phase + 1} 품질 기준 준비
- 성능 벤치마크 테스트 실행
- E2E 테스트 시나리오 확대
"""
        else:
            return f"""- 실패한 품질 게이트 우선 해결
- 일일 품질 검증 자동화 설정  
- 팀별 담당 영역 개선 작업 배정
"""

def display_results_table(results: Dict[str, Any]):
    """결과를 표 형태로 표시"""
    table = Table(title=f"Phase {results['phase']} 품질 검증 결과")
    
    table.add_column("게이트", style="cyan", no_wrap=True)
    table.add_column("상태", style="bold")
    table.add_column("점수/완성도", justify="right")
    table.add_column("상세", style="dim")
    
    gates = results["gates"]
    status_colors = {
        "PASS": "green",
        "FAIL": "red", 
        "WARNING": "yellow",
        "SKIP": "blue",
        "ERROR": "red"
    }
    
    for gate_name, gate_result in gates.items():
        status = gate_result.get("status", "UNKNOWN")
        color = status_colors.get(status, "white")
        
        # 점수/완성도 계산
        if "coverage_percentage" in gate_result:
            score = f"{gate_result['coverage_percentage']:.1f}%"
        elif "completion_percentage" in gate_result:
            score = f"{gate_result['completion_percentage']:.1f}%"
        elif "success_rate" in gate_result:
            score = f"{gate_result['success_rate']:.1f}%"
        else:
            score = "-"
            
        # 상세 정보
        details = []
        if "total_tests" in gate_result:
            details.append(f"{gate_result['passed']}/{gate_result['total_tests']} 통과")
        if "implemented_count" in gate_result:
            details.append(f"{gate_result['implemented_count']}/{gate_result['total_count']} 구현")
            
        detail_str = ", ".join(details) if details else ""
        
        table.add_row(
            gate_name.replace("_", " ").title(),
            f"[{color}]{status}[/{color}]",
            score,
            detail_str
        )
        
    console.print(table)
    
    # 전체 결과 표시
    overall_status = results["overall_status"]
    total_score = results.get("total_score", 0)
    
    status_color = status_colors.get(overall_status, "white")
    
    panel = Panel(
        f"[bold {status_color}]{overall_status}[/bold {status_color}]\n"
        f"전체 점수: {total_score:.1f}/100점",
        title="전체 검증 결과",
        border_style=status_color
    )
    console.print("\n", panel)

@app.command()
def validate(
    phase: int = typer.Option(2, help="검증할 Phase (2, 3, 4)"),
    team: Optional[str] = typer.Option(None, help="특정 팀만 검증 (A, B, C)"),
    generate_report: bool = typer.Option(False, help="상세 리포트 생성"),
    verbose: bool = typer.Option(False, help="상세 출력")
):
    """품질 기준 검증 실행"""
    
    validator = QualityGatesValidator(phase=phase)
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task(f"Phase {phase} 품질 검증 실행 중...", total=None)
        
        # 검증 실행
        results = validator.validate_phase_2()  # 현재는 Phase 2만 지원
        
        progress.remove_task(task)
    
    # 결과 표시
    display_results_table(results)
    
    # 리포트 생성
    if generate_report:
        report_file = validator.generate_report()
        console.print(f"\n📄 상세 리포트 생성: [link]{report_file}[/link]")
        
    # 추가 정보 표시
    if verbose:
        console.print("\n🔍 상세 정보:")
        console.print_json(data=results)
        
    # 종료 코드 설정
    if results["overall_status"] == "PASS":
        sys.exit(0)
    elif results["overall_status"] == "WARNING":
        sys.exit(1) 
    else:
        sys.exit(2)

@app.command()
def quick_check():
    """빠른 상태 확인"""
    console.print("⚡ 빠른 품질 상태 확인")
    
    # 기본 파일들 존재 확인
    project_root = Path(__file__).parent.parent
    
    critical_files = [
        "agents/shared/k8s_base_agent.py",
        "pytest.ini",
        "pyproject.toml"
    ]
    
    table = Table(title="핵심 파일 상태")
    table.add_column("파일", style="cyan")
    table.add_column("상태", style="bold")
    
    all_exist = True
    for file_path in critical_files:
        file = project_root / file_path
        if file.exists():
            table.add_row(file_path, "[green]✅ 존재[/green]")
        else:
            table.add_row(file_path, "[red]❌ 없음[/red]")
            all_exist = False
            
    console.print(table)
    
    if all_exist:
        console.print("\n✅ 기본 파일 구조 정상")
    else:
        console.print("\n❌ 일부 핵심 파일이 누락됨")
        
if __name__ == "__main__":
    app()