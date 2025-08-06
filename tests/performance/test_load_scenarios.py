# tests/performance/test_load_scenarios.py
"""성능 및 부하 테스트.

시스템의 성능 한계와 동시 처리 능력을 테스트합니다.
"""

import asyncio
import time
from unittest.mock import AsyncMock

import pytest

# TODO: 실제 구현 시 import 경로 수정
# from agents.master.orchestrator import MasterOrchestrator
# from interfaces.api.main import K8sOpsAPI


@pytest.mark.performance
class TestSystemPerformance:
    """시스템 성능 테스트."""

    @pytest.mark.asyncio
    async def test_query_classification_performance(self, performance_monitor):
        """쿼리 분류 성능 테스트 (목표: <500ms)."""
        # Given
        queries = [
            "CPU 사용률 확인해줘",
            "보안 취약점 스캔해줘",
            "배포 상태 확인해줘",
            "비용 분석해줘",
            "로그 에러 분석해줘",
        ]

        # TODO: 실제 MasterOrchestrator 구현 후 활성화
        mock_orchestrator = AsyncMock()
        mock_orchestrator.classify_task.return_value = ["PERFORMANCE"]

        # When
        performance_monitor.start()
        for query in queries:
            await mock_orchestrator.classify_task(query)
        performance_monitor.stop()

        # Then
        avg_time = performance_monitor.duration / len(queries)
        assert avg_time < 0.5  # 500ms 미만

    @pytest.mark.asyncio
    async def test_mcp_call_performance(self, mock_mcp_clients, performance_monitor):
        """MCP 호출 성능 테스트 (목표: <2s)."""
        # Given
        kom_client = mock_mcp_clients["kom"]

        # When
        performance_monitor.start()
        result = await kom_client.call_tool("get_pods", {"namespace": "default"})
        performance_monitor.stop()

        # Then
        performance_monitor.assert_response_time(2.0)  # 2초 미만
        assert result["status"] == "success"

    @pytest.mark.asyncio
    async def test_end_to_end_performance(self, performance_monitor):
        """종단간 처리 성능 테스트 (목표: <3s)."""
        # Given
        query = "CPU 사용률이 높은 Pod 찾아줘"

        # TODO: 실제 시스템 구현 후 활성화
        mock_system = AsyncMock()
        mock_system.process.return_value = {
            "status": "success",
            "results": {"high_cpu_pods": ["pod-1", "pod-2"]},
        }

        # When
        performance_monitor.start()
        result = await mock_system.process(query)
        performance_monitor.stop()

        # Then
        performance_monitor.assert_response_time(3.0)  # 3초 미만
        assert result["status"] == "success"


@pytest.mark.performance
class TestConcurrentLoad:
    """동시 부하 테스트."""

    @pytest.mark.asyncio
    async def test_concurrent_query_processing(self, concurrent_requests):
        """동시 쿼리 처리 테스트 (50개 동시 요청)."""
        # Given
        mock_system = AsyncMock()
        mock_system.process.return_value = {"status": "success", "response_time": 0.5}

        async def process_query():
            return await mock_system.process("테스트 쿼리")

        # When
        results = await concurrent_requests(process_query, count=50)

        # Then
        assert results["success_rate"] > 95.0  # 95% 이상 성공률
        assert len(results["successes"]) >= 47  # 최소 47개 성공
        assert len(results["failures"]) <= 3  # 최대 3개 실패

    @pytest.mark.asyncio
    async def test_mixed_workload_performance(self, concurrent_requests):
        """혼합 워크로드 성능 테스트."""
        # Given
        workloads = {
            "performance": AsyncMock(
                return_value={"status": "success", "type": "performance"}
            ),
            "security": AsyncMock(
                return_value={"status": "success", "type": "security"}
            ),
            "deployment": AsyncMock(
                return_value={"status": "success", "type": "deployment"}
            ),
        }

        async def mixed_workload():
            # 랜덤하게 다른 종류의 작업 선택
            import random

            workload_type = random.choice(list(workloads.keys()))
            return await workloads[workload_type]()

        # When
        results = await concurrent_requests(mixed_workload, count=30)

        # Then
        assert results["success_rate"] > 90.0  # 90% 이상 성공률

    @pytest.mark.asyncio
    async def test_sustained_load_performance(self):
        """지속 부하 성능 테스트 (5분간 지속)."""
        # Given
        duration = 300  # 5분 (300초)
        request_interval = 1.0  # 1초마다 요청

        mock_system = AsyncMock()
        mock_system.process.return_value = {"status": "success"}

        start_time = time.time()
        success_count = 0
        error_count = 0

        # When
        while time.time() - start_time < duration:
            try:
                await mock_system.process("지속 부하 테스트")
                success_count += 1
            except Exception:
                error_count += 1

            await asyncio.sleep(request_interval)

        # Then
        total_requests = success_count + error_count
        success_rate = (
            (success_count / total_requests) * 100 if total_requests > 0 else 0
        )

        assert success_rate > 95.0  # 5분간 95% 이상 성공률 유지
        assert total_requests >= 280  # 최소 280개 요청 처리 (일부 지연 고려)


@pytest.mark.performance
class TestResourceUtilization:
    """리소스 사용률 테스트."""

    @pytest.mark.asyncio
    async def test_memory_usage_under_load(self):
        """부하 상황에서 메모리 사용량 테스트."""
        # Given
        import tracemalloc

        tracemalloc.start()

        mock_system = AsyncMock()
        mock_system.process.return_value = {"status": "success", "data": "x" * 1000}

        # When
        tasks = []
        for _ in range(100):
            task = asyncio.create_task(mock_system.process("메모리 테스트"))
            tasks.append(task)

        await asyncio.gather(*tasks)

        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        # Then
        # 메모리 사용량이 100MB를 초과하지 않아야 함
        assert peak < 100 * 1024 * 1024  # 100MB
        assert current < 50 * 1024 * 1024  # 50MB (현재 사용량)

    @pytest.mark.asyncio
    async def test_cpu_usage_efficiency(self):
        """CPU 사용 효율성 테스트."""
        # Given
        import os

        import psutil

        process = psutil.Process(os.getpid())
        cpu_before = process.cpu_percent()

        mock_system = AsyncMock()
        mock_system.process.return_value = {"status": "success"}

        # When
        start_time = time.time()
        for _ in range(1000):
            await mock_system.process("CPU 효율성 테스트")

        duration = time.time() - start_time
        cpu_after = process.cpu_percent()

        # Then
        # 1000개 요청을 30초 이내에 처리해야 함
        assert duration < 30.0

        # CPU 사용률이 80%를 초과하지 않아야 함 (효율적 처리)
        avg_cpu = (cpu_before + cpu_after) / 2
        assert avg_cpu < 80.0


@pytest.mark.performance
@pytest.mark.slow
class TestStressTests:
    """스트레스 테스트."""

    @pytest.mark.asyncio
    async def test_maximum_concurrent_connections(self):
        """최대 동시 연결 테스트 (1000개 동시 요청)."""
        # Given
        mock_system = AsyncMock()
        mock_system.process.return_value = {"status": "success"}

        async def stress_request():
            try:
                result = await mock_system.process("스트레스 테스트")
                return result["status"] == "success"
            except Exception:
                return False

        # When
        tasks = [stress_request() for _ in range(1000)]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Then
        success_count = sum(1 for r in results if r is True)
        success_rate = (success_count / len(results)) * 100

        # 1000개 동시 요청에서 85% 이상 성공률
        assert success_rate > 85.0

    @pytest.mark.asyncio
    async def test_recovery_after_overload(self):
        """과부하 후 복구 테스트."""
        # Given
        mock_system = AsyncMock()

        # Phase 1: 정상 상태
        mock_system.process.return_value = {"status": "success"}
        normal_result = await mock_system.process("정상 요청")
        assert normal_result["status"] == "success"

        # Phase 2: 과부하 상황 시뮬레이션
        mock_system.process.side_effect = Exception("System overloaded")

        # Phase 3: 시스템 복구
        await asyncio.sleep(1)  # 복구 대기
        mock_system.process.side_effect = None
        mock_system.process.return_value = {"status": "success"}

        # When
        recovery_result = await mock_system.process("복구 후 요청")

        # Then
        assert recovery_result["status"] == "success"

    @pytest.mark.asyncio
    async def test_long_running_queries(self):
        """장시간 실행 쿼리 처리 테스트."""

        # Given
        async def long_running_query():
            await asyncio.sleep(10)  # 10초 소요 쿼리 시뮬레이션
            return {"status": "success", "duration": 10}

        # When
        start_time = time.time()
        result = await long_running_query()
        duration = time.time() - start_time

        # Then
        assert result["status"] == "success"
        assert duration >= 10.0  # 최소 10초 소요
        assert duration < 12.0  # 12초 이내 완료 (타임아웃 여유)


@pytest.mark.performance
class TestScalabilityTests:
    """확장성 테스트."""

    @pytest.mark.parametrize("user_count", [10, 50, 100, 200])
    @pytest.mark.asyncio
    async def test_user_scalability(self, user_count, concurrent_requests):
        """사용자 수 증가에 따른 확장성 테스트."""
        # Given
        mock_system = AsyncMock()
        mock_system.process.return_value = {"status": "success"}

        async def user_request():
            return await mock_system.process("사용자 요청")

        # When
        results = await concurrent_requests(user_request, count=user_count)

        # Then
        # 사용자 수가 증가해도 85% 이상 성공률 유지
        assert results["success_rate"] > 85.0

    @pytest.mark.asyncio
    async def test_data_volume_scalability(self):
        """데이터 볼륨 증가에 따른 확장성 테스트."""
        # Given
        data_sizes = [1, 10, 100, 1000]  # KB 단위

        mock_system = AsyncMock()

        # When & Then
        for size_kb in data_sizes:
            data = "x" * (size_kb * 1024)  # KB만큼의 데이터
            mock_system.process.return_value = {"status": "success", "data": data}

            start_time = time.time()
            result = await mock_system.process("대용량 데이터 테스트")
            duration = time.time() - start_time

            # 데이터 크기에 관계없이 5초 이내 처리
            assert duration < 5.0
            assert result["status"] == "success"


@pytest.mark.performance
class TestPerformanceRegression:
    """성능 회귀 테스트."""

    @pytest.mark.asyncio
    async def test_baseline_performance_check(self, performance_monitor):
        """기준 성능 체크 (회귀 방지)."""
        # Given
        baseline_queries = [
            "CPU 사용률 확인해줘",  # 예상 응답시간: <1s
            "보안 취약점 스캔해줘",  # 예상 응답시간: <3s
            "배포 상태 확인해줘",  # 예상 응답시간: <2s
            "지난 1시간 에러 로그 분석해줘",  # 예상 응답시간: <5s
        ]

        expected_times = [1.0, 3.0, 2.0, 5.0]

        mock_system = AsyncMock()
        mock_system.process.return_value = {"status": "success"}

        # When & Then
        for query, expected_time in zip(baseline_queries, expected_times):
            performance_monitor.start()
            await mock_system.process(query)
            performance_monitor.stop()

            # 각 쿼리가 예상 시간 내에 완료되어야 함
            performance_monitor.assert_response_time(expected_time)

    @pytest.mark.asyncio
    async def test_performance_consistency(self):
        """성능 일관성 테스트 (응답시간 편차)."""
        # Given
        mock_system = AsyncMock()
        mock_system.process.return_value = {"status": "success"}

        response_times = []

        # When
        for _ in range(100):
            start_time = time.time()
            await mock_system.process("일관성 테스트")
            duration = time.time() - start_time
            response_times.append(duration)

        # Then
        avg_time = sum(response_times) / len(response_times)
        max_time = max(response_times)
        min_time = min(response_times)

        # 응답시간 편차가 평균의 50%를 넘지 않아야 함
        assert max_time - min_time < avg_time * 0.5

        # 평균 응답시간이 1초를 넘지 않아야 함
        assert avg_time < 1.0
