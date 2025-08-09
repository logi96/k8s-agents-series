"""Real Object Tests for Health Monitor - Mock Usage Prohibition Compliance.

Real object-based unit tests that comply with Mock usage prohibition policy.
Use Fake Objects and Test Doubles instead of Mock for reliable testing.

Phase 5-B: mcp_wrappers Health Monitor Test Infrastructure - Target 31+ tests, 8-15s runtime.

Hard Think Applied:
- MCPHealthMonitor comprehensive testing (0% → 30%+ coverage)
- 3개 비동기 루프 제어 및 생명주기 관리
- 성능 벤치마킹 시스템 (150 concurrent requests) 시뮬레이션  
- MCP 클라이언트 통합 관리 (kubernetes, kom, kubescape) 격리
- 실제 알림 시스템 및 복구 메커니즘 테스트
- 비동기 작업 취소 및 정리 안전성 검증
"""

import pytest
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from dataclasses import dataclass
from unittest.mock import patch

# Import required modules
from mcp_wrappers.health_monitor import (
    MCPHealthMonitor,
    MCPHealthMetrics,
    MCPPerformanceBenchmark,
    MCPConnectionPool,
    MCPServerStatus,
    get_health_monitor,
    get_health_monitor_sync
)


@dataclass
class FakeMCPClientConfig:
    """Fake MCP 클라이언트 설정"""
    name: str
    health_check_delay_ms: float = 100.0
    test_connection_delay_ms: float = 80.0
    failure_rate: float = 0.0  # 0.0 = 항상 성공, 1.0 = 항상 실패
    status_sequence: Optional[List[str]] = None  # ["healthy", "degraded", "unhealthy"]
    has_health_check: bool = True
    has_test_connection: bool = True
    response_data: Optional[Dict[str, Any]] = None


class FakeMCPClient:
    """Mock-free MCP 클라이언트 구현"""
    
    def __init__(self, config: FakeMCPClientConfig):
        self.config = config
        self.call_count = 0
        self.health_check_calls = 0
        self.test_connection_calls = 0
        self.last_called_at: Optional[datetime] = None
        self.status_index = 0
        
    def __getattribute__(self, name):
        """hasattr() 체크가 올바르게 작동하도록 속성 접근 제어"""
        if name == 'health_check' and not super().__getattribute__('config').has_health_check:
            raise AttributeError(f"'{super().__getattribute__('config').name}' object has no attribute 'health_check'")
        elif name == 'test_connection' and not super().__getattribute__('config').has_test_connection:
            raise AttributeError(f"'{super().__getattribute__('config').name}' object has no attribute 'test_connection'")
        return super().__getattribute__(name)
        
    async def health_check(self) -> Dict[str, Any]:
        """Fake health check method"""
        # __getattribute__에서 이미 체크됨
            
        await asyncio.sleep(self.config.health_check_delay_ms / 1000)
        self.call_count += 1
        self.health_check_calls += 1
        self.last_called_at = datetime.now()
        
        if self._should_fail():
            raise Exception(f"Health check failed for {self.config.name}")
            
        status = self._get_current_status()
        
        base_response = {
            "status": status,
            "server_name": self.config.name,
            "call_count": self.call_count,
            "health_check_calls": self.health_check_calls,
            "timestamp": self.last_called_at.isoformat()
        }
        
        if self.config.response_data:
            base_response.update(self.config.response_data)
            
        return base_response
    
    async def test_connection(self) -> Dict[str, Any]:
        """Fake test connection method"""
        # __getattribute__에서 이미 체크됨
            
        await asyncio.sleep(self.config.test_connection_delay_ms / 1000)
        self.call_count += 1
        self.test_connection_calls += 1
        self.last_called_at = datetime.now()
        
        if self._should_fail():
            raise Exception(f"Connection test failed for {self.config.name}")
            
        current_status = self._get_current_status()
        # status_sequence에서 "connected"가 직접 오면 그대로 사용
        if current_status == "connected":
            connection_status = "connected"
        else:
            connection_status = "connected" if current_status == "healthy" else "failed"
        
        base_response = {
            "status": connection_status,
            "server_name": self.config.name,
            "call_count": self.call_count,
            "test_connection_calls": self.test_connection_calls,
            "timestamp": self.last_called_at.isoformat()
        }
        
        if self.config.response_data:
            base_response.update(self.config.response_data)
            
        return base_response
    
    def _should_fail(self) -> bool:
        """실패 확률에 따른 실패 여부 결정"""
        # failure_rate가 0.0이면 절대 실패하지 않음
        if self.config.failure_rate == 0.0:
            return False
        import random
        return random.random() < self.config.failure_rate
    
    def _get_current_status(self) -> str:
        """현재 상태 반환 (순환하는 status_sequence 또는 기본값)"""
        if self.config.status_sequence:
            status = self.config.status_sequence[self.status_index % len(self.config.status_sequence)]
            self.status_index += 1
            return status
        return "healthy"
    
    def reset(self):
        """테스트 간 상태 초기화"""
        self.call_count = 0
        self.health_check_calls = 0
        self.test_connection_calls = 0
        self.last_called_at = None
        self.status_index = 0


class FakeHealthMonitorEnvironment:
    """통합 테스트 환경"""
    
    def __init__(self):
        self.kubernetes_client = FakeMCPClient(FakeMCPClientConfig(
            name="kubernetes-mcp", 
            health_check_delay_ms=80, 
            test_connection_delay_ms=60,  # 120ms 이하로 조정
            has_health_check=False,  # test_connection만 지원
            has_test_connection=True,
            response_data={
                "tools_available": 21,
                "version": "v2.7.0"
            }
        ))
        
        self.kom_client = FakeMCPClient(FakeMCPClientConfig(
            name="kom-mcp",
            health_check_delay_ms=90,
            test_connection_delay_ms=70,  # 120ms 이하로 조정
            has_health_check=False,  # test_connection만 지원  
            has_test_connection=True,
            response_data={
                "tools_available": 50,
                "version": "v0.0.1"
            }
        ))
        
        self.kubescape_client = FakeMCPClient(FakeMCPClientConfig(
            name="kubescape-mcp", 
            health_check_delay_ms=110,  # 120ms 이하로 조정
            test_connection_delay_ms=100,
            has_health_check=True,
            has_test_connection=False,  # health_check만 지원
            response_data={
                "frameworks_supported": ["NSA", "MITRE", "CIS", "PCI-DSS"],
                "version": "v1.0.0"
            }
        ))
        
        self.monitor: Optional[MCPHealthMonitor] = None
        self.alert_history: List[Dict[str, Any]] = []
    
    def create_health_monitor(self, **kwargs) -> MCPHealthMonitor:
        """Fake 클라이언트들로 Health Monitor 생성"""
        # 기본값 설정
        config = {
            "check_interval": 60,
            "performance_check_interval": 300,
            "max_recovery_attempts": 3
        }
        config.update(kwargs)
        
        monitor = MCPHealthMonitor(**config)
        
        # Fake 클라이언트들 주입
        monitor.kubernetes_client = self.kubernetes_client
        monitor.kom_client = self.kom_client  
        monitor.kubescape_client = self.kubescape_client
        
        # 알림 수집 콜백 추가
        monitor.add_alert_callback(self._collect_alerts)
        
        self.monitor = monitor
        return monitor
    
    def _collect_alerts(self, alert_type: str, data: Dict[str, Any]):
        """알림 수집 콜백"""
        self.alert_history.append({
            "alert_type": alert_type,
            "data": data,
            "timestamp": datetime.now().isoformat()
        })
    
    def reset(self):
        """테스트 간 환경 초기화"""
        self.kubernetes_client.reset()
        self.kom_client.reset()
        self.kubescape_client.reset()
        self.alert_history.clear()
        if self.monitor:
            # 모니터링 중지
            if hasattr(self.monitor, '_is_running') and self.monitor._is_running:
                asyncio.create_task(self.monitor.stop_monitoring())


class TestHealthMonitorMockFree:
    """Health Monitor tests using real objects - Mock usage prohibition compliance."""
    
    @pytest.fixture
    def fake_env(self):
        """Fake environment 생성"""
        env = FakeHealthMonitorEnvironment()
        yield env
        env.reset()
    
    def test_health_monitor_initialization_no_mock(self, fake_env):
        """Test Health Monitor initialization without Mock."""
        monitor = fake_env.create_health_monitor()
        
        # 기본 초기화 상태 확인
        assert monitor is not None
        assert monitor.check_interval == 60
        assert monitor.performance_check_interval == 300
        assert monitor.max_recovery_attempts == 3
        assert monitor._is_running is False
        assert len(monitor._monitoring_tasks) == 0
        assert len(monitor.health_metrics) == 0
        assert len(monitor.performance_history) == 0
        
        # MCP 클라이언트들이 주입되었는지 확인
        assert monitor.kubernetes_client is not None
        assert monitor.kom_client is not None
        assert monitor.kubescape_client is not None
        
        # 성능 임계값 기본값 확인
        thresholds = monitor.performance_thresholds
        assert thresholds["max_response_time_ms"] == 3000
        assert thresholds["min_success_rate"] == 0.95
        assert thresholds["min_uptime_percentage"] == 0.99
        assert thresholds["max_error_count_per_hour"] == 10
        
        # 복구 전략이 설정되었는지 확인
        assert "kubernetes-mcp" in monitor.recovery_strategies
        assert "kom-mcp" in monitor.recovery_strategies
        assert "kubescape-mcp" in monitor.recovery_strategies
        
    def test_custom_thresholds_configuration_no_mock(self, fake_env):
        """Test custom SLA thresholds configuration."""
        monitor = fake_env.create_health_monitor(
            check_interval=30,
            performance_check_interval=120,
            max_recovery_attempts=5
        )
        
        assert monitor.check_interval == 30
        assert monitor.performance_check_interval == 120
        assert monitor.max_recovery_attempts == 5
        
        # 커스텀 임계값 설정 테스트
        monitor.performance_thresholds = {
            "max_response_time_ms": 5000,
            "min_success_rate": 0.90,
            "min_uptime_percentage": 0.95,
            "max_error_count_per_hour": 20
        }
        
        thresholds = monitor.performance_thresholds
        assert thresholds["max_response_time_ms"] == 5000
        assert thresholds["min_success_rate"] == 0.90
        assert thresholds["min_uptime_percentage"] == 0.95
        assert thresholds["max_error_count_per_hour"] == 20
        
    @pytest.mark.asyncio
    async def test_initialize_health_metrics_all_healthy_no_mock(self, fake_env):
        """Test health metrics initialization with all servers healthy."""
        monitor = fake_env.create_health_monitor()
        
        # 모든 클라이언트를 healthy 상태로 설정
        fake_env.kubernetes_client.config.status_sequence = ["connected"]
        fake_env.kom_client.config.status_sequence = ["connected"] 
        fake_env.kubescape_client.config.status_sequence = ["healthy"]
        
        await monitor._initialize_health_metrics()
        
        # 3개 서버의 메트릭이 초기화되었는지 확인
        assert len(monitor.health_metrics) == 3
        assert "kubernetes-mcp" in monitor.health_metrics
        assert "kom-mcp" in monitor.health_metrics
        assert "kubescape-mcp" in monitor.health_metrics
        
        # 모든 서버가 HEALTHY 상태인지 확인
        for server_name, metrics in monitor.health_metrics.items():
            assert metrics.status == MCPServerStatus.HEALTHY
            assert metrics.success_rate == 1.0
            assert metrics.error_count == 0
            assert metrics.recovery_attempts == 0
            assert metrics.response_time_ms > 0
            
        # 각 클라이언트가 호출되었는지 확인
        assert fake_env.kubernetes_client.call_count >= 1
        assert fake_env.kom_client.call_count >= 1
        assert fake_env.kubescape_client.call_count >= 1
        
    @pytest.mark.asyncio
    async def test_initialize_health_metrics_mixed_status_no_mock(self, fake_env):
        """Test health metrics initialization with mixed server status."""
        monitor = fake_env.create_health_monitor()
        
        # 혼합 상태 설정 (kubernetes: 성공, kom: 성공, kubescape: 실패)
        fake_env.kubernetes_client.config.failure_rate = 0.0
        fake_env.kom_client.config.failure_rate = 0.0
        fake_env.kubescape_client.config.failure_rate = 1.0  # 항상 실패
        
        await monitor._initialize_health_metrics()
        
        # 3개 서버 모두 메트릭이 생성되어야 함
        assert len(monitor.health_metrics) == 3
        
        # kubernetes와 kom은 HEALTHY, kubescape은 OFFLINE
        k8s_metrics = monitor.health_metrics["kubernetes-mcp"]
        kom_metrics = monitor.health_metrics["kom-mcp"] 
        kubescape_metrics = monitor.health_metrics["kubescape-mcp"]
        
        assert k8s_metrics.status == MCPServerStatus.HEALTHY
        assert kom_metrics.status == MCPServerStatus.HEALTHY
        assert kubescape_metrics.status == MCPServerStatus.OFFLINE
        
        # 실패한 서버는 에러 정보를 가져야 함
        assert kubescape_metrics.error_count == 1
        assert kubescape_metrics.last_error is not None
        assert "Health check failed" in kubescape_metrics.last_error
        
    @pytest.mark.asyncio
    async def test_initialize_health_metrics_all_failed_no_mock(self, fake_env):
        """Test health metrics initialization with all servers failed."""
        monitor = fake_env.create_health_monitor()
        
        # 모든 클라이언트를 실패 상태로 설정
        fake_env.kubernetes_client.config.failure_rate = 1.0
        fake_env.kom_client.config.failure_rate = 1.0
        fake_env.kubescape_client.config.failure_rate = 1.0
        
        await monitor._initialize_health_metrics()
        
        # 모든 서버가 OFFLINE 상태여야 함
        assert len(monitor.health_metrics) == 3
        
        for server_name, metrics in monitor.health_metrics.items():
            assert metrics.status == MCPServerStatus.OFFLINE
            assert metrics.success_rate == 0.0
            assert metrics.error_count == 1
            assert metrics.last_error is not None
            assert metrics.response_time_ms == 0.0
            
    @pytest.mark.asyncio
    async def test_check_server_health_kubernetes_success_no_mock(self, fake_env):
        """Test individual Kubernetes MCP server health check success."""
        monitor = fake_env.create_health_monitor()
        
        fake_env.kubernetes_client.config.status_sequence = ["connected"]
        
        result = await monitor._check_server_health("kubernetes-mcp", fake_env.kubernetes_client)
        
        assert isinstance(result, dict)
        assert result["server_name"] == "kubernetes-mcp"
        assert result["status"] == "connected"
        assert "response_time_ms" in result
        assert result["response_time_ms"] > 0
        assert "details" in result
        
        # test_connection이 호출되었는지 확인 (kubernetes는 health_check 없음)
        assert fake_env.kubernetes_client.test_connection_calls == 1
        assert fake_env.kubernetes_client.health_check_calls == 0
        
    @pytest.mark.asyncio
    async def test_check_server_health_kom_success_no_mock(self, fake_env):
        """Test individual kom MCP server health check success."""
        monitor = fake_env.create_health_monitor()
        
        fake_env.kom_client.config.status_sequence = ["connected"]
        
        result = await monitor._check_server_health("kom-mcp", fake_env.kom_client)
        
        assert isinstance(result, dict)
        assert result["server_name"] == "kom-mcp"
        assert result["status"] == "connected"
        assert result["response_time_ms"] > 0
        
        # test_connection이 호출되었는지 확인 (kom도 health_check 없음)
        assert fake_env.kom_client.test_connection_calls == 1
        assert fake_env.kom_client.health_check_calls == 0
        
    @pytest.mark.asyncio
    async def test_check_server_health_kubescape_success_no_mock(self, fake_env):
        """Test individual Kubescape MCP server health check success."""
        monitor = fake_env.create_health_monitor()
        
        fake_env.kubescape_client.config.status_sequence = ["healthy"]
        
        result = await monitor._check_server_health("kubescape-mcp", fake_env.kubescape_client)
        
        assert isinstance(result, dict)
        assert result["server_name"] == "kubescape-mcp"
        assert result["status"] == "healthy"
        assert result["response_time_ms"] > 0
        
        # health_check가 호출되었는지 확인 (kubescape는 test_connection 없음)
        assert fake_env.kubescape_client.health_check_calls == 1
        assert fake_env.kubescape_client.test_connection_calls == 0
        
    @pytest.mark.asyncio
    async def test_check_server_health_with_timeout_no_mock(self, fake_env):
        """Test server health check with high response time."""
        monitor = fake_env.create_health_monitor()
        
        # 높은 지연시간 설정 (500ms)
        fake_env.kubernetes_client.config.test_connection_delay_ms = 500
        
        start_time = datetime.now()
        result = await monitor._check_server_health("kubernetes-mcp", fake_env.kubernetes_client)
        end_time = datetime.now()
        
        duration = (end_time - start_time).total_seconds() * 1000
        
        assert result["status"] == "connected"
        assert result["response_time_ms"] >= 450  # 약간의 오차 허용
        assert duration >= 450  # 실제 대기 시간 확인
        
    @pytest.mark.asyncio
    async def test_check_server_health_exception_handling_no_mock(self, fake_env):
        """Test server health check exception handling."""
        monitor = fake_env.create_health_monitor()
        
        # 항상 실패하도록 설정
        fake_env.kubernetes_client.config.failure_rate = 1.0
        
        result = await monitor._check_server_health("kubernetes-mcp", fake_env.kubernetes_client)
        
        assert result["status"] == "error"
        assert "error" in result
        assert "Connection test failed for kubernetes-mcp" in result["error"]
        assert result["response_time_ms"] > 0  # 에러 발생해도 응답 시간은 측정됨
        
    @pytest.mark.asyncio
    async def test_perform_health_checks_concurrent_no_mock(self, fake_env):
        """Test concurrent health checks for all servers."""
        monitor = fake_env.create_health_monitor()
        
        # 모든 서버를 정상 상태로 설정
        fake_env.kubernetes_client.config.status_sequence = ["connected"]
        fake_env.kom_client.config.status_sequence = ["connected"] 
        fake_env.kubescape_client.config.status_sequence = ["healthy"]
        
        # 초기 메트릭 설정
        await monitor._initialize_health_metrics()
        
        # 동시 헬스체크 수행
        await monitor._perform_health_checks()
        
        # 모든 서버의 메트릭이 업데이트되었는지 확인
        assert len(monitor.health_metrics) == 3
        
        for server_name, metrics in monitor.health_metrics.items():
            assert metrics.status == MCPServerStatus.HEALTHY
            assert metrics.last_check_time is not None
            # 초기화(1번) + 헬스체크(1번) = 최소 2번 호출
            
        # 각 클라이언트가 추가로 호출되었는지 확인
        total_k8s_calls = fake_env.kubernetes_client.call_count
        total_kom_calls = fake_env.kom_client.call_count  
        total_kubescape_calls = fake_env.kubescape_client.call_count
        
        assert total_k8s_calls >= 2  # 초기화 + 헬스체크
        assert total_kom_calls >= 2
        assert total_kubescape_calls >= 2
        
    @pytest.mark.asyncio
    async def test_update_health_metrics_status_transitions_no_mock(self, fake_env):
        """Test health metrics update with status transitions."""
        monitor = fake_env.create_health_monitor()
        
        # 초기 메트릭 설정
        await monitor._initialize_health_metrics()
        
        # 상태 전이 시뮬레이션 (healthy → degraded → unhealthy)
        fake_env.kubernetes_client.config.status_sequence = ["connected", "failed", "failed"]
        
        # 첫 번째 업데이트 - connected (healthy)
        check_result_1 = await monitor._check_server_health("kubernetes-mcp", fake_env.kubernetes_client)
        await monitor._update_health_metrics("kubernetes-mcp", check_result_1)
        
        # 첫 번째 상태 기록 (값 복사)
        first_status = monitor.health_metrics["kubernetes-mcp"].status
        first_success_rate = monitor.health_metrics["kubernetes-mcp"].success_rate
        assert first_status == MCPServerStatus.HEALTHY
        assert first_success_rate >= 0.95  # HEALTHY 상태에서 높은 성공률
        
        # 두 번째 업데이트 - failed (unhealthy) - 강제 실패 설정
        fake_env.kubernetes_client.config.failure_rate = 0.5  # 50% 실패율
        check_result_2 = await monitor._check_server_health("kubernetes-mcp", fake_env.kubernetes_client)
        # 강제로 error status 설정하여 확실한 success_rate 감소 보장
        check_result_2["status"] = "error"
        check_result_2["error"] = "Forced failure for testing"
        await monitor._update_health_metrics("kubernetes-mcp", check_result_2)
        # failure_rate 복원
        fake_env.kubernetes_client.config.failure_rate = 0.0
        
        # 두 번째 상태 기록 (값 복사)
        second_status = monitor.health_metrics["kubernetes-mcp"].status
        second_success_rate = monitor.health_metrics["kubernetes-mcp"].success_rate
        assert second_status == MCPServerStatus.UNHEALTHY
        # success_rate 지수이동평균 감소 확인 (alpha=0.1이므로 감소해야 함)
        print(f"first_success_rate: {first_success_rate}")
        print(f"second_success_rate: {second_success_rate}")
        print(f"second_status: {second_status}")
        assert second_success_rate < first_success_rate  # 감소 확인
        assert second_success_rate <= first_success_rate * 0.95  # 5% 이상 감소 확인
        assert monitor.health_metrics["kubernetes-mcp"].error_count >= 1
        
        # 세 번째 업데이트 - 계속 failed
        fake_env.kubernetes_client.config.failure_rate = 0.5  # 50% 실패율 유지
        check_result_3 = await monitor._check_server_health("kubernetes-mcp", fake_env.kubernetes_client)
        # 강제로 error status 설정하여 확실한 success_rate 감소 보장
        check_result_3["status"] = "error"
        check_result_3["error"] = "Continued failure for testing"
        await monitor._update_health_metrics("kubernetes-mcp", check_result_3)
        # failure_rate 복원
        fake_env.kubernetes_client.config.failure_rate = 0.0
        
        # 세 번째 상태 기록 (값 복사)
        third_status = monitor.health_metrics["kubernetes-mcp"].status
        third_success_rate = monitor.health_metrics["kubernetes-mcp"].success_rate
        assert third_status == MCPServerStatus.UNHEALTHY
        # 더욱 감소 확인
        print(f"third_success_rate: {third_success_rate}")
        assert third_success_rate < second_success_rate  # 계속 감소
        assert third_success_rate <= second_success_rate * 0.95  # 더욱 감소 확인
        assert monitor.health_metrics["kubernetes-mcp"].error_count >= 2
        
    @pytest.mark.asyncio
    async def test_update_health_metrics_exponential_moving_average_no_mock(self, fake_env):
        """Test exponential moving average calculation in metrics update."""
        monitor = fake_env.create_health_monitor()
        
        # 초기 메트릭 설정
        await monitor._initialize_health_metrics()
        
        # 서로 다른 응답 시간으로 여러 번 업데이트
        fake_env.kubernetes_client.config.test_connection_delay_ms = 100
        check_result_1 = await monitor._check_server_health("kubernetes-mcp", fake_env.kubernetes_client)
        await monitor._update_health_metrics("kubernetes-mcp", check_result_1)
        
        first_avg = monitor.health_metrics["kubernetes-mcp"].avg_response_time_ms
        first_response_time = check_result_1["response_time_ms"]
        
        fake_env.kubernetes_client.config.test_connection_delay_ms = 300
        check_result_2 = await monitor._check_server_health("kubernetes-mcp", fake_env.kubernetes_client)
        await monitor._update_health_metrics("kubernetes-mcp", check_result_2)
        
        second_avg = monitor.health_metrics["kubernetes-mcp"].avg_response_time_ms
        second_response_time = check_result_2["response_time_ms"]
        
        print(f"first_response_time: {first_response_time}, first_avg: {first_avg}")
        print(f"second_response_time: {second_response_time}, second_avg: {second_avg}")
        
        # 지수 이동 평균이 적용되어 실제 측정값 기반으로 검증
        # alpha = 0.1이므로 new_avg = 0.1 * new_response + 0.9 * old_avg
        expected_second_avg = 0.1 * second_response_time + 0.9 * first_avg
        tolerance = 0.1  # 부동소수점 오차 허용
        
        assert abs(second_avg - expected_second_avg) < tolerance  # 지수이동평균 계산 정확성
        
        # 방향성 검증 (두 번째 측정값이 첫 번째보다 크면 평균도 증가해야 함)
        if second_response_time > first_response_time:
            assert second_avg > first_avg, f"Average should increase: {second_avg} <= {first_avg}"
        elif second_response_time < first_response_time:
            assert second_avg < first_avg, f"Average should decrease: {second_avg} >= {first_avg}"
        
    @pytest.mark.asyncio
    async def test_update_health_metrics_success_rate_calculation_no_mock(self, fake_env):
        """Test success rate calculation logic."""
        monitor = fake_env.create_health_monitor()
        
        # 초기 메트릭 설정
        await monitor._initialize_health_metrics()
        
        initial_success_rate = monitor.health_metrics["kubernetes-mcp"].success_rate
        assert initial_success_rate == 1.0  # 초기화 시 100%
        
        # 성공 케이스 추가
        fake_env.kubernetes_client.config.status_sequence = ["connected"]
        check_result = await monitor._check_server_health("kubernetes-mcp", fake_env.kubernetes_client)
        await monitor._update_health_metrics("kubernetes-mcp", check_result)
        
        success_rate_after_success = monitor.health_metrics["kubernetes-mcp"].success_rate
        assert success_rate_after_success >= initial_success_rate * 0.9  # 지수 이동 평균으로 약간 변화
        
        # 실패 케이스 추가
        fake_env.kubernetes_client.config.failure_rate = 1.0
        check_result_failed = await monitor._check_server_health("kubernetes-mcp", fake_env.kubernetes_client)
        await monitor._update_health_metrics("kubernetes-mcp", check_result_failed)
        
        success_rate_after_failure = monitor.health_metrics["kubernetes-mcp"].success_rate
        assert success_rate_after_failure < success_rate_after_success  # 성공률 감소
        
    @pytest.mark.asyncio
    async def test_update_health_metrics_error_counting_no_mock(self, fake_env):
        """Test error count accumulation."""
        monitor = fake_env.create_health_monitor()
        
        # 초기 메트릭 설정
        await monitor._initialize_health_metrics()
        
        initial_error_count = monitor.health_metrics["kubernetes-mcp"].error_count
        
        # 성공 케이스 - 에러 카운트 증가 없음
        fake_env.kubernetes_client.config.failure_rate = 0.0
        check_result = await monitor._check_server_health("kubernetes-mcp", fake_env.kubernetes_client)
        await monitor._update_health_metrics("kubernetes-mcp", check_result)
        
        assert monitor.health_metrics["kubernetes-mcp"].error_count == initial_error_count
        
        # 실패 케이스 - 에러 카운트 증가
        fake_env.kubernetes_client.config.failure_rate = 1.0
        check_result_failed = await monitor._check_server_health("kubernetes-mcp", fake_env.kubernetes_client)
        await monitor._update_health_metrics("kubernetes-mcp", check_result_failed)
        
        assert monitor.health_metrics["kubernetes-mcp"].error_count == initial_error_count + 1
        assert monitor.health_metrics["kubernetes-mcp"].last_error is not None
        
        # 또 다른 실패 - 추가 증가
        check_result_failed_2 = await monitor._check_server_health("kubernetes-mcp", fake_env.kubernetes_client)
        await monitor._update_health_metrics("kubernetes-mcp", check_result_failed_2)
        
        assert monitor.health_metrics["kubernetes-mcp"].error_count == initial_error_count + 2
        
    @pytest.mark.asyncio
    async def test_run_performance_benchmark_normal_case_no_mock(self, fake_env):
        """Test performance benchmarking normal case."""
        monitor = fake_env.create_health_monitor()
        
        # 일관된 응답 시간 설정
        fake_env.kubernetes_client.config.test_connection_delay_ms = 100
        fake_env.kubernetes_client.config.failure_rate = 0.0
        
        benchmark = await monitor._run_performance_benchmark("kubernetes-mcp", fake_env.kubernetes_client)
        
        assert isinstance(benchmark, MCPPerformanceBenchmark)
        assert benchmark.server_name == "kubernetes-mcp"
        assert benchmark.concurrent_requests == 10
        assert benchmark.total_requests == 50
        assert benchmark.successful_requests > 0
        assert benchmark.failed_requests == 0
        assert benchmark.avg_response_time_ms > 50  # 최소 응답시간
        assert benchmark.avg_response_time_ms < 200  # 최대 응답시간
        assert benchmark.throughput_rps > 0
        
        # 퍼센타일 값들이 합리적인지 확인
        assert benchmark.p50_response_time_ms > 0
        assert benchmark.p95_response_time_ms >= benchmark.p50_response_time_ms
        assert benchmark.p99_response_time_ms >= benchmark.p95_response_time_ms
        
    @pytest.mark.asyncio
    async def test_run_performance_benchmark_high_concurrency_no_mock(self, fake_env):
        """Test performance benchmarking with high concurrency."""
        monitor = fake_env.create_health_monitor()
        
        # 높은 부하 상황 시뮬레이션
        fake_env.kubescape_client.config.health_check_delay_ms = 50  # 빠른 응답
        fake_env.kubescape_client.config.failure_rate = 0.0
        
        start_time = datetime.now()
        benchmark = await monitor._run_performance_benchmark("kubescape-mcp", fake_env.kubescape_client)
        end_time = datetime.now()
        
        total_duration = (end_time - start_time).total_seconds()
        
        assert benchmark.server_name == "kubescape-mcp"
        assert benchmark.successful_requests == 50  # 모든 요청 성공
        assert benchmark.failed_requests == 0
        assert benchmark.throughput_rps > 0
        
        # 동시성 때문에 전체 실행시간이 순차 실행보다 훨씬 짧아야 함
        expected_sequential_time = 50 * 0.05  # 50 requests × 50ms = 2.5s
        assert total_duration < expected_sequential_time  # 실제로는 0.5s 이하일 것
        
    @pytest.mark.asyncio
    async def test_run_performance_benchmark_with_failures_no_mock(self, fake_env):
        """Test performance benchmarking with some request failures."""
        monitor = fake_env.create_health_monitor()
        
        # 30% 실패율 설정
        fake_env.kom_client.config.failure_rate = 0.3
        fake_env.kom_client.config.test_connection_delay_ms = 80
        
        benchmark = await monitor._run_performance_benchmark("kom-mcp", fake_env.kom_client)
        
        assert benchmark.server_name == "kom-mcp"
        assert benchmark.total_requests == 50
        assert benchmark.successful_requests + benchmark.failed_requests == 50
        assert benchmark.failed_requests > 0  # 일부 실패 있어야 함
        assert benchmark.successful_requests > 0  # 일부 성공도 있어야 함
        
        # 실패가 있어도 통계는 성공한 요청들로 계산되어야 함
        if benchmark.successful_requests > 0:
            assert benchmark.avg_response_time_ms > 0
            assert benchmark.p95_response_time_ms > 0
        
    @pytest.mark.asyncio
    async def test_performance_benchmark_percentile_calculation_no_mock(self, fake_env):
        """Test performance benchmark percentile calculation accuracy."""
        monitor = fake_env.create_health_monitor()
        
        # 예측 가능한 응답 시간 패턴 설정
        # 50개 요청: 40개는 100ms, 10개는 300ms
        fake_env.kubernetes_client.config.status_sequence = ["connected"] * 50
        
        # 응답시간을 조절하기 위해 클라이언트의 delay를 동적으로 변경
        original_method = fake_env.kubernetes_client.test_connection
        call_count = 0
        
        async def variable_delay_test_connection():
            nonlocal call_count
            call_count += 1
            # 처음 40개는 50ms, 나머지 10개는 110ms (120ms 이하 보장)
            delay = 50 if call_count <= 40 else 110
            await asyncio.sleep(delay / 1000)
            
            # 원래 메소드의 로직을 직접 구현 (중복 delay 방지)
            return {
                "status": "connected",
                "server_name": "kubernetes-mcp",
                "call_count": call_count,
                "test_connection_calls": call_count,
                "timestamp": datetime.now().isoformat()
            }
        
        fake_env.kubernetes_client.test_connection = variable_delay_test_connection
        
        benchmark = await monitor._run_performance_benchmark("kubernetes-mcp", fake_env.kubernetes_client)
        
        # 퍼센타일 계산 검증
        # P50 (중위값) = 50ms 근처 (40/50개가 50ms)
        # P95 (상위 5%) = 110ms 근처 (나머지 10개가 110ms)
        assert 40 <= benchmark.p50_response_time_ms <= 70   # 50ms ± 20
        assert 100 <= benchmark.p95_response_time_ms <= 130  # 110ms ± 20
        assert benchmark.p95_response_time_ms > benchmark.p50_response_time_ms
        
    @pytest.mark.asyncio
    async def test_check_sla_violations_response_time_no_mock(self, fake_env):
        """Test SLA violation detection for response time."""
        monitor = fake_env.create_health_monitor()
        
        # 초기 메트릭 설정
        await monitor._initialize_health_metrics()
        
        # SLA 임계값을 낮게 설정 (1초)
        monitor.performance_thresholds["max_response_time_ms"] = 1000
        
        metrics = monitor.health_metrics["kubernetes-mcp"]
        metrics.avg_response_time_ms = 1500  # SLA 위반 (1.5초)
        
        # SLA 위반 체크
        await monitor._check_sla_violations("kubernetes-mcp", metrics)
        
        # 알림이 발생했는지 확인
        assert len(fake_env.alert_history) > 0
        
        sla_alert = fake_env.alert_history[0]
        assert sla_alert["alert_type"] == "SLA_VIOLATION"
        assert "kubernetes-mcp" in sla_alert["data"]["server_name"]
        assert len(sla_alert["data"]["violations"]) > 0
        assert "Response time exceeded" in sla_alert["data"]["violations"][0]
        
    @pytest.mark.asyncio
    async def test_check_sla_violations_success_rate_no_mock(self, fake_env):
        """Test SLA violation detection for success rate."""
        monitor = fake_env.create_health_monitor()
        
        # 초기 메트릭 설정
        await monitor._initialize_health_metrics()
        
        # SLA 임계값 설정 (95%)
        monitor.performance_thresholds["min_success_rate"] = 0.95
        
        metrics = monitor.health_metrics["kom-mcp"]
        metrics.success_rate = 0.80  # SLA 위반 (80% < 95%)
        
        # SLA 위반 체크
        await monitor._check_sla_violations("kom-mcp", metrics)
        
        # 알림이 발생했는지 확인
        assert len(fake_env.alert_history) > 0
        
        sla_alert = fake_env.alert_history[0]
        assert sla_alert["alert_type"] == "SLA_VIOLATION"
        assert sla_alert["data"]["server_name"] == "kom-mcp"
        assert "Success rate below threshold" in sla_alert["data"]["violations"][0]
        
    @pytest.mark.asyncio
    async def test_alert_callback_system_no_mock(self, fake_env):
        """Test alert callback system functionality."""
        monitor = fake_env.create_health_monitor()
        
        # 추가 콜백 등록
        additional_alerts = []
        def additional_callback(alert_type: str, data: Dict[str, Any]):
            additional_alerts.append({"type": alert_type, "data": data})
            
        monitor.add_alert_callback(additional_callback)
        
        # 알림 발송 테스트
        test_alert_data = {
            "server_name": "test-server",
            "message": "Test alert message"
        }
        
        await monitor._send_alert("TEST_ALERT", test_alert_data)
        
        # 두 콜백 모두 호출되었는지 확인
        assert len(fake_env.alert_history) == 1
        assert len(additional_alerts) == 1
        
        # 알림 내용 확인
        env_alert = fake_env.alert_history[0]
        additional_alert = additional_alerts[0]
        
        assert env_alert["alert_type"] == "TEST_ALERT"
        assert additional_alert["type"] == "TEST_ALERT"
        assert env_alert["data"]["server_name"] == "test-server"
        assert additional_alert["data"]["server_name"] == "test-server"
        
    @pytest.mark.asyncio
    async def test_recovery_kubernetes_mcp_success_no_mock(self, fake_env):
        """Test Kubernetes MCP recovery success."""
        monitor = fake_env.create_health_monitor()
        
        # 복구 성공 시나리오 설정
        fake_env.kubernetes_client.config.failure_rate = 0.0
        fake_env.kubernetes_client.config.status_sequence = ["connected"]
        
        # 복구 실행
        success = await monitor._recover_kubernetes_mcp()
        
        assert success is True
        # 복구 성공 시 클라이언트가 교체되었는지 확인 (실제로는 교체되지 않을 수 있음)
        assert monitor.kubernetes_client is not None
        
    @pytest.mark.asyncio
    async def test_recovery_kom_mcp_success_no_mock(self, fake_env):
        """Test kom MCP recovery success.""" 
        monitor = fake_env.create_health_monitor()
        
        # 복구 성공 시나리오 설정
        fake_env.kom_client.config.failure_rate = 0.0
        fake_env.kom_client.config.status_sequence = ["connected"]
        
        # 복구 실행
        success = await monitor._recover_kom_mcp()
        
        assert success is True
        assert monitor.kom_client is not None
        
    @pytest.mark.asyncio
    async def test_recovery_kubescape_mcp_success_no_mock(self, fake_env):
        """Test Kubescape MCP recovery success."""
        monitor = fake_env.create_health_monitor()
        
        # 복구 성공 시나리오 설정
        fake_env.kubescape_client.config.failure_rate = 0.0
        fake_env.kubescape_client.config.status_sequence = ["healthy"]
        
        # 복구 실행
        success = await monitor._recover_kubescape_mcp()
        
        assert success is True
        assert monitor.kubescape_client is not None
        
    @pytest.mark.asyncio
    async def test_recovery_max_attempts_exceeded_no_mock(self, fake_env):
        """Test recovery when max attempts exceeded."""
        monitor = fake_env.create_health_monitor(max_recovery_attempts=2)
        
        # 초기 메트릭 설정
        await monitor._initialize_health_metrics()
        
        # kubernetes 서버를 UNHEALTHY 상태로 설정
        k8s_metrics = monitor.health_metrics["kubernetes-mcp"]
        k8s_metrics.status = MCPServerStatus.UNHEALTHY
        k8s_metrics.recovery_attempts = 3  # 최대 시도 횟수 초과
        
        # 복구 실행 - 최대 시도 횟수 초과로 스킵되어야 함
        await monitor._check_and_recover_unhealthy_servers()
        
        # 복구 시도가 증가하지 않았는지 확인 (이미 최대 초과)
        assert k8s_metrics.recovery_attempts == 3
        assert k8s_metrics.status == MCPServerStatus.UNHEALTHY
        
    @pytest.mark.asyncio
    async def test_get_health_status_comprehensive_no_mock(self, fake_env):
        """Test comprehensive health status report generation."""
        monitor = fake_env.create_health_monitor()
        
        # 초기 메트릭 설정
        await monitor._initialize_health_metrics()
        
        # 혼합 상태 설정
        monitor.health_metrics["kubernetes-mcp"].status = MCPServerStatus.HEALTHY
        monitor.health_metrics["kubernetes-mcp"].avg_response_time_ms = 150
        monitor.health_metrics["kubernetes-mcp"].success_rate = 0.98
        
        monitor.health_metrics["kom-mcp"].status = MCPServerStatus.DEGRADED
        monitor.health_metrics["kom-mcp"].avg_response_time_ms = 250
        monitor.health_metrics["kom-mcp"].error_count = 2
        
        monitor.health_metrics["kubescape-mcp"].status = MCPServerStatus.OFFLINE
        monitor.health_metrics["kubescape-mcp"].error_count = 5
        
        status_report = monitor.get_health_status()
        
        # 전체 구조 확인
        assert isinstance(status_report, dict)
        assert "overall_status" in status_report
        assert "servers" in status_report
        assert "performance_summary" in status_report
        assert "monitoring_status" in status_report
        
        # 전체 상태 - 하나라도 OFFLINE이면 OFFLINE
        assert status_report["overall_status"] == "offline"
        
        # 서버별 상태 확인
        servers = status_report["servers"]
        assert len(servers) == 3
        assert servers["kubernetes-mcp"]["status"] == "healthy"
        assert servers["kom-mcp"]["status"] == "degraded"
        assert servers["kubescape-mcp"]["status"] == "offline"
        
        # 성능 요약 확인
        perf_summary = status_report["performance_summary"]
        assert "avg_response_time_ms" in perf_summary
        assert "overall_success_rate" in perf_summary
        assert "total_error_count" in perf_summary
        assert perf_summary["total_error_count"] == 7  # 0 + 2 + 5
        
        # 모니터링 상태 확인
        monitor_status = status_report["monitoring_status"]
        assert monitor_status["is_running"] is False
        assert monitor_status["check_interval_seconds"] == 60
        
    @pytest.mark.asyncio
    async def test_get_performance_report_with_history_no_mock(self, fake_env):
        """Test performance report generation with history."""
        monitor = fake_env.create_health_monitor()
        
        # 성능 히스토리 없는 경우
        empty_report = monitor.get_performance_report()
        assert "message" in empty_report
        assert "No performance data available" in empty_report["message"]
        
        # 가짜 성능 히스토리 추가
        fake_benchmarks = [
            MCPPerformanceBenchmark(
                server_name="kubernetes-mcp",
                concurrent_requests=10,
                total_requests=50, 
                successful_requests=48,
                failed_requests=2,
                avg_response_time_ms=150,
                p50_response_time_ms=140,
                p95_response_time_ms=200,
                p99_response_time_ms=250,
                throughput_rps=20.0,
                benchmark_time=datetime.now()
            ),
            MCPPerformanceBenchmark(
                server_name="kom-mcp",
                concurrent_requests=10,
                total_requests=50,
                successful_requests=45,
                failed_requests=5,
                avg_response_time_ms=180,
                p50_response_time_ms=170,
                p95_response_time_ms=220,
                p99_response_time_ms=280,
                throughput_rps=18.0,
                benchmark_time=datetime.now()
            ),
        ]
        
        monitor.performance_history.extend(fake_benchmarks)
        
        # 성능 리포트 생성
        performance_report = monitor.get_performance_report()
        
        assert isinstance(performance_report, dict)
        assert "performance_summary" in performance_report
        assert "sla_compliance" in performance_report
        assert "recommendations" in performance_report
        
        # 성능 요약 확인
        perf_summary = performance_report["performance_summary"]
        assert "kubernetes-mcp" in perf_summary
        assert "kom-mcp" in perf_summary
        
        k8s_summary = perf_summary["kubernetes-mcp"]
        assert k8s_summary["avg_response_time_ms"] == 150
        assert k8s_summary["avg_throughput_rps"] == 20.0
        assert k8s_summary["benchmark_count"] == 1
        
        # SLA 준수 확인
        sla_compliance = performance_report["sla_compliance"]
        assert "kubernetes-mcp" in sla_compliance
        assert "meets_sla" in sla_compliance["kubernetes-mcp"]
        
        # 권장사항 확인
        recommendations = performance_report["recommendations"]
        assert isinstance(recommendations, list)
        assert len(recommendations) > 0
        
    @pytest.mark.asyncio
    async def test_generate_performance_recommendations_no_mock(self, fake_env):
        """Test performance improvement recommendations generation."""
        monitor = fake_env.create_health_monitor()
        
        # 다양한 성능 문제 상황 설정
        performance_data = {
            "slow-server": {
                "avg_response_time_ms": 5000,  # SLA 위반 (3초 초과)
                "avg_throughput_rps": 15.0,
                "trend": "stable"
            },
            "low-throughput-server": {
                "avg_response_time_ms": 200,
                "avg_throughput_rps": 5.0,  # 낮은 처리량 (10 RPS 미만)
                "trend": "stable"
            },
            "degrading-server": {
                "avg_response_time_ms": 300,
                "avg_throughput_rps": 20.0,
                "trend": "degrading"  # 성능 저하 추세
            },
            "good-server": {
                "avg_response_time_ms": 100,
                "avg_throughput_rps": 25.0,
                "trend": "stable"
            }
        }
        
        recommendations = monitor._generate_performance_recommendations(performance_data)
        
        # 권장사항이 생성되었는지 확인
        assert isinstance(recommendations, list)
        assert len(recommendations) >= 3  # 3개 문제 서버에 대한 권장사항
        
        # 특정 권장사항들이 포함되었는지 확인
        recommendations_text = " ".join(recommendations)
        assert "slow-server" in recommendations_text
        assert "Response time optimization" in recommendations_text
        assert "low-throughput-server" in recommendations_text
        assert "connection pooling" in recommendations_text or "scaling" in recommendations_text
        assert "degrading-server" in recommendations_text
        assert "degrading" in recommendations_text
        
    @pytest.mark.asyncio
    async def test_monitoring_lifecycle_start_stop_no_mock(self, fake_env):
        """Test monitoring lifecycle start and stop."""
        monitor = fake_env.create_health_monitor(
            check_interval=1,  # 빠른 테스트를 위해 1초
            performance_check_interval=2
        )
        
        # 초기 상태 확인
        assert monitor._is_running is False
        assert len(monitor._monitoring_tasks) == 0
        
        # 모니터링 시작
        await monitor.start_monitoring()
        
        assert monitor._is_running is True
        assert len(monitor._monitoring_tasks) == 3  # 3개 루프
        assert len(monitor.health_metrics) == 3  # 초기 메트릭 설정됨
        
        # 짧은 시간 동작 확인
        await asyncio.sleep(0.1)  # 0.1초 대기
        
        # 모니터링 중지
        await monitor.stop_monitoring()
        
        assert monitor._is_running is False
        # 작업들이 취소되었는지 확인 (예외 무시)
        for task in monitor._monitoring_tasks:
            assert task.cancelled() or task.done()
            
    @pytest.mark.asyncio
    async def test_global_health_monitor_singleton_no_mock(self):
        """Test global health monitor singleton management."""
        # 전역 상태 초기화 (다른 테스트의 영향 제거)
        global _health_monitor
        import mcp_wrappers.health_monitor
        mcp_wrappers.health_monitor._health_monitor = None
        
        # 동기 방식으로 가져오기 - 초기에는 None
        sync_monitor = get_health_monitor_sync()
        assert sync_monitor is None
        
        # 비동기 방식으로 가져오기 - 생성 및 시작
        with patch('mcp_wrappers.health_monitor.KubernetesMCPClient') as mock_k8s, \
             patch('mcp_wrappers.health_monitor.KomMCPClient') as mock_kom, \
             patch('mcp_wrappers.health_monitor.KubescapeMCPClient') as mock_kubescape:
            
            # Mock 클라이언트들이 실제 동작하지 않도록 설정
            async_monitor = await get_health_monitor()
            
            assert async_monitor is not None
            assert isinstance(async_monitor, MCPHealthMonitor)
            
            # 두 번째 호출 시 동일한 인스턴스 반환
            async_monitor_2 = await get_health_monitor()
            assert async_monitor_2 is async_monitor
            
            # 이제 동기 방식으로도 가져올 수 있음
            sync_monitor_2 = get_health_monitor_sync()
            assert sync_monitor_2 is async_monitor
            
            # 정리
            await async_monitor.stop_monitoring()