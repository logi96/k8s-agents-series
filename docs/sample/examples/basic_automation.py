#!/usr/bin/env python3
"""Basic Automation Example.

이 예제는 sample 폴더의 패턴들을 사용하여 기본적인 자동화 시스템을 구현하는 방법을 보여줍니다.
웹 서비스 관리와 데이터베이스 백업을 담당하는 간단한 에이전트들을 포함합니다.

실행 방법:
    python basic_automation.py

요구사항:
    pip install aiohttp  # HTTP 요청용 (선택사항)
"""

import asyncio
import logging
import sys
from pathlib import Path

# sample 모듈들 import를 위한 경로 추가
sys.path.append(str(Path(__file__).parent.parent))

from core.data_models import (
    AgentResponse,
    Priority,
    Recommendation,
    TaskType,
    create_agent_response,
)
from core.execution_engine import ExecutionEngine
from core.orchestrator import AgentOrchestrator, BaseAgent

from interfaces.cli_patterns import create_cli_interface

# 로깅 설정
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)


class WebServiceAgent(BaseAgent):
    """웹서비스 관리 전문 에이전트.

    웹서비스 상태 모니터링, 성능 최적화, 재시작 등을 담당합니다.
    """

    def __init__(self):
        super().__init__(
            "webservice_agent", [TaskType.MONITORING, TaskType.OPTIMIZATION]
        )
        self.services = ["nginx", "apache2", "gunicorn"]  # 관리 대상 서비스들

    async def process(self, query: str, context: dict = None) -> AgentResponse:
        """웹서비스 관련 요청 처리."""
        query_lower = query.lower()

        try:
            if any(
                keyword in query_lower
                for keyword in ["상태", "status", "확인", "check"]
            ):
                return await self._check_service_status(query)
            elif any(
                keyword in query_lower
                for keyword in ["재시작", "restart", "시작", "start"]
            ):
                return await self._restart_services(query)
            elif any(
                keyword in query_lower
                for keyword in ["최적화", "optimize", "성능", "performance"]
            ):
                return await self._optimize_performance(query)
            else:
                return create_agent_response(
                    agent_name=self.name,
                    status="success",
                    summary="웹서비스 관련 일반 정보를 제공했습니다",
                    recommendations=[
                        "구체적인 작업을 요청해주세요 (상태확인, 재시작, 최적화)"
                    ],
                )

        except Exception as e:
            return AgentResponse(
                status="error",
                agent_name=self.name,
                task_type=TaskType.MONITORING,
                summary=f"웹서비스 처리 중 오류 발생: {str(e)}",
                errors=[str(e)],
            )

    async def _check_service_status(self, query: str) -> AgentResponse:
        """서비스 상태 확인."""
        # 실제 환경에서는 systemctl이나 ps 명령어로 확인
        service_status = {
            "nginx": "running",
            "apache2": "stopped",
            "gunicorn": "running",
        }

        # 가상의 성능 메트릭
        metrics = {
            "response_time": "150ms",
            "cpu_usage": "23%",
            "memory_usage": "45%",
            "active_connections": 127,
        }

        summary = "웹서비스 상태 확인 완료"
        actions = []
        recommendations = []

        # 중단된 서비스가 있으면 재시작 권장
        stopped_services = [
            name for name, status in service_status.items() if status == "stopped"
        ]
        if stopped_services:
            actions.append(
                {
                    "description": f"중단된 서비스 재시작: {', '.join(stopped_services)}",
                    "command": f"systemctl start {' '.join(stopped_services)}",
                    "impact": "medium",
                    "urgency": "high",
                    "risk": "low",
                }
            )
            recommendations.append(
                f"{', '.join(stopped_services)} 서비스가 중단되어 있습니다"
            )

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.MONITORING,
            summary=summary,
            recommendations=recommendations,
            actions=actions,
            metrics=metrics,
        )

    async def _restart_services(self, query: str) -> AgentResponse:
        """서비스 재시작."""
        # 쿼리에서 특정 서비스 추출
        target_services = []
        for service in self.services:
            if service in query.lower():
                target_services.append(service)

        if not target_services:
            target_services = ["nginx"]  # 기본값

        actions = []
        for service in target_services:
            actions.append(
                {
                    "description": f"{service} 서비스 재시작",
                    "command": f"systemctl restart {service}",
                    "impact": "medium",
                    "urgency": "high",
                    "risk": "medium",
                }
            )

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.OPTIMIZATION,
            summary=f"{', '.join(target_services)} 서비스 재시작 계획 수립",
            actions=actions,
            recommendations=[f"{len(target_services)}개 서비스가 재시작됩니다"],
        )

    async def _optimize_performance(self, query: str) -> AgentResponse:
        """성능 최적화."""
        optimization_actions = [
            {
                "description": "Nginx 설정 최적화",
                "command": "nginx -s reload",
                "impact": "high",
                "urgency": "medium",
                "risk": "low",
            },
            {
                "description": "불필요한 프로세스 정리",
                "command": "systemctl daemon-reload",
                "impact": "medium",
                "urgency": "low",
                "risk": "low",
            },
        ]

        recommendations = [
            "Nginx worker_processes 설정을 CPU 코어 수에 맞게 조정",
            "정적 파일에 대한 캐싱 헤더 설정",
            "gzip 압축 활성화",
        ]

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.OPTIMIZATION,
            summary="웹서비스 성능 최적화 계획 수립",
            recommendations=recommendations,
            actions=optimization_actions,
        )


class DatabaseAgent(BaseAgent):
    """데이터베이스 관리 전문 에이전트.

    데이터베이스 백업, 복원, 성능 모니터링 등을 담당합니다.
    """

    def __init__(self):
        super().__init__("database_agent", [TaskType.MAINTENANCE, TaskType.MONITORING])
        self.databases = ["mysql", "postgresql", "mongodb"]

    async def process(self, query: str, context: dict = None) -> AgentResponse:
        """데이터베이스 관련 요청 처리."""
        query_lower = query.lower()

        try:
            if any(keyword in query_lower for keyword in ["백업", "backup"]):
                return await self._create_backup(query)
            elif any(keyword in query_lower for keyword in ["복원", "restore"]):
                return await self._restore_database(query)
            elif any(
                keyword in query_lower
                for keyword in ["상태", "status", "모니터", "monitor"]
            ):
                return await self._monitor_database(query)
            elif any(keyword in query_lower for keyword in ["최적화", "optimize"]):
                return await self._optimize_database(query)
            else:
                return create_agent_response(
                    agent_name=self.name,
                    summary="데이터베이스 관련 일반 정보를 제공했습니다",
                    recommendations=[
                        "구체적인 작업을 요청해주세요 (백업, 복원, 모니터링, 최적화)"
                    ],
                )

        except Exception as e:
            return AgentResponse(
                status="error",
                agent_name=self.name,
                task_type=TaskType.MAINTENANCE,
                summary=f"데이터베이스 처리 중 오류 발생: {str(e)}",
                errors=[str(e)],
            )

    async def _create_backup(self, query: str) -> AgentResponse:
        """데이터베이스 백업."""
        # 백업 대상 데이터베이스 결정
        target_db = "mysql"  # 기본값
        for db in self.databases:
            if db in query.lower():
                target_db = db
                break

        backup_actions = []

        if target_db == "mysql":
            backup_actions.append(
                {
                    "description": "MySQL 데이터베이스 백업",
                    "command": "mysqldump -u root -p --all-databases > /backup/mysql_backup_$(date +%Y%m%d).sql",
                    "impact": "medium",
                    "urgency": "medium",
                    "risk": "low",
                }
            )
        elif target_db == "postgresql":
            backup_actions.append(
                {
                    "description": "PostgreSQL 데이터베이스 백업",
                    "command": "pg_dumpall -U postgres > /backup/postgresql_backup_$(date +%Y%m%d).sql",
                    "impact": "medium",
                    "urgency": "medium",
                    "risk": "low",
                }
            )
        elif target_db == "mongodb":
            backup_actions.append(
                {
                    "description": "MongoDB 데이터베이스 백업",
                    "command": "mongodump --out /backup/mongodb_backup_$(date +%Y%m%d)",
                    "impact": "medium",
                    "urgency": "medium",
                    "risk": "low",
                }
            )

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.MAINTENANCE,
            summary=f"{target_db} 데이터베이스 백업 계획 수립",
            actions=backup_actions,
            recommendations=[f"{target_db} 백업이 /backup 디렉토리에 저장됩니다"],
        )

    async def _monitor_database(self, query: str) -> AgentResponse:
        """데이터베이스 모니터링."""
        # 가상의 모니터링 메트릭
        metrics = {
            "connection_count": 45,
            "query_per_second": 12.3,
            "slow_queries": 2,
            "disk_usage": "67%",
            "memory_usage": "54%",
        }

        warnings = []
        if metrics["slow_queries"] > 5:
            warnings.append("느린 쿼리가 많이 발생하고 있습니다")

        if float(metrics["disk_usage"].replace("%", "")) > 80:
            warnings.append("디스크 사용량이 높습니다")

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.MONITORING,
            summary="데이터베이스 상태 모니터링 완료",
            metrics=metrics,
            warnings=warnings,
            recommendations=["정기적인 성능 점검을 권장합니다"] if warnings else [],
        )

    async def _restore_database(self, query: str) -> AgentResponse:
        """데이터베이스 복원."""
        restore_actions = [
            {
                "description": "데이터베이스 복원 (주의: 기존 데이터 덮어쓰기)",
                "command": "mysql -u root -p < /backup/latest_backup.sql",
                "impact": "high",
                "urgency": "high",
                "risk": "high",
            }
        ]

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.MAINTENANCE,
            summary="데이터베이스 복원 계획 수립",
            actions=restore_actions,
            warnings=["복원 작업은 기존 데이터를 덮어씁니다. 신중히 진행하세요."],
            recommendations=["복원 전 현재 데이터를 백업하는 것을 권장합니다"],
        )

    async def _optimize_database(self, query: str) -> AgentResponse:
        """데이터베이스 최적화."""
        optimization_actions = [
            {
                "description": "테이블 인덱스 최적화",
                "command": "mysqlcheck -u root -p --optimize --all-databases",
                "impact": "high",
                "urgency": "medium",
                "risk": "low",
            },
            {
                "description": "쿼리 캐시 최적화",
                "command": 'mysql -u root -p -e "FLUSH QUERY CACHE;"',
                "impact": "medium",
                "urgency": "low",
                "risk": "low",
            },
        ]

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.OPTIMIZATION,
            summary="데이터베이스 최적화 계획 수립",
            actions=optimization_actions,
            recommendations=["최적화 작업은 시스템 사용량이 적은 시간에 수행하세요"],
        )


class SystemMonitorAgent(BaseAgent):
    """시스템 모니터링 전문 에이전트.

    CPU, 메모리, 디스크 사용량 등 시스템 리소스를 모니터링합니다.
    """

    def __init__(self):
        super().__init__(
            "system_monitor_agent", [TaskType.MONITORING, TaskType.ANALYSIS]
        )

    async def process(self, query: str, context: dict = None) -> AgentResponse:
        """시스템 모니터링 요청 처리."""
        query.lower()

        # 가상의 시스템 메트릭
        system_metrics = {
            "cpu_usage": "34%",
            "memory_usage": "67%",
            "disk_usage": "82%",
            "load_average": "1.23",
            "uptime": "15 days",
            "network_rx": "45.2 MB/s",
            "network_tx": "12.8 MB/s",
        }

        warnings = []
        recommendations = []

        # 임계치 확인
        if float(system_metrics["memory_usage"].replace("%", "")) > 80:
            warnings.append("메모리 사용량이 높습니다")
            recommendations.append("불필요한 프로세스를 종료하거나 메모리를 추가하세요")

        if float(system_metrics["disk_usage"].replace("%", "")) > 80:
            warnings.append("디스크 사용량이 높습니다")
            recommendations.append("불필요한 파일을 삭제하거나 디스크를 확장하세요")

        status = "warning" if warnings else "success"

        return AgentResponse(
            status=status,
            agent_name=self.name,
            task_type=TaskType.MONITORING,
            summary="시스템 상태 모니터링 완료",
            metrics=system_metrics,
            warnings=warnings,
            recommendations=recommendations,
        )


async def demo_basic_automation():
    """기본 자동화 시스템 데모."""
    print("🤖 기본 자동화 시스템 데모를 시작합니다...")

    # 1. 시스템 초기화
    orchestrator = AgentOrchestrator()
    ExecutionEngine()

    # 2. 에이전트 등록
    orchestrator.register_agent(WebServiceAgent())
    orchestrator.register_agent(DatabaseAgent())
    orchestrator.register_agent(SystemMonitorAgent())

    print(f"✅ {len(orchestrator.agents)}개 에이전트가 등록되었습니다")

    # 3. 테스트 쿼리들
    test_queries = [
        "웹서비스 상태를 확인해줘",
        "데이터베이스 백업을 수행해줘",
        "시스템 리소스 사용량을 모니터링해줘",
        "nginx 서비스를 재시작해줘",
        "MySQL 데이터베이스를 최적화해줘",
    ]

    # 4. 각 쿼리 처리 테스트
    for i, query in enumerate(test_queries, 1):
        print(f"\n🔍 테스트 {i}: {query}")
        print("-" * 50)

        try:
            # 쿼리 처리
            result = await orchestrator.process(query, execute=False)  # dry run

            print(f"상태: {result['status']}")
            print(f"참여 에이전트: {', '.join(result['involved_agents'])}")

            if result["response"]:
                print("응답:")
                # 간단한 마크다운 렌더링
                lines = result["response"].split("\n")
                for line in lines:
                    if line.startswith("##"):
                        print(f"  {line}")
                    elif line.startswith("-"):
                        print(f"    {line}")
                    elif line and not line.startswith("#"):
                        print(f"  {line}")

            # 에이전트 개별 응답 요약
            if result.get("agent_responses"):
                print("\n에이전트 응답 요약:")
                for agent_resp in result["agent_responses"]:
                    agent_name = agent_resp.get("agent_name", "unknown")
                    summary = agent_resp.get("summary", "No summary")
                    print(f"  • {agent_name}: {summary}")

                    # 권장사항이 있으면 표시
                    recommendations = agent_resp.get("recommendations", [])
                    if recommendations:
                        print(f"    권장사항: {len(recommendations)}개")

                    # 액션이 있으면 표시
                    actions = agent_resp.get("actions", [])
                    if actions:
                        print(f"    실행 계획: {len(actions)}개 단계")

        except Exception as e:
            print(f"❌ 오류 발생: {str(e)}")

    # 5. 통계 출력
    print("\n📊 시스템 통계:")
    stats = orchestrator.get_orchestrator_stats()
    print(f"  총 요청 수: {stats['total_requests']}")
    print(f"  성공률: {stats['success_rate']:.1%}")
    print(f"  등록된 에이전트: {stats['registered_agents']}개")

    print("\n에이전트별 통계:")
    for agent_stat in stats["agent_stats"]:
        name = agent_stat["name"]
        requests = agent_stat["request_count"]
        success_rate = agent_stat["success_rate"]
        print(f"  • {name}: {requests}회 요청, {success_rate:.1%} 성공률")


async def demo_execution_with_plan():
    """실행 계획과 함께 하는 데모."""
    print("\n🚀 실행 계획 데모를 시작합니다...")

    orchestrator = AgentOrchestrator()
    execution_engine = ExecutionEngine()

    # 에이전트 등록
    orchestrator.register_agent(DatabaseAgent())

    # 권장사항 생성
    recommendation = Recommendation(
        title="일일 데이터베이스 백업",
        description="MySQL 데이터베이스의 일일 백업을 수행합니다",
        commands=[
            "mkdir -p /backup/$(date +%Y%m%d)",
            "mysqldump -u root --all-databases > /backup/$(date +%Y%m%d)/mysql_backup.sql",
            "gzip /backup/$(date +%Y%m%d)/mysql_backup.sql",
            "echo 'Backup completed successfully'",
        ],
        priority=Priority.HIGH,
        category="database_maintenance",
    )

    print("📋 실행 계획 생성 중...")
    plan = await execution_engine.create_execution_plan([recommendation])

    print(f"✅ 실행 계획 생성 완료: {plan.name}")
    print(f"   단계 수: {len(plan.steps)}")
    print(f"   예상 소요 시간: {plan.estimated_duration}초")

    # Dry run 실행
    print("\n🔄 Dry run 실행 중...")
    result = await execution_engine.execute_plan(plan, dry_run=True)

    print(f"Dry run 결과: {result['status']}")
    print(f"완료된 단계: {result['completed_steps']}/{result['total_steps']}")

    for i, step_result in enumerate(result["results"], 1):
        status = step_result["status"]
        print(f"  단계 {i}: {status}")


async def demo_interactive_cli():
    """대화형 CLI 데모."""
    print("\n💬 대화형 CLI 데모를 시작합니다...")
    print("(실제로는 대화형 모드로 실행됩니다)")

    # 시스템 설정
    orchestrator = AgentOrchestrator()
    execution_engine = ExecutionEngine()

    # 에이전트 등록
    orchestrator.register_agent(WebServiceAgent())
    orchestrator.register_agent(DatabaseAgent())
    orchestrator.register_agent(SystemMonitorAgent())

    # CLI 인터페이스 생성 (basic 모드로 데모)
    create_cli_interface("basic", orchestrator, execution_engine)

    print("CLI 준비 완료!")
    print("실제 사용 시에는 다음과 같이 시작할 수 있습니다:")
    print("  python basic_automation.py --interactive")


async def main():
    """메인 함수."""
    print("🎯 Agent-Based Automation System - Basic Example")
    print("=" * 60)

    # 기본 데모 실행
    await demo_basic_automation()

    # 실행 계획 데모
    await demo_execution_with_plan()

    # CLI 데모 (실제로는 실행하지 않음)
    await demo_interactive_cli()

    print("\n✨ 모든 데모가 완료되었습니다!")
    print("\n다음 단계:")
    print("1. 실제 환경에 맞게 에이전트 로직을 수정하세요")
    print("2. 필요한 도구들을 추가로 구현하세요")
    print("3. --interactive 옵션으로 대화형 모드를 사용해보세요")


if __name__ == "__main__":
    # 명령행 인수 확인
    if len(sys.argv) > 1 and sys.argv[1] == "--interactive":
        # 대화형 모드
        async def run_interactive():
            orchestrator = AgentOrchestrator()
            execution_engine = ExecutionEngine()

            orchestrator.register_agent(WebServiceAgent())
            orchestrator.register_agent(DatabaseAgent())
            orchestrator.register_agent(SystemMonitorAgent())

            cli = create_cli_interface("basic", orchestrator, execution_engine)
            await cli.start()

        asyncio.run(run_interactive())
    else:
        # 데모 모드
        asyncio.run(main())
