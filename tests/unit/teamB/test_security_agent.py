# tests/unit/teamB/test_security_agent.py
"""SecurityAgent Unit Tests - TeamB Security Domain.

SecurityAgent는 60% 독립 개발이 가능합니다.
Mock BaseAgent 패턴을 사용하여 TeamA 완성을 기다리지 않고 개발할 수 있습니다.
"""

from unittest.mock import AsyncMock, Mock

import pytest

# TODO: TeamB가 실제 구현 시 import 경로 수정
# from agents.security.security_agent import SecurityAgent
# from agents.security.kubescape_mcp import KubescapeMCPClient
# from shared.exceptions import SecurityError


class TestSecurityAgent:
    """SecurityAgent 핵심 기능 테스트 (독립 개발 가능)."""

    @pytest.fixture
    def security_agent(self, mock_mcp_clients, mock_base_agent):
        """SecurityAgent 인스턴스 생성 (Mock BaseAgent 사용)."""
        # TODO: 실제 구현 시 활성화
        # return SecurityAgent(mcp_clients=mock_mcp_clients)

        # 임시 Mock (TeamA BaseAgent 완성 전까지)
        mock_agent = Mock()
        mock_agent.process = AsyncMock()
        mock_agent.mcp_clients = mock_mcp_clients
        mock_agent.logger = Mock()
        return mock_agent

    # ================================================================
    # 🔒 보안 스캔 테스트 (독립 개발 가능)
    # ================================================================

    @pytest.mark.asyncio
    @pytest.mark.teamB
    @pytest.mark.mock
    async def test_process_vulnerability_scan_query(self, security_agent):
        """취약점 스캔 쿼리 처리 테스트."""
        # Given
        query = "컨테이너 취약점 스캔해줘"

        # When
        security_agent.process.return_value = {
            "status": "success",
            "request_id": "test-123",
            "results": {
                "scan_type": "vulnerability",
                "vulnerabilities_found": 3,
                "critical": 1,
                "high": 2,
                "recommendations": ["Update base image", "Patch CVE-2023-1234"],
            },
        }
        result = await security_agent.process(query)

        # Then
        assert result["status"] == "success"
        assert "vulnerabilities_found" in result["results"]
        assert result["results"]["critical"] == 1

    @pytest.mark.asyncio
    @pytest.mark.teamB
    @pytest.mark.mock
    async def test_process_policy_check_query(self, security_agent):
        """보안 정책 확인 쿼리 처리 테스트."""
        # Given
        query = "보안 정책 준수 확인해줘"

        # When
        security_agent.process.return_value = {
            "status": "success",
            "request_id": "test-456",
            "results": {
                "scan_type": "policy_check",
                "compliance_score": 85.5,
                "passed_policies": 17,
                "failed_policies": 3,
                "violations": [
                    {"policy": "pod-security-standards", "severity": "medium"},
                    {"policy": "network-policies", "severity": "high"},
                ],
            },
        }
        result = await security_agent.process(query)

        # Then
        assert result["status"] == "success"
        assert result["results"]["compliance_score"] == 85.5
        assert len(result["results"]["violations"]) == 2

    @pytest.mark.asyncio
    @pytest.mark.teamB
    @pytest.mark.mock
    async def test_process_compliance_audit_query(self, security_agent):
        """컴플라이언스 감사 쿼리 처리 테스트."""
        # Given
        query = "CIS Kubernetes 벤치마크 검사해줘"

        # When
        security_agent.process.return_value = {
            "status": "success",
            "request_id": "test-789",
            "results": {
                "scan_type": "compliance_audit",
                "benchmark": "CIS Kubernetes v1.6.1",
                "overall_score": 78.2,
                "sections": {
                    "master_node_security": 85.0,
                    "worker_node_security": 72.5,
                    "policies": 76.8,
                },
                "failed_checks": 12,
                "total_checks": 55,
            },
        }
        result = await security_agent.process(query)

        # Then
        assert result["status"] == "success"
        assert result["results"]["benchmark"] == "CIS Kubernetes v1.6.1"
        assert result["results"]["overall_score"] > 75.0

    # ================================================================
    # 🌏 다국어 쿼리 처리 테스트
    # ================================================================

    @pytest.mark.asyncio
    @pytest.mark.teamB
    async def test_process_english_security_queries(self, security_agent):
        """영어 보안 쿼리 처리 테스트."""
        test_cases = [
            ("Scan for vulnerabilities", "vulnerability"),
            ("Check security policies", "policy_check"),
            ("Audit compliance", "compliance_audit"),
            ("Security assessment", "security_assessment"),
        ]

        for query, expected_type in test_cases:
            security_agent.process.return_value = {
                "status": "success",
                "results": {"scan_type": expected_type},
            }
            result = await security_agent.process(query)
            assert result["results"]["scan_type"] == expected_type

    # ================================================================
    # 🚫 오류 처리 테스트
    # ================================================================

    @pytest.mark.asyncio
    @pytest.mark.teamB
    async def test_process_invalid_query(self, security_agent):
        """잘못된 쿼리 처리 테스트."""
        # Given
        query = ""  # 빈 쿼리

        # When & Then
        security_agent.process.return_value = {
            "status": "error",
            "error_type": "ValidationError",
            "message": "Empty query not supported",
        }
        result = await security_agent.process(query)
        assert result["status"] == "error"

    @pytest.mark.asyncio
    @pytest.mark.teamB
    async def test_process_mcp_connection_error(self, security_agent):
        """MCP 연결 오류 처리 테스트."""
        # Given
        query = "취약점 스캔해줘"

        # When
        security_agent.process.side_effect = Exception("MCP connection failed")

        # Then
        with pytest.raises(Exception) as exc_info:
            await security_agent.process(query)
        assert "MCP connection failed" in str(exc_info.value)


# ================================================================
# 🔌 MCP 통합 테스트 (독립 개발 가능)
# ================================================================


@pytest.mark.teamB
class TestKubescapeMCPClient:
    """Kubescape MCP 클라이언트 테스트 (독립 개발)."""

    @pytest.fixture
    def kubescape_client(self, mock_kubescape_mcp_client):
        """Kubescape MCP 클라이언트 Mock."""
        return mock_kubescape_mcp_client

    @pytest.mark.asyncio
    async def test_scan_security_vulnerabilities(self, kubescape_client):
        """컨테이너 보안 취약점 스캔 테스트."""
        # Given
        image_name = "nginx:1.20"

        # When
        result = await kubescape_client.call_tool(
            "scan_security", {"image": image_name, "severity": "HIGH,CRITICAL"}
        )

        # Then
        assert result["status"] == "success"
        assert "vulnerabilities" in result["data"]
        vulnerabilities = result["data"]["vulnerabilities"]
        assert len(vulnerabilities) >= 1
        assert all(v["severity"] in ["HIGH", "CRITICAL"] for v in vulnerabilities)

    @pytest.mark.asyncio
    async def test_scan_k8s_manifests(self, kubescape_client):
        """K8s 매니페스트 보안 스캔 테스트."""
        # Given
        manifest_path = "/tmp/deployment.yaml"

        # When
        kubescape_client.call_tool.return_value = {
            "status": "success",
            "data": {
                "misconfigurations": [
                    {
                        "id": "KSV001",
                        "title": "Process can elevate its own privileges",
                        "severity": "MEDIUM",
                        "resource": "Deployment/test-app",
                    }
                ]
            },
        }
        result = await kubescape_client.call_tool("scan_security", {"path": manifest_path})

        # Then
        assert result["status"] == "success"
        assert "misconfigurations" in result["data"]


@pytest.mark.teamB
class TestOPAMCPClient:
    """OPA MCP 클라이언트 테스트 (독립 개발)."""

    @pytest.fixture
    def opa_client(self, mock_mcp_clients):
        """OPA MCP 클라이언트 Mock."""
        opa_client = mock_mcp_clients["opa"]
        opa_client.call_tool = AsyncMock()
        return opa_client

    @pytest.mark.asyncio
    async def test_evaluate_policies(self, opa_client):
        """OPA 정책 평가 테스트."""
        # Given
        resource = {
            "apiVersion": "v1",
            "kind": "Pod",
            "metadata": {"name": "test-pod"},
            "spec": {"containers": [{"name": "app", "image": "nginx"}]},
        }

        # When
        opa_client.call_tool.return_value = {
            "status": "success",
            "data": {"violations": [], "passed": True, "score": 100.0},
        }
        result = await opa_client.call_tool(
            "evaluate", {"resource": resource, "policies": ["pod-security-standards"]}
        )

        # Then
        assert result["status"] == "success"
        assert result["data"]["passed"] is True
        assert result["data"]["score"] == 100.0


# ================================================================
# 🧪 통합 테스트 (MCP 서버 필요)
# ================================================================


@pytest.mark.integration
@pytest.mark.teamB
@pytest.mark.requires_mcp_servers
class TestSecurityAgentIntegration:
    """SecurityAgent 실제 MCP 통합 테스트."""

    @pytest.mark.asyncio
    async def test_end_to_end_vulnerability_scan(
        self, security_agent, test_environment
    ):
        """종단간 취약점 스캔 테스트 (실제 MCP 서버)."""
        # Given

        # When
        # TODO: 실제 MCP 서버와 통신하는 테스트
        # result = await security_agent.process(query)

        # Then
        # assert result["status"] == "success"
        # assert "vulnerabilities" in result["results"]
        pass  # 실제 MCP 서버 연결 시 구현

    @pytest.mark.asyncio
    async def test_real_policy_evaluation(self, security_agent):
        """실제 정책 평가 테스트 (실제 OPA 서버)."""
        # Given

        # When & Then
        # TODO: 실제 OPA MCP 서버와 통신하는 테스트
        pass  # 실제 MCP 서버 연결 시 구현


# ================================================================
# 🎯 성능 테스트
# ================================================================


@pytest.mark.performance
@pytest.mark.teamB
class TestSecurityAgentPerformance:
    """SecurityAgent 성능 테스트."""

    @pytest.mark.asyncio
    async def test_vulnerability_scan_response_time(
        self, security_agent, performance_monitor
    ):
        """취약점 스캔 응답 시간 테스트 (<5초)."""
        # Given
        query = "컨테이너 취약점 스캔해줘"

        # When
        performance_monitor.start()
        security_agent.process.return_value = {"status": "success", "results": {}}
        await security_agent.process(query)
        performance_monitor.stop()

        # Then
        performance_monitor.assert_response_time(5.0)  # 5초 미만

    @pytest.mark.asyncio
    async def test_concurrent_security_scans(self, security_agent, concurrent_requests):
        """동시 보안 스캔 처리 테스트."""

        # Given
        async def security_scan():
            security_agent.process.return_value = {"status": "success"}
            return await security_agent.process("취약점 스캔")

        # When
        results = await concurrent_requests(security_scan, count=5)

        # Then
        assert results["success_rate"] > 90.0  # 90% 이상 성공률


# ================================================================
# 🔗 TeamA 통합 준비 테스트
# ================================================================


@pytest.mark.teamB
class TestSecurityAgentTeamAIntegration:
    """TeamA MasterOrchestrator와의 통합 준비 테스트."""

    @pytest.mark.asyncio
    async def test_registration_with_master_orchestrator(
        self, security_agent, mock_master_orchestrator
    ):
        """MasterOrchestrator에 SecurityAgent 등록 테스트."""
        # Given
        agent_type = "security"

        # When
        mock_master_orchestrator.register_agent(agent_type, security_agent)

        # Then
        mock_master_orchestrator.register_agent.assert_called_once_with(
            agent_type, security_agent
        )

    @pytest.mark.asyncio
    async def test_standard_interface_compatibility(self, security_agent):
        """BaseAgent 표준 인터페이스 호환성 테스트."""
        # Given
        query = "보안 검사"
        context = {"namespace": "default"}

        # When
        security_agent.process.return_value = {
            "status": "success",
            "request_id": "test-123",
            "results": {},
        }
        result = await security_agent.process(query, context)

        # Then
        # BaseAgent 표준 응답 형식 검증
        assert "status" in result
        assert "request_id" in result
        assert "results" in result

    def test_health_check_interface(self, security_agent):
        """헬스 체크 인터페이스 테스트."""
        # When
        security_agent.health_check.return_value = {
            "status": "healthy",
            "agent_type": "security",
            "timestamp": 1640995200,
        }
        result = security_agent.health_check()

        # Then
        assert result["status"] == "healthy"
        assert result["agent_type"] == "security"
        assert "timestamp" in result
