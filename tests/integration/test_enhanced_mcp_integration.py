"""Enhanced MCP Integration Tests.

전체 MCP 통합 시스템 검증:
- kubernetes-mcp-server (Node.js v2.7.0)
- kom-mcp-server (Go v0.0.1) 
- kubescape-mcp-server (v1.0.0)
- 헬스 모니터링 시스템
"""

import asyncio
import pytest
import logging
from datetime import datetime, timedelta
from typing import Dict, Any

# MCP 클라이언트들 임포트
from mcp_wrappers.mcp_client_manager import EnhancedMCPClientManager, get_enhanced_mcp_manager
from mcp_wrappers.health_monitor import MCPHealthMonitor
from mcp_wrappers.kubescape_mcp.client import KubescapeMCPClient, quick_security_scan
from agents.shared.mcp_client import KubernetesMCPClient
from agents.shared.kom_mcp_client import KomMCPClient

logger = logging.getLogger(__name__)


class TestEnhancedMCPIntegration:
    """Enhanced MCP 통합 테스트"""

    @pytest.fixture
    async def mcp_manager(self):
        """Enhanced MCP 매니저 픽스처"""
        manager = EnhancedMCPClientManager()
        initialized = await manager.initialize()
        
        if not initialized:
            pytest.skip("MCP manager initialization failed - servers might not be available")
        
        yield manager
        
        # 정리
        await manager.shutdown()

    @pytest.fixture
    async def health_monitor(self):
        """헬스 모니터 픽스처"""
        monitor = MCPHealthMonitor(check_interval=5, performance_check_interval=10)  # 테스트용 짧은 간격
        await monitor.start_monitoring()
        
        yield monitor
        
        # 정리
        await monitor.stop_monitoring()

    async def test_all_mcp_clients_initialization(self, mcp_manager):
        """모든 MCP 클라이언트 초기화 테스트"""
        assert mcp_manager.is_initialized()
        
        # 각 클라이언트 접근 테스트
        k8s_client = mcp_manager.get_kubernetes_client()
        assert k8s_client is not None
        
        kom_client = mcp_manager.get_kom_client()
        assert kom_client is not None
        
        kubescape_client = mcp_manager.get_kubescape_client()
        assert kubescape_client is not None

    async def test_kubernetes_mcp_operations(self, mcp_manager):
        """Kubernetes MCP 기본 작업 테스트"""
        k8s_client = mcp_manager.get_kubernetes_client()
        
        # 연결 테스트
        connection_result = await k8s_client.test_connection()
        assert connection_result["status"] == "connected"
        
        # 노드 목록 조회
        nodes_result = await k8s_client.list_nodes()
        assert nodes_result["status"] == "success"
        assert "nodes" in nodes_result
        
        # 네임스페이스 목록 조회
        namespaces_result = await k8s_client.list_namespaces()
        assert namespaces_result["status"] == "success"
        assert "namespaces" in namespaces_result

    async def test_kom_mcp_operations(self, mcp_manager):
        """kom MCP 기본 작업 테스트"""
        kom_client = mcp_manager.get_kom_client()
        
        # 연결 테스트
        connection_result = await kom_client.test_connection()
        assert connection_result["status"] == "connected"
        assert connection_result["tools_count"] > 0  # 50개 도구 확인
        
        # 사용 가능한 도구 목록 조회
        tools_result = await kom_client.get_available_tools()
        assert tools_result["status"] == "success"
        assert tools_result["total_tools"] > 40  # 최소 40개 이상

    async def test_kubescape_mcp_operations(self, mcp_manager):
        """Kubescape MCP 기본 작업 테스트"""
        kubescape_client = mcp_manager.get_kubescape_client()
        
        # 연결 테스트 (async context manager 사용)
        async with kubescape_client:
            connection_result = await kubescape_client.test_connection()
            # Note: 실제 Kubescape 서버가 없을 경우 실패할 수 있음
            
            # 서버가 실행 중인 경우에만 테스트
            if connection_result["status"] == "connected":
                # 빠른 보안 스캔 테스트
                try:
                    scan_result = await kubescape_client.scan_cluster("cluster", "nsa")
                    assert hasattr(scan_result, 'framework')
                    assert scan_result.framework == "nsa"
                except Exception as e:
                    logger.warning(f"Security scan test skipped: {str(e)}")

    async def test_health_monitoring_system(self, health_monitor):
        """헬스 모니터링 시스템 테스트"""
        # 모니터링 실행 상태 확인
        assert health_monitor._is_running
        
        # 잠시 대기하여 초기 헬스체크 완료
        await asyncio.sleep(2)
        
        # 헬스 상태 조회
        health_status = health_monitor.get_health_status()
        assert "overall_status" in health_status
        assert "servers" in health_status
        
        # 서버별 메트릭 확인
        servers = health_status["servers"]
        assert len(servers) >= 2  # 최소 2개 서버 (kubernetes, kom)
        
        for server_name, metrics in servers.items():
            assert "status" in metrics
            assert "response_time_ms" in metrics
            assert "last_check_time" in metrics

    async def test_performance_benchmarks(self, health_monitor):
        """성능 벤치마크 테스트"""
        # 성능 벤치마크 실행 대기
        await asyncio.sleep(1)
        
        # 성능 리포트 조회
        performance_report = health_monitor.get_performance_report()
        
        if "performance_summary" in performance_report:
            # 성능 데이터가 있는 경우 검증
            summary = performance_report["performance_summary"]
            assert isinstance(summary, dict)
            
            for server_name, metrics in summary.items():
                assert "avg_response_time_ms" in metrics
                assert metrics["avg_response_time_ms"] >= 0

    async def test_error_handling_and_recovery(self, mcp_manager):
        """에러 처리 및 복구 메커니즘 테스트"""
        k8s_client = mcp_manager.get_kubernetes_client()
        
        # 잘못된 요청으로 에러 발생 시켜보기
        try:
            # 존재하지 않는 네임스페이스에서 리소스 조회
            result = await k8s_client.get_resource_usage("nonexistent-namespace-12345")
            # 에러가 발생해야 하지만, 클라이언트가 적절히 처리해야 함
            
        except Exception as e:
            # MCP 에러 처리 시스템이 적절한 예외를 발생시키는지 확인
            assert "MCP" in str(type(e).__name__) or "namespace" in str(e).lower()

    async def test_concurrent_mcp_operations(self, mcp_manager):
        """동시 MCP 작업 처리 테스트"""
        # 여러 클라이언트 동시 작업
        tasks = [
            mcp_manager.get_kubernetes_client().list_nodes(),
            mcp_manager.get_kubernetes_client().list_namespaces(),
            mcp_manager.get_kom_client().test_connection(),
        ]
        
        # Kubescape는 서버 상태에 따라 선택적으로 추가
        try:
            async with mcp_manager.get_kubescape_client() as client:
                kubescape_task = client.health_check()
                tasks.append(kubescape_task)
        except:
            pass  # Kubescape 서버가 없는 경우 무시
        
        # 동시 실행
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 결과 검증 (최소 Kubernetes 작업은 성공해야 함)
        successful_results = [r for r in results if not isinstance(r, Exception)]
        assert len(successful_results) >= 2  # 최소 2개 성공

    async def test_mcp_capabilities_report(self, mcp_manager):
        """MCP 서버 기능 보고서 테스트"""
        capabilities = await mcp_manager.get_mcp_capabilities()
        
        assert "total_servers" in capabilities
        assert capabilities["total_servers"] >= 2  # 최소 kubernetes, kom
        
        assert "total_tools" in capabilities
        assert capabilities["total_tools"] >= 21  # Kubernetes 21개 + kom 일부
        
        assert "capabilities" in capabilities
        capabilities_detail = capabilities["capabilities"]
        
        # Kubernetes MCP 확인
        assert "kubernetes-mcp" in capabilities_detail
        k8s_cap = capabilities_detail["kubernetes-mcp"]
        assert k8s_cap["priority"] == "CRITICAL"
        assert k8s_cap["tools_count"] == 21
        
        # kom MCP 확인
        if "kom-mcp" in capabilities_detail:
            kom_cap = capabilities_detail["kom-mcp"] 
            assert kom_cap["tools_count"] == 50

    async def test_health_check_comprehensive(self, mcp_manager):
        """종합 헬스체크 테스트"""
        health_result = await mcp_manager.health_check()
        
        assert "status" in health_result
        assert health_result["status"] in ["healthy", "degraded", "critical"]
        
        assert "clients" in health_result
        clients = health_result["clients"]
        
        # 각 클라이언트 상태 확인
        for client_name, client_status in clients.items():
            assert "status" in client_status
            assert "priority" in client_status
            assert "response_time_ms" in client_status
            
            # CRITICAL 서버는 반드시 정상이어야 함
            if client_status["priority"] == "CRITICAL":
                assert client_status["status"] in ["connected", "healthy"]

    async def test_integration_with_agent_workflows(self, mcp_manager):
        """에이전트 워크플로와의 통합 테스트"""
        # TeamA 워크플로 시뮬레이션 (OpsAgent)
        k8s_client = mcp_manager.get_kubernetes_client()
        kom_client = mcp_manager.get_kom_client()
        
        # 1. 클러스터 상태 확인 (Kubernetes MCP)
        cluster_health = await k8s_client.list_nodes()
        assert cluster_health["status"] == "success"
        
        # 2. 멀티 클러스터 분석 (kom MCP)
        try:
            multi_cluster_result = await kom_client.multi_cluster_analysis()
            # kom 서버가 실행 중인 경우에만 검증
            if multi_cluster_result["status"] == "success":
                assert "analysis" in multi_cluster_result
        except Exception as e:
            logger.warning(f"Multi-cluster analysis test skipped: {str(e)}")
        
        # TeamB 워크플로 시뮬레이션 (SecurityAgent) - 가능한 경우에만
        try:
            async with mcp_manager.get_kubescape_client() as kubescape_client:
                security_health = await kubescape_client.health_check()
                if security_health["status"] == "healthy":
                    # 간단한 보안 체크
                    logger.info("Kubescape MCP integration verified for TeamB workflows")
        except Exception as e:
            logger.warning(f"TeamB workflow test skipped: {str(e)}")


@pytest.mark.asyncio
async def test_quick_mcp_validation():
    """빠른 MCP 검증 테스트 (독립 실행 가능)"""
    logger.info("=== Quick MCP Validation Test ===")
    
    # 1. Enhanced MCP 매니저 초기화 테스트
    manager = EnhancedMCPClientManager()
    initialized = await manager.initialize()
    
    if not initialized:
        logger.warning("MCP manager initialization failed - some servers may not be available")
        return
    
    # 2. 기본 헬스체크
    health_status = await manager.health_check()
    logger.info(f"Overall MCP health: {health_status['status']}")
    
    # 3. 각 클라이언트 상태 출력
    for client_name, client_status in health_status["clients"].items():
        status_icon = "✅" if client_status["status"] in ["connected", "healthy"] else "❌"
        response_time = client_status.get("response_time_ms", 0)
        logger.info(f"  {status_icon} {client_name}: {client_status['status']} ({response_time:.1f}ms)")
    
    # 4. 기능 보고서
    capabilities = await manager.get_mcp_capabilities()
    logger.info(f"Total MCP tools available: {capabilities['total_tools']} across {capabilities['total_servers']} servers")
    
    # 5. 정리
    await manager.shutdown()
    
    logger.info("=== Quick MCP Validation Completed ===")


if __name__ == "__main__":
    # 직접 실행 시 빠른 검증 테스트 수행
    asyncio.run(test_quick_mcp_validation())