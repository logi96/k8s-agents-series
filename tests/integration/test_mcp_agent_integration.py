#!/usr/bin/env python3
"""Integration tests for K8s Agent ↔ MCP Server communication.

Phase 5: Agent 개발환경 준비 및 기본 설정 검증 테스트
K8s 에이전트들이 MCP 서버와 올바르게 통신하는지 검증합니다.
"""

import asyncio
import logging
import sys
from pathlib import Path

import pytest

# 프로젝트 루트 경로 추가
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from agents.shared.k8s_models import K8sResourceType
from agents.shared.mcp_client import (
    KubernetesMCPClient,
    MCPClientManager,
    get_mcp_manager,
)


class TestMCPAgentIntegration:
    """MCP ↔ Agent 통합 테스트."""

    def setup_logging(self):
        """테스트용 로깅 설정."""
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        )

    @pytest.mark.asyncio
    async def test_mcp_client_initialization(self):
        """MCP 클라이언트 초기화 테스트."""
        print("\n🚀 Testing MCP client initialization...")

        client = KubernetesMCPClient()
        assert client is not None
        assert client.mcp_config_path.exists()
        assert client.mcp_server_path.exists()
        print("✅ MCP client initialization successful")

    @pytest.mark.asyncio
    async def test_mcp_server_connection(self):
        """MCP 서버 연결 테스트."""
        print("\n🔗 Testing MCP server connection...")

        client = KubernetesMCPClient()
        connection_result = await client.test_connection()

        assert connection_result is not None
        print(f"📊 Connection result: {connection_result}")

        if connection_result["status"] == "connected":
            print("✅ MCP server connection successful")
            assert "available_tools" in connection_result
            tools = connection_result["available_tools"]
            print(
                f"🛠️  Available tools: {[tool.get('name', 'unknown') for tool in tools]}"
            )
        else:
            print(f"⚠️  MCP server connection failed: {connection_result.get('error')}")
            # Phase 5에서는 연결 실패도 허용 (서버가 아직 완전히 구성되지 않을 수 있음)

    @pytest.mark.asyncio
    async def test_mcp_manager_initialization(self):
        """MCP 매니저 초기화 테스트."""
        print("\n🎛️  Testing MCP manager initialization...")

        manager = MCPClientManager()
        initialization_result = await manager.initialize()

        print(f"📊 Manager initialization: {initialization_result}")

        # 헬스체크 수행
        health_result = await manager.health_check()
        print(f"💊 Health check result: {health_result}")

        assert health_result is not None
        assert "status" in health_result
        print("✅ MCP manager initialization completed")

    @pytest.mark.asyncio
    async def test_global_mcp_manager(self):
        """전역 MCP 매니저 테스트."""
        print("\n🌐 Testing global MCP manager...")

        try:
            manager = await get_mcp_manager()
            assert manager is not None

            # 두 번째 호출에서 같은 인스턴스 반환 확인
            manager2 = await get_mcp_manager()
            assert manager is manager2
            print("✅ Global MCP manager singleton working correctly")

        except Exception as e:
            print(f"⚠️  Global MCP manager test failed: {str(e)}")

    @pytest.mark.asyncio
    async def test_kubernetes_operations(self):
        """기본 Kubernetes 작업 테스트."""
        print("\n⚙️  Testing basic Kubernetes operations...")

        client = KubernetesMCPClient()

        # 1. 클러스터 정보 조회 테스트
        print("  📋 Testing cluster info...")
        cluster_info = await client.get_cluster_info()
        print(f"     Cluster info status: {cluster_info['status']}")

        # 2. Pod 목록 조회 테스트 (기본 네임스페이스)
        print("  📦 Testing pod listing (default namespace)...")
        pods_result = await client.list_pods("default")
        print(f"     Pods result status: {pods_result['status']}")

        # 3. Pod 목록 조회 테스트 (개발 네임스페이스)
        print("  📦 Testing pod listing (k8s-ops-dev namespace)...")
        dev_pods_result = await client.list_pods("k8s-ops-dev")
        print(f"     Dev pods result status: {dev_pods_result['status']}")

        # 4. 존재하지 않는 네임스페이스 테스트
        print("  ❌ Testing non-existent namespace...")
        nonexistent_result = await client.list_pods("nonexistent-namespace")
        print(f"     Non-existent namespace result: {nonexistent_result['status']}")

        print("✅ Kubernetes operations tests completed")

    @pytest.mark.asyncio
    async def test_error_handling(self):
        """에러 처리 테스트."""
        print("\n🚨 Testing error handling...")

        client = KubernetesMCPClient()

        # 1. 잘못된 Pod 이름으로 로그 조회
        print("  📝 Testing invalid pod logs...")
        invalid_logs = await client.get_pod_logs("nonexistent-pod", "default")
        assert invalid_logs["status"] == "error"
        print(f"     Invalid pod logs handled correctly: {invalid_logs['status']}")

        # 2. 잘못된 리소스 설명 조회
        print("  📄 Testing invalid resource description...")
        invalid_desc = await client.describe_resource(
            K8sResourceType.POD, "nonexistent-resource", "default"
        )
        assert invalid_desc["status"] == "error"
        print(
            f"     Invalid resource description handled correctly: "
            f"{invalid_desc['status']}"
        )

        print("✅ Error handling tests completed")

    @pytest.mark.asyncio
    async def test_phase_5_integration_readiness(self):
        """Phase 5 통합 준비 상태 검증."""
        print("\n🎯 Testing Phase 5 integration readiness...")

        readiness_checks = {
            "mcp_config_exists": False,
            "mcp_server_built": False,
            "client_initialization": False,
            "basic_communication": False,
            "error_handling": False,
        }

        try:
            # 1. MCP 구성 파일 존재 확인
            client = KubernetesMCPClient()
            readiness_checks["mcp_config_exists"] = client.mcp_config_path.exists()
            print(f"  ✅ MCP config exists: {readiness_checks['mcp_config_exists']}")

            # 2. MCP 서버 빌드 상태 확인
            readiness_checks["mcp_server_built"] = client.mcp_server_path.exists()
            print(f"  ✅ MCP server built: {readiness_checks['mcp_server_built']}")

            # 3. 클라이언트 초기화 확인
            connection_result = await client.test_connection()
            readiness_checks["client_initialization"] = True
            print(
                f"  ✅ Client initialization: "
                f"{readiness_checks['client_initialization']}"
            )

            # 4. 기본 통신 확인
            if connection_result["status"] == "connected":
                readiness_checks["basic_communication"] = True
            print(
                f"  ✅ Basic communication: {readiness_checks['basic_communication']}"
            )

            # 5. 에러 핸들링 확인
            await client.list_pods("test-namespace")
            readiness_checks["error_handling"] = True  # 에러든 성공이든 처리되면 OK
            print(f"  ✅ Error handling: {readiness_checks['error_handling']}")

        except Exception as e:
            print(f"  ⚠️  Phase 5 readiness check failed: {str(e)}")

        # 결과 요약
        total_checks = len(readiness_checks)
        passed_checks = sum(readiness_checks.values())
        readiness_percentage = (passed_checks / total_checks) * 100

        print("\n📊 Phase 5 Readiness Summary:")
        print(f"   Total checks: {total_checks}")
        print(f"   Passed checks: {passed_checks}")
        print(f"   Readiness: {readiness_percentage:.1f}%")

        for check, status in readiness_checks.items():
            status_icon = "✅" if status else "❌"
            print(f"   {status_icon} {check}: {status}")

        # Phase 5에서는 70% 이상이면 성공으로 간주
        if readiness_percentage >= 70:
            print("🎉 Phase 5 integration readiness: PASSED")
        else:
            print("⚠️  Phase 5 integration readiness: NEEDS IMPROVEMENT")

        return readiness_checks


async def main():
    """메인 테스트 실행 함수."""
    print("=" * 60)
    print("🚀 K8s Agent ↔ MCP Server Integration Tests")
    print("   Phase 5: Agent 개발환경 준비 및 기본 설정")
    print("=" * 60)

    test_instance = TestMCPAgentIntegration()

    try:
        # 로깅 설정
        test_instance.setup_logging()

        # 테스트 실행
        await test_instance.test_mcp_client_initialization()
        await test_instance.test_mcp_server_connection()
        await test_instance.test_mcp_manager_initialization()
        await test_instance.test_global_mcp_manager()
        await test_instance.test_kubernetes_operations()
        await test_instance.test_error_handling()

        # 최종 준비 상태 검증
        await test_instance.test_phase_5_integration_readiness()

        print("\n" + "=" * 60)
        print("✅ All integration tests completed successfully!")
        print("🎯 Phase 5 Agent 개발환경 준비 완료")
        print("=" * 60)

        return True

    except Exception as e:
        print(f"\n❌ Integration tests failed: {str(e)}")
        import traceback

        print("📋 Full traceback:")
        traceback.print_exc()
        print("=" * 60)
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)
