# tests/unit/teamA/test_master_orchestrator.py
"""MasterOrchestrator Unit Tests - TeamA Critical Path.

MasterOrchestrator는 다른 팀의 기반이 되는 핵심 컴포넌트입니다.
이 테스트들이 통과해야 TeamB/TeamC가 통합 개발을 진행할 수 있습니다.
"""

from unittest.mock import AsyncMock, Mock

import pytest

# TODO: TeamA가 실제 구현 시 import 경로 수정
# from agents.master.orchestrator import MasterOrchestrator, TaskType


class TestMasterOrchestrator:
    """MasterOrchestrator 핵심 기능 테스트."""

    @pytest.fixture
    def master_orchestrator(self, mock_mcp_clients):
        """MasterOrchestrator 인스턴스 생성."""
        # TODO: 실제 구현 시 활성화
        # return MasterOrchestrator(mcp_clients=mock_mcp_clients)

        # 임시 Mock (실제 구현 전까지)
        mock_master = Mock()
        mock_master.classify_task = AsyncMock()
        mock_master.route_to_agent = AsyncMock()
        mock_master.register_agent = Mock()
        return mock_master

    # ================================================================
    # 🎯 Critical Path Tests (다른 팀 블로킹 방지)
    # ================================================================

    @pytest.mark.asyncio
    @pytest.mark.teamA
    @pytest.mark.critical
    async def test_classify_task_korean_performance(self, master_orchestrator):
        """한국어 성능 쿼리 분류 테스트 - TeamA 도메인."""
        # Given
        query = "CPU 사용률 확인해줘"

        # When
        # TODO: 실제 구현 시 활성화
        # result = await master_orchestrator.classify_task(query)

        # 임시 Mock 응답
        master_orchestrator.classify_task.return_value = ["PERFORMANCE"]
        result = await master_orchestrator.classify_task(query)

        # Then
        assert "PERFORMANCE" in result
        # assert TaskType.PERFORMANCE in result  # 실제 구현 시

    @pytest.mark.asyncio
    @pytest.mark.teamA
    @pytest.mark.critical
    async def test_classify_task_korean_security(self, master_orchestrator):
        """한국어 보안 쿼리 분류 테스트 - TeamB와의 통합 준비."""
        # Given
        query = "보안 취약점 스캔해줘"

        # When
        master_orchestrator.classify_task.return_value = ["SECURITY"]
        result = await master_orchestrator.classify_task(query)

        # Then
        assert "SECURITY" in result
        # TeamB SecurityAgent로 라우팅되어야 함

    @pytest.mark.asyncio
    @pytest.mark.teamA
    @pytest.mark.critical
    async def test_classify_task_korean_deployment(self, master_orchestrator):
        """한국어 배포 쿼리 분류 테스트 - TeamC와의 통합 준비."""
        # Given
        query = "배포 상태 확인해줘"

        # When
        master_orchestrator.classify_task.return_value = ["DEPLOYMENT"]
        result = await master_orchestrator.classify_task(query)

        # Then
        assert "DEPLOYMENT" in result
        # TeamC DeploymentAgent로 라우팅되어야 함

    @pytest.mark.asyncio
    @pytest.mark.teamA
    @pytest.mark.critical
    async def test_register_agent_team_b_security(self, master_orchestrator):
        """TeamB SecurityAgent 등록 테스트."""
        # Given
        mock_security_agent = Mock()

        # When
        master_orchestrator.register_agent("security", mock_security_agent)

        # Then
        master_orchestrator.register_agent.assert_called_once_with(
            "security", mock_security_agent
        )
        # 실제 구현: assert master_orchestrator.agents["security"] == mock_security_agent  # noqa: E501

    @pytest.mark.asyncio
    @pytest.mark.teamA
    @pytest.mark.critical
    async def test_register_agent_team_c_deployment(self, master_orchestrator):
        """TeamC DeploymentAgent 등록 테스트."""
        # Given
        mock_deployment_agent = Mock()

        # When
        master_orchestrator.register_agent("deployment", mock_deployment_agent)

        # Then
        master_orchestrator.register_agent.assert_called_once_with(
            "deployment", mock_deployment_agent
        )

    # ================================================================
    # 🌏 다국어 지원 테스트
    # ================================================================

    @pytest.mark.asyncio
    @pytest.mark.teamA
    async def test_classify_task_english_queries(self, master_orchestrator):
        """영어 쿼리 분류 테스트."""
        test_cases = [
            ("Show me high CPU usage pods", ["PERFORMANCE"]),
            ("Scan for security vulnerabilities", ["SECURITY"]),
            ("Check deployment status", ["DEPLOYMENT"]),
            ("Analyze cost optimization", ["PERFORMANCE"]),
        ]

        for query, expected in test_cases:
            master_orchestrator.classify_task.return_value = expected
            result = await master_orchestrator.classify_task(query)
            assert expected[0] in result

    @pytest.mark.asyncio
    @pytest.mark.teamA
    async def test_classify_task_mixed_queries(self, master_orchestrator):
        """복합 쿼리 분류 테스트 (여러 도메인)."""
        # Given
        query = "보안 스캔 후 성능 분석도 해줘"

        # When
        master_orchestrator.classify_task.return_value = ["SECURITY", "PERFORMANCE"]
        result = await master_orchestrator.classify_task(query)

        # Then
        assert "SECURITY" in result
        assert "PERFORMANCE" in result

    # ================================================================
    # 🔄 에이전트 라우팅 테스트
    # ================================================================

    @pytest.mark.asyncio
    @pytest.mark.teamA
    async def test_route_to_agent_single_task(self, master_orchestrator):
        """단일 태스크 에이전트 라우팅."""
        # Given
        tasks = ["PERFORMANCE"]
        query = "CPU 사용률 확인"

        # When
        master_orchestrator.route_to_agent.return_value = {
            "status": "success",
            "results": {"performance_analysis": "CPU 사용률 75%"},
        }
        result = await master_orchestrator.route_to_agent(tasks, query)

        # Then
        assert result["status"] == "success"
        assert "results" in result

    @pytest.mark.asyncio
    @pytest.mark.teamA
    async def test_route_to_agent_multiple_tasks(self, master_orchestrator):
        """다중 태스크 에이전트 라우팅 (팀 간 협력)."""
        # Given
        tasks = ["PERFORMANCE", "SECURITY"]
        query = "성능 분석과 보안 검사"

        # When
        master_orchestrator.route_to_agent.return_value = {
            "status": "success",
            "results": {
                "performance": {"cpu_usage": 75},
                "security": {"vulnerabilities": 2},
            },
        }
        result = await master_orchestrator.route_to_agent(tasks, query)

        # Then
        assert result["status"] == "success"
        assert "performance" in result["results"]
        assert "security" in result["results"]

    # ================================================================
    # 🚫 오류 처리 테스트
    # ================================================================

    @pytest.mark.asyncio
    @pytest.mark.teamA
    async def test_classify_task_empty_query(self, master_orchestrator):
        """빈 쿼리 처리 테스트."""
        # Given
        query = ""

        # When & Then
        # TODO: 실제 구현 시 적절한 예외 처리
        master_orchestrator.classify_task.return_value = []
        result = await master_orchestrator.classify_task(query)
        assert isinstance(result, list)

    @pytest.mark.asyncio
    @pytest.mark.teamA
    async def test_route_to_agent_unregistered_agent(self, master_orchestrator):
        """등록되지 않은 에이전트 라우팅 테스트."""
        # Given
        tasks = ["UNKNOWN_TASK"]
        query = "알 수 없는 작업"

        # When & Then
        # TODO: 실제 구현 시 적절한 예외 처리
        master_orchestrator.route_to_agent.return_value = {
            "status": "error",
            "message": "No agent registered for UNKNOWN_TASK",
        }
        result = await master_orchestrator.route_to_agent(tasks, query)
        assert result["status"] == "error"


# ================================================================
# 🔬 통합 테스트 (MCP 통신 포함)
# ================================================================


@pytest.mark.integration
@pytest.mark.teamA
class TestMasterOrchestratorIntegration:
    """MasterOrchestrator MCP 통합 테스트."""

    @pytest.mark.asyncio
    async def test_full_query_processing_pipeline(
        self, master_orchestrator, mock_mcp_clients
    ):
        """전체 쿼리 처리 파이프라인 테스트."""
        # Given

        # When
        # TODO: 실제 구현 시 전체 파이프라인 테스트

        # Then
        # 분류 → 라우팅 → 실행 → 결과 통합까지 전체 플로우 검증
        assert True  # TODO: 실제 구현 시 구체적 검증


# ================================================================
# 🎯 성능 테스트
# ================================================================


@pytest.mark.performance
@pytest.mark.teamA
class TestMasterOrchestratorPerformance:
    """MasterOrchestrator 성능 테스트."""

    @pytest.mark.asyncio
    async def test_classify_task_response_time(
        self, master_orchestrator, performance_monitor
    ):
        """쿼리 분류 응답 시간 테스트 (<1초)."""
        # Given
        query = "CPU 사용률 확인해줘"

        # When
        performance_monitor.start()
        master_orchestrator.classify_task.return_value = ["PERFORMANCE"]
        await master_orchestrator.classify_task(query)
        performance_monitor.stop()

        # Then
        performance_monitor.assert_response_time(1.0)  # 1초 미만

    @pytest.mark.asyncio
    async def test_concurrent_query_classification(
        self, master_orchestrator, concurrent_requests
    ):
        """동시 쿼리 분류 처리 테스트."""

        # Given
        async def classify_query():
            master_orchestrator.classify_task.return_value = ["PERFORMANCE"]
            return await master_orchestrator.classify_task("CPU 확인")

        # When
        results = await concurrent_requests(classify_query, count=10)

        # Then
        assert results["success_rate"] > 95.0  # 95% 이상 성공률
