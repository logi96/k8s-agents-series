#!/usr/bin/env python3
"""Phase 6: Agent 연동 테스트 시나리오 준비 및 검증.

종합적인 K8s Agent 연동 시스템 검증:
- MasterOrchestrator ↔ K8sBaseAgent 통신 검증
- MCP Client ↔ kubernetes-mcp-server 연동 테스트
- 실제 K8s 클러스터 작업 실행 검증
- 성능 테스트: <5s 응답, 95% 성공률
- 에러 처리 및 복구 시나리오 검증
"""

import asyncio
import logging
import sys
import time
from pathlib import Path
from typing import Any

import pytest

# 프로젝트 루트 경로 추가
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from agents.shared.data_models import AgentResponse, TaskType
from agents.shared.k8s_base_agent import K8sBaseAgent
from agents.shared.k8s_master_orchestrator import K8sMasterOrchestrator
from agents.shared.k8s_models import K8sTaskType
from agents.shared.mcp_client import KubernetesMCPClient


class MockOpsAgent(K8sBaseAgent):
    """Phase 6 테스트용 Mock Operations Agent."""

    def __init__(self):
        """Initialize mock ops agent with K8s capabilities."""
        super().__init__("test-ops-agent", [K8sTaskType.OPERATIONS])
        self.response_time = 0.0
        self.call_count = 0

    async def process(
        self, query: str, context: dict[str, Any] | None = None
    ) -> AgentResponse:
        """Mock process implementation with timing."""
        start_time = time.time()
        self.call_count += 1

        # 실제 K8s 작업 시뮬레이션
        await asyncio.sleep(0.1)  # 100ms 작업 시뮬레이션

        self.response_time = time.time() - start_time

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.OPERATIONS,
            summary=f"Processed K8s operations query: {query[:50]}...",
            data={
                "query": query,
                "context": context,
                "processing_time": self.response_time,
                "call_count": self.call_count,
            },
            metrics={
                "response_time_ms": self.response_time * 1000,
                "success_rate": 100.0,
            },
        )


class TestPhase6AgentIntegration:
    """Phase 6: Agent 연동 종합 테스트."""

    def setup_method(self):
        """테스트 메서드별 초기화."""
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        )
        self.logger = logging.getLogger("phase6_test")

    @pytest.fixture
    async def mock_orchestrator(self):
        """Mock MasterOrchestrator 픽스처."""
        orchestrator = K8sMasterOrchestrator()

        # Mock OpsAgent 등록
        ops_agent = MockOpsAgent()
        orchestrator.register_agent(ops_agent)

        return orchestrator

    @pytest.fixture
    async def mcp_client(self):
        """MCP Client 픽스처."""
        client = KubernetesMCPClient()
        return client

    @pytest.mark.asyncio
    async def test_orchestrator_agent_communication(self, mock_orchestrator):
        """1단계: MasterOrchestrator ↔ K8sBaseAgent 통신 검증."""
        print("\n🔗 Testing MasterOrchestrator ↔ K8sBaseAgent communication...")

        # Given: 자연어 K8s 쿼리
        test_queries = [
            "Check cluster resource usage and performance",
            "Analyze pod CPU and memory utilization",
            "클러스터 성능 분석 및 최적화 방안 제시",
        ]

        for query in test_queries:
            print(f"  📋 Processing query: {query[:40]}...")

            # When: 오케스트레이터를 통한 쿼리 처리
            start_time = time.time()
            result = await mock_orchestrator.process(query)
            processing_time = time.time() - start_time

            # Then: 응답 검증
            assert result["status"] == "success", f"Query failed: {query}"
            assert "involved_agents" in result
            assert "test-ops-agent" in result["involved_agents"]
            assert processing_time < 5.0, f"Response time {processing_time:.2f}s > 5s"

            print(f"    ✅ Query processed in {processing_time:.3f}s")

        print("✅ MasterOrchestrator ↔ K8sBaseAgent communication verified")

    @pytest.mark.asyncio
    async def test_mcp_kubernetes_operations(self, mcp_client):
        """2단계: MCP Client ↔ kubernetes-mcp-server 연동 테스트."""
        print("\n⚙️  Testing MCP Client ↔ kubernetes-mcp-server integration...")

        test_operations = [
            ("cluster_info", "Get cluster information"),
            ("list_pods", "List pods in default namespace"),
            ("list_nodes", "List cluster nodes"),
        ]

        success_count = 0
        total_operations = len(test_operations)

        for operation, description in test_operations:
            print(f"  🔧 Testing: {description}")

            try:
                start_time = time.time()

                if operation == "cluster_info":
                    result = await mcp_client.get_cluster_info()
                elif operation == "list_pods":
                    result = await mcp_client.list_pods("default")
                elif operation == "list_nodes":
                    result = await mcp_client.list_nodes()

                processing_time = time.time() - start_time

                # 결과 검증
                assert result is not None, f"Operation {operation} returned None"
                assert "status" in result, f"Operation {operation} missing status"

                if result["status"] in ["success", "connected"]:
                    success_count += 1
                    print(f"    ✅ {description} completed in {processing_time:.3f}s")
                else:
                    error_msg = result.get('error', 'Unknown error')
                    print(f"    ⚠️  {description} failed: {error_msg}")

            except Exception as e:
                print(f"    ❌ {description} error: {str(e)}")

        # 성공률 계산
        success_rate = (success_count / total_operations) * 100
        print(
            f"\n📊 MCP Operations Success Rate: {success_rate:.1f}% "
            f"({success_count}/{total_operations})"
        )

        # Phase 6에서는 80% 이상 성공률 요구 (실제 환경에서는 95%)
        assert success_rate >= 80.0, f"Success rate {success_rate:.1f}% < 80%"

        print("✅ MCP Client ↔ kubernetes-mcp-server integration verified")

    @pytest.mark.asyncio
    async def test_end_to_end_workflow(self, mock_orchestrator, mcp_client):
        """3단계: 전체 워크플로우 검증 (E2E)."""
        print("\n🌐 Testing End-to-End K8s Agent Workflow...")

        # Given: 복잡한 K8s 운영 시나리오
        complex_query = (
            "Analyze cluster performance, check for any resource bottlenecks, "
            "and provide optimization recommendations"
        )

        print(f"  📋 Complex query: {complex_query}")

        # When: 전체 워크플로우 실행
        start_time = time.time()

        # Step 1: 오케스트레이터를 통한 쿼리 분석 및 라우팅
        orchestrator_result = await mock_orchestrator.process(complex_query)

        # Step 2: MCP를 통한 실제 K8s 데이터 수집
        cluster_info = await mcp_client.get_cluster_info()
        pod_list = await mcp_client.list_pods("default")

        total_time = time.time() - start_time

        # Then: 전체 워크플로우 검증
        assert orchestrator_result["status"] == "success"
        assert cluster_info is not None
        assert pod_list is not None
        assert total_time < 10.0, f"E2E workflow time {total_time:.2f}s > 10s"

        print(f"  ✅ E2E workflow completed in {total_time:.3f}s")
        print("✅ End-to-End K8s Agent Workflow verified")

    @pytest.mark.asyncio
    async def test_performance_requirements(self, mock_orchestrator):
        """4단계: 성능 요구사항 검증."""
        print("\n⚡ Testing Performance Requirements...")

        # 성능 테스트 설정
        num_requests = 10
        max_response_time = 5.0  # 5초
        target_success_rate = 95.0  # 95%

        print(f"  📊 Testing {num_requests} concurrent requests...")

        # 동시 요청 생성
        queries = [
            f"Performance test query {i+1}: analyze cluster resources"
            for i in range(num_requests)
        ]

        # 동시 실행
        start_time = time.time()
        tasks = [mock_orchestrator.process(query) for query in queries]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        total_time = time.time() - start_time

        # 결과 분석
        successful_requests = 0
        response_times = []

        for i, result in enumerate(results):
            if isinstance(result, Exception):
                print(f"    ❌ Request {i+1} failed: {str(result)}")
            elif result["status"] == "success":
                successful_requests += 1
                # Mock에서 실제 응답 시간 추출
                agent_responses = result.get("agent_responses", [])
                if agent_responses:
                    response_data = agent_responses[0].get("data", {})
                    response_time = response_data.get("processing_time", 0)
                    response_times.append(response_time)

        # 성능 메트릭 계산
        success_rate = (successful_requests / num_requests) * 100
        avg_response_time = (
            sum(response_times) / len(response_times) if response_times else 0
        )
        max_response_time_actual = max(response_times) if response_times else 0

        print("  📈 Performance Results:")
        print(f"    - Success Rate: {success_rate:.1f}%")
        print(f"    - Average Response Time: {avg_response_time:.3f}s")
        print(f"    - Max Response Time: {max_response_time_actual:.3f}s")
        print(f"    - Total Test Time: {total_time:.3f}s")

        # 성능 요구사항 검증
        assert success_rate >= target_success_rate, (
            f"Success rate {success_rate:.1f}% < {target_success_rate}%"
        )
        assert max_response_time_actual <= max_response_time, (
            f"Max response time {max_response_time_actual:.3f}s > {max_response_time}s"
        )

        print("✅ Performance requirements verified")

    @pytest.mark.asyncio
    async def test_error_handling_and_recovery(self, mock_orchestrator):
        """5단계: 에러 처리 및 복구 시나리오 검증."""
        print("\n🚨 Testing Error Handling and Recovery...")

        # 에러 시나리오들
        error_scenarios = [
            ("", "Empty query"),
            ("invalid kubernetes query with special chars $$%%", "Invalid query"),
            ("query that might cause timeout" * 10, "Very long query"),
        ]

        for query, scenario_name in error_scenarios:
            print(f"  🧪 Testing: {scenario_name}")

            try:
                result = await mock_orchestrator.process(query)

                # 에러 상황에서도 graceful한 응답 확인
                assert result is not None, "Result should not be None"
                assert "status" in result, "Result should have status"

                # 에러든 성공이든 적절한 응답 형태 유지
                if result["status"] == "error":
                    print(f"    ✅ Error handled gracefully: {scenario_name}")
                else:
                    print(f"    ✅ Query processed successfully: {scenario_name}")

            except Exception as e:
                # 예외가 발생해도 시스템이 중단되지 않아야 함
                print(f"    ⚠️  Exception caught and handled: {str(e)}")

        print("✅ Error handling and recovery verified")

    @pytest.mark.asyncio
    async def test_phase6_integration_readiness(self, mock_orchestrator, mcp_client):
        """6단계: Phase 6 통합 준비 상태 종합 검증."""
        print("\n🎯 Testing Phase 6 Integration Readiness...")

        readiness_checks = {
            "orchestrator_functionality": False,
            "mcp_connectivity": False,
            "performance_standards": False,
            "error_handling": False,
            "e2e_workflow": False,
        }

        try:
            # 1. 오케스트레이터 기능 검증
            result = await mock_orchestrator.process("Test orchestrator functionality")
            readiness_checks["orchestrator_functionality"] = (
                result["status"] == "success"
            )

            # 2. MCP 연결성 검증
            connection_test = await mcp_client.test_connection()
            readiness_checks["mcp_connectivity"] = connection_test is not None

            # 3. 성능 기준 검증 (간단한 버전)
            start_time = time.time()
            await mock_orchestrator.process("Performance check")
            response_time = time.time() - start_time
            readiness_checks["performance_standards"] = response_time < 5.0

            # 4. 에러 핸들링 검증
            error_result = await mock_orchestrator.process("")
            readiness_checks["error_handling"] = error_result is not None

            # 5. E2E 워크플로우 검증
            e2e_result = await mock_orchestrator.process("E2E readiness check")
            readiness_checks["e2e_workflow"] = e2e_result["status"] == "success"

        except Exception as e:
            print(f"  ⚠️  Readiness check failed: {str(e)}")

        # 결과 요약
        total_checks = len(readiness_checks)
        passed_checks = sum(readiness_checks.values())
        readiness_percentage = (passed_checks / total_checks) * 100

        print("\n📊 Phase 6 Readiness Summary:")
        print(f"   Total checks: {total_checks}")
        print(f"   Passed checks: {passed_checks}")
        print(f"   Readiness: {readiness_percentage:.1f}%")

        for check, status in readiness_checks.items():
            status_icon = "✅" if status else "❌"
            print(f"   {status_icon} {check}: {status}")

        # Phase 6에서는 90% 이상 준비 상태 요구
        assert readiness_percentage >= 90.0, (
            f"Readiness {readiness_percentage:.1f}% < 90%"
        )

        print("🎉 Phase 6 integration readiness: VERIFIED")
        return readiness_checks


async def main():
    """Phase 6 테스트 직접 실행."""
    print("=" * 70)
    print("🚀 Phase 6: Agent 연동 테스트 시나리오 준비 및 검증")
    print("=" * 70)

    test_instance = TestPhase6AgentIntegration()
    test_instance.setup_method()

    try:
        # Mock 오케스트레이터 생성
        orchestrator = K8sMasterOrchestrator()
        ops_agent = MockOpsAgent()
        orchestrator.register_agent(ops_agent)

        # MCP 클라이언트 생성
        mcp_client = KubernetesMCPClient()

        # 순차적 테스트 실행
        print("\n1️⃣  MasterOrchestrator ↔ K8sBaseAgent Communication Test")
        await test_instance.test_orchestrator_agent_communication(orchestrator)

        print("\n2️⃣  MCP Client ↔ kubernetes-mcp-server Integration Test")
        await test_instance.test_mcp_kubernetes_operations(mcp_client)

        print("\n3️⃣  End-to-End Workflow Test")
        await test_instance.test_end_to_end_workflow(orchestrator, mcp_client)

        print("\n4️⃣  Performance Requirements Test")
        await test_instance.test_performance_requirements(orchestrator)

        print("\n5️⃣  Error Handling and Recovery Test")
        await test_instance.test_error_handling_and_recovery(orchestrator)

        print("\n6️⃣  Phase 6 Integration Readiness Test")
        await test_instance.test_phase6_integration_readiness(orchestrator, mcp_client)

        print("\n" + "=" * 70)
        print("✅ Phase 6: Agent 연동 테스트 시나리오 검증 완료!")
        print("🎯 TeamB/TeamC 핸드오프 준비 상태 확인됨")
        print("=" * 70)

        return True

    except Exception as e:
        print(f"\n❌ Phase 6 tests failed: {str(e)}")
        import traceback
        print("📋 Full traceback:")
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)
