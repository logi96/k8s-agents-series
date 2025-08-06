# tests/conftest.py
"""K8s Intelligent Operations System - Test Configuration & Common Fixtures.

공통 pytest 설정, fixtures, mocking utilities를 제공합니다.
"""

import asyncio
import time
import uuid
from unittest.mock import AsyncMock, Mock

import pytest
import structlog

# ============================================================================
# Pytest Configuration & Hooks
# ============================================================================


def pytest_configure(config):
    """Pytest 초기 설정."""
    # 커스텀 마커 등록
    config.addinivalue_line(
        "markers", "integration: Integration tests requiring MCP servers"
    )
    config.addinivalue_line("markers", "e2e: End-to-end tests requiring K8s cluster")
    config.addinivalue_line("markers", "performance: Performance and load tests")
    config.addinivalue_line("markers", "teamA: TeamA (Critical Path) specific tests")
    config.addinivalue_line("markers", "teamB: TeamB (Security) specific tests")
    config.addinivalue_line("markers", "teamC: TeamC (Deployment) specific tests")


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item):
    """테스트 시작 시간 기록 (성능 모니터링)."""
    item.start_time = time.time()


@pytest.hookimpl(trylast=True)
def pytest_runtest_teardown(item):
    """테스트 실행 시간 수집 및 경고."""
    duration = time.time() - item.start_time
    if duration > 30:  # 30초 초과 시 경고
        print(f"\n⚠️  Slow test detected: {item.nodeid} took {duration:.2f}s")


# ============================================================================
# Logging Configuration
# ============================================================================


@pytest.fixture(scope="session", autouse=True)
def configure_test_logging():
    """테스트용 구조화된 로깅 설정."""
    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="ISO"),
            structlog.processors.add_log_level,
            structlog.dev.ConsoleRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(20),  # INFO level
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


# ============================================================================
# MCP Client Mocking Fixtures
# ============================================================================


@pytest.fixture
def mock_mcp_clients():
    """모든 MCP 클라이언트의 Mock 객체 생성.

    Returns:
        Dict[str, Mock]: MCP 클라이언트 이름별 Mock 객체

    """
    return {
        "kom": Mock(spec=["call_tool", "health_check"]),
        "prometheus": Mock(spec=["call_tool", "health_check"]),
        "kubescape": Mock(spec=["call_tool", "health_check"]),
        "argocd": Mock(spec=["call_tool", "health_check"]),
        "fluentbit": Mock(spec=["call_tool", "health_check"]),
        "opa": Mock(spec=["call_tool", "health_check"]),
    }


@pytest.fixture
def mock_kom_mcp_client():
    """KOM MCP 클라이언트 전용 Mock (TeamA 핵심)."""
    mock_client = Mock()
    mock_client.call_tool = AsyncMock()
    mock_client.health_check = AsyncMock(return_value={"status": "healthy"})

    # 기본 응답 설정
    mock_client.call_tool.return_value = {
        "status": "success",
        "data": {
            "pods": [
                {"name": "test-pod", "namespace": "default", "cpu_usage": 75.5},
                {"name": "high-cpu-pod", "namespace": "default", "cpu_usage": 95.2},
            ]
        },
    }

    return mock_client


# TODO: Phase 2에서 구현 예정
# @pytest.fixture
# def mock_prometheus_mcp_client():
#     """Prometheus MCP 클라이언트 전용 Mock (Phase 2 계획)."""
#     mock_client = Mock()
#     mock_client.call_tool = AsyncMock()
#     mock_client.health_check = AsyncMock(return_value={"status": "healthy"})
#
#     # 기본 메트릭 응답
#     mock_client.call_tool.return_value = {
#         "status": "success",
#         "data": {
#             "metrics": [
#                 {
#                     "metric": {"__name__": "cpu_usage", "pod": "test-pod"},
#                     "values": [[1640995200, "75.5"], [1640995260, "80.2"]],
#                 }
#             ]
#         },
#     }
#
#     return mock_client


@pytest.fixture
def mock_kubescape_mcp_client():
    """Kubescape MCP 클라이언트 전용 Mock (TeamB 보안 스캔)."""
    mock_client = Mock()
    mock_client.call_tool = AsyncMock()
    mock_client.health_check = AsyncMock(return_value={"status": "healthy"})

    # 기본 취약점 스캔 응답
    mock_client.call_tool.return_value = {
        "status": "success",
        "data": {
            "vulnerabilities": [
                {
                    "cve": "CVE-2023-1234",
                    "severity": "CRITICAL",
                    "score": 9.8,
                    "description": "Remote code execution vulnerability",
                    "fixed_version": "1.2.3",
                },
                {
                    "cve": "CVE-2023-5678",
                    "severity": "HIGH",
                    "score": 7.5,
                    "description": "SQL injection vulnerability",
                    "fixed_version": "1.2.4",
                },
            ]
        },
    }

    return mock_client


@pytest.fixture
def mock_argocd_mcp_client():
    """ArgoCD MCP 클라이언트 전용 Mock (TeamC 배포 관리)."""
    mock_client = Mock()
    mock_client.call_tool = AsyncMock()
    mock_client.health_check = AsyncMock(return_value={"status": "healthy"})

    # 기본 배포 상태 응답
    mock_client.call_tool.return_value = {
        "status": "success",
        "data": {
            "applications": [
                {
                    "name": "test-app",
                    "namespace": "argocd",
                    "health": "Healthy",
                    "sync_status": "Synced",
                    "revision": "abc123",
                }
            ]
        },
    }

    return mock_client


# TODO: Phase 3에서 구현 예정
# @pytest.fixture
# def mock_fluentbit_mcp_client():
#     """FluentBit MCP 클라이언트 전용 Mock (Phase 3 계획)."""
#     mock_client = Mock()
#     mock_client.call_tool = AsyncMock()
#     mock_client.health_check = AsyncMock(return_value={"status": "healthy"})
#
#     # 기본 로그 분석 응답
#     mock_client.call_tool.return_value = {
#         "status": "success",
#         "data": {
#             "logs": [
#                 {
#                     "timestamp": "2024-01-01T10:00:00Z",
#                     "level": "ERROR",
#                     "pod": "test-pod",
#                     "message": "Connection timeout to database",
#                     "namespace": "default",
#                 },
#                 {
#                     "timestamp": "2024-01-01T10:01:00Z",
#                     "level": "WARN",
#                     "pod": "test-pod",
#                     "message": "Retry attempt 3/5",
#                     "namespace": "default",
#                 },
#             ]
#         },
#     }
#
#     return mock_client


# ============================================================================
# Base Agent Mocking (For Team Independence)
# ============================================================================


@pytest.fixture
def mock_base_agent():
    """BaseAgent Mock (TeamB/C 독립 개발용).

    TeamA가 BaseAgent를 완성하기 전까지 TeamB/C가 사용할 Mock
    """
    mock_agent = Mock()
    mock_agent.process = AsyncMock()
    mock_agent.health_check = AsyncMock(
        return_value={
            "status": "healthy",
            "agent_type": "mock",
            "timestamp": int(time.time()),
        }
    )
    mock_agent.logger = Mock()
    mock_agent.mcp_clients = {}

    # 기본 응답 설정
    mock_agent.process.return_value = {
        "status": "success",
        "request_id": str(uuid.uuid4()),
        "results": {"mock": True, "message": "Mock response"},
    }

    return mock_agent


@pytest.fixture
def mock_master_orchestrator():
    """MasterOrchestrator Mock (TeamB/C 독립 개발용)."""
    mock_master = Mock()
    mock_master.classify_task = AsyncMock()
    mock_master.route_to_agent = AsyncMock()
    mock_master.register_agent = Mock()

    # 기본 분류 응답
    mock_master.classify_task.return_value = ["PERFORMANCE"]
    mock_master.route_to_agent.return_value = {
        "status": "success",
        "results": {"mock": True},
    }

    return mock_master


# ============================================================================
# K8s Resource Sample Data
# ============================================================================


@pytest.fixture
def sample_k8s_pods():
    """테스트용 K8s Pod 데이터 샘플."""
    return [
        {
            "metadata": {
                "name": "high-cpu-pod",
                "namespace": "default",
                "labels": {"app": "test-app", "version": "v1.0"},
            },
            "status": {"phase": "Running"},
            "metrics": {
                "cpu_usage": 90.0,
                "memory_usage": 512,
                "network_rx": 1024,
                "network_tx": 2048,
            },
        },
        {
            "metadata": {
                "name": "normal-pod",
                "namespace": "default",
                "labels": {"app": "test-app", "version": "v1.1"},
            },
            "status": {"phase": "Running"},
            "metrics": {
                "cpu_usage": 15.0,
                "memory_usage": 128,
                "network_rx": 256,
                "network_tx": 512,
            },
        },
        {
            "metadata": {
                "name": "error-pod",
                "namespace": "default",
                "labels": {"app": "problematic-app"},
            },
            "status": {"phase": "CrashLoopBackOff"},
            "metrics": {"cpu_usage": 0.0, "memory_usage": 64, "restart_count": 5},
        },
    ]


@pytest.fixture
def sample_vulnerabilities():
    """테스트용 보안 취약점 데이터 샘플 (TeamB)."""
    return [
        {
            "cve": "CVE-2023-1234",
            "severity": "CRITICAL",
            "score": 9.8,
            "vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
            "description": "Remote code execution in container runtime",
            "affected_packages": ["containerd", "runc"],
            "fixed_version": "1.6.15",
            "references": [
                "https://cve.mitre.org/cgi-bin/cvename.cgi?name=CVE-2023-1234"
            ],
        },
        {
            "cve": "CVE-2023-5678",
            "severity": "HIGH",
            "score": 7.5,
            "vector": "CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N",
            "description": "Information disclosure in Kubernetes API server",
            "affected_packages": ["kubernetes", "kube-apiserver"],
            "fixed_version": "1.28.4",
            "references": [
                "https://github.com/kubernetes/kubernetes/security/advisories"
            ],
        },
    ]


@pytest.fixture
def sample_deployment_status():
    """테스트용 배포 상태 데이터 샘플 (TeamC)."""
    return [
        {
            "name": "frontend-app",
            "namespace": "production",
            "health": "Healthy",
            "sync_status": "Synced",
            "revision": "abc123def456",
            "last_sync": "2024-01-01T10:00:00Z",
            "resources": [
                {"kind": "Deployment", "name": "frontend", "status": "Healthy"},
                {"kind": "Service", "name": "frontend-svc", "status": "Healthy"},
                {"kind": "Ingress", "name": "frontend-ing", "status": "Healthy"},
            ],
        },
        {
            "name": "backend-api",
            "namespace": "production",
            "health": "Progressing",
            "sync_status": "OutOfSync",
            "revision": "def456ghi789",
            "last_sync": "2024-01-01T09:45:00Z",
            "resources": [
                {"kind": "Deployment", "name": "backend", "status": "Progressing"},
                {"kind": "Service", "name": "backend-svc", "status": "Healthy"},
            ],
        },
    ]


@pytest.fixture
def sample_log_entries():
    """테스트용 로그 엔트리 샘플 (TeamC)."""
    return [
        {
            "timestamp": "2024-01-01T10:00:00.123Z",
            "level": "ERROR",
            "pod": "backend-api-abc123",
            "container": "api-server",
            "namespace": "production",
            "message": "Database connection timeout after 30s",
            "source": "app.database.connection",
            "stack_trace": "ConnectionTimeoutError: timeout at line 42",
        },
        {
            "timestamp": "2024-01-01T10:00:01.456Z",
            "level": "WARN",
            "pod": "backend-api-abc123",
            "container": "api-server",
            "namespace": "production",
            "message": "Retrying database connection (attempt 2/5)",
            "source": "app.database.retry",
        },
        {
            "timestamp": "2024-01-01T10:00:05.789Z",
            "level": "INFO",
            "pod": "backend-api-abc123",
            "container": "api-server",
            "namespace": "production",
            "message": "Database connection restored successfully",
            "source": "app.database.connection",
        },
    ]


# ============================================================================
# Performance Testing Utilities
# ============================================================================


@pytest.fixture
def performance_monitor():
    """성능 테스트 모니터링 유틸리티."""

    class PerformanceMonitor:
        def __init__(self):
            self.start_time = None
            self.end_time = None

        def start(self):
            self.start_time = time.time()

        def stop(self):
            self.end_time = time.time()

        @property
        def duration(self):
            if self.start_time and self.end_time:
                return self.end_time - self.start_time
            return None

        def assert_response_time(self, max_seconds: float):
            """응답 시간 검증."""
            assert self.duration is not None, "Performance monitor not completed"
            assert (
                self.duration < max_seconds
            ), f"Response time {self.duration:.2f}s exceeds {max_seconds}s"

    return PerformanceMonitor()


@pytest.fixture
def concurrent_requests():
    """동시 요청 테스트 헬퍼."""

    async def _concurrent_requests(coro_func, count: int = 10):
        """동시에 여러 코루틴 실행."""
        tasks = [coro_func() for _ in range(count)]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # 성공/실패 분리
        successes = [r for r in results if not isinstance(r, Exception)]
        failures = [r for r in results if isinstance(r, Exception)]

        return {
            "successes": successes,
            "failures": failures,
            "success_rate": len(successes) / len(results) * 100,
        }

    return _concurrent_requests


# ============================================================================
# Team-Specific Test Helpers
# ============================================================================


@pytest.fixture
def team_a_test_queries():
    """TeamA 테스트용 한국어/영어 쿼리 모음."""
    return {
        "performance": [
            "CPU 사용률 확인해줘",
            "메모리 사용량이 높은 Pod를 찾아줘",
            "Show me high CPU usage pods",
            "네트워크 대역폭 분석해줘",
        ],
        "cost": [
            "비용 최적화 방안 알려줘",
            "가장 비싼 리소스 찾아줘",
            "Cost optimization recommendations",
            "리소스 사용량 대비 비용 분석",
        ],
    }


@pytest.fixture
def team_b_security_scenarios():
    """TeamB 보안 테스트 시나리오."""
    return {
        "vulnerability_scan": {
            "query": "컨테이너 취약점 스캔해줘",
            "expected_cves": ["CVE-2023-1234", "CVE-2023-5678"],
            "severity_threshold": "HIGH",
        },
        "policy_check": {
            "query": "보안 정책 준수 확인해줘",
            "policies": ["pod-security-standards", "network-policies"],
            "compliance_threshold": 80.0,
        },
    }


@pytest.fixture
def team_c_deployment_scenarios():
    """TeamC 배포 테스트 시나리오."""
    return {
        "deployment_status": {
            "query": "배포 상태 확인해줘",
            "apps": ["frontend-app", "backend-api"],
            "expected_health": "Healthy",
        },
        "log_analysis": {
            "query": "에러 로그 분석해줘",
            "time_range": "1h",
            "log_levels": ["ERROR", "WARN"],
            "expected_patterns": ["timeout", "connection", "retry"],
        },
    }


# ============================================================================
# Environment & Configuration
# ============================================================================


@pytest.fixture(scope="session")
def test_environment():
    """테스트 환경 설정."""
    return {
        "mcp_servers": {
            "kom": "http://localhost:50051",
            "prometheus": "http://localhost:50052",
            "kubescape": "http://localhost:50053",
            "argocd": "http://localhost:50054",
            "fluentbit": "http://localhost:50055",
        },
        "k8s_config": {
            "cluster_name": "test-cluster",
            "namespace": "test-namespace",
            "context": "kind-test-cluster",
        },
        "quality_thresholds": {
            "coverage_minimum": 80.0,
            "response_time_max": 3.0,
            "success_rate_min": 95.0,
        },
    }


# ============================================================================
# Cleanup & Teardown
# ============================================================================


@pytest.fixture(autouse=True)
def cleanup_after_test():
    """각 테스트 후 정리 작업."""
    yield
    # 테스트 후 정리 로직 (필요시)
    pass


@pytest.fixture(scope="session", autouse=True)
def session_cleanup():
    """세션 종료 시 정리 작업."""
    yield
    # 전체 세션 후 정리 로직 (필요시)
    print("\n🧹 Test session cleanup completed")
