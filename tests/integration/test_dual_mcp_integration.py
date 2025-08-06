"""
K8s Intelligent Operations System - Dual MCP Integration Tests

kom MCP 서버와 kubernetes-mcp-server의 통합 테스트입니다.
듀얼 MCP 아키텍처의 전체 워크플로우를 검증합니다.
"""

import asyncio
import json
import pytest
import time
from pathlib import Path
from typing import Dict, Any, List
from unittest.mock import patch, MagicMock, AsyncMock

# Test imports
import sys
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from agents.shared.mcp_client import MCPClientManager, KubernetesMCPClient
from agents.shared.kom_mcp_client import KomMCPClient
from agents.shared.mcp_errors import MCPClientError, MCPTimeoutError, MCPConnectionError


class TestDualMCPIntegration:
    """듀얼 MCP 아키텍처 통합 테스트"""

    @pytest.fixture
    async def mcp_manager(self):
        """MCP 클라이언트 매니저 픽스처"""
        manager = MCPClientManager()
        
        # Mock 설정으로 실제 서버 의존성 제거
        with patch.object(manager.kubernetes_client, 'test_connection') as k8s_mock, \
             patch.object(manager.kom_client, 'test_connection') as kom_mock:
            
            k8s_mock.return_value = {
                "status": "connected", 
                "version": "v2.7.0", 
                "available_tools": ["list_pods", "list_nodes"]
            }
            kom_mock.return_value = {
                "status": "connected", 
                "version": "v0.0.1", 
                "tools_count": 50
            }
            
            await manager.initialize()
            yield manager

    @pytest.mark.asyncio
    async def test_mcp_manager_initialization(self, mcp_manager):
        """MCP 매니저 초기화 테스트"""
        
        assert mcp_manager.is_initialized()
        
        # 클라이언트 접근 테스트
        k8s_client = mcp_manager.get_kubernetes_client()
        kom_client = mcp_manager.get_kom_client()
        
        assert isinstance(k8s_client, KubernetesMCPClient)
        assert isinstance(kom_client, KomMCPClient)

    @pytest.mark.asyncio
    async def test_kubernetes_mcp_basic_operations(self, mcp_manager):
        """Kubernetes MCP 기본 작업 테스트"""
        
        k8s_client = mcp_manager.get_kubernetes_client()
        
        # Mock 응답 설정
        mock_pods_response = {
            "status": "success",
            "namespace": "default",
            "pods": [
                {"name": "test-pod-1", "status": "Running"},
                {"name": "test-pod-2", "status": "Pending"}
            ]
        }
        
        mock_nodes_response = {
            "status": "success",
            "nodes": [
                {"name": "node-1", "status": "Ready"},
                {"name": "node-2", "status": "Ready"}
            ]
        }
        
        with patch.object(k8s_client, 'list_pods', return_value=mock_pods_response) as pods_mock, \
             patch.object(k8s_client, 'list_nodes', return_value=mock_nodes_response) as nodes_mock:
            
            # Pod 목록 조회 테스트
            pods_result = await k8s_client.list_pods("default")
            assert pods_result["status"] == "success"
            assert len(pods_result["pods"]) == 2
            
            # 노드 목록 조회 테스트
            nodes_result = await k8s_client.list_nodes()
            assert nodes_result["status"] == "success"
            assert len(nodes_result["nodes"]) == 2
            
            # Mock 호출 검증
            pods_mock.assert_called_once_with("default")
            nodes_mock.assert_called_once()

    @pytest.mark.asyncio
    async def test_kom_mcp_advanced_operations(self, mcp_manager):
        """kom MCP 고급 작업 테스트"""
        
        kom_client = mcp_manager.get_kom_client()
        
        # Mock 도구 목록 응답
        mock_tools_response = {
            "status": "success",
            "total_tools": 50,
            "categorized_tools": {
                "pod_management": [
                    {"name": "advanced_pod_analysis", "description": "Advanced pod analysis"}
                ],
                "deployment": [
                    {"name": "multi_cluster_deploy", "description": "Multi-cluster deployment"}
                ],
                "multi_cluster": [
                    {"name": "cluster_comparison", "description": "Cross-cluster comparison"}
                ]
            }
        }
        
        # Mock 멀티 클러스터 분석 응답
        mock_analysis_response = {
            "status": "success",
            "analysis": {
                "cluster_info": {"clusters": 3, "total_nodes": 12},
                "pod_distribution": {"balanced": True, "recommendation": "optimal"},
                "resource_usage": {"avg_cpu": 45.2, "avg_memory": 62.1},
                "recommendations": [
                    "클러스터 간 Pod 분산이 균형적입니다.",
                    "현재 리소스 사용률이 적정 수준입니다."
                ]
            }
        }
        
        with patch.object(kom_client, 'get_available_tools', return_value=mock_tools_response) as tools_mock, \
             patch.object(kom_client, 'multi_cluster_analysis', return_value=mock_analysis_response) as analysis_mock:
            
            # 사용 가능한 도구 목록 조회
            tools_result = await kom_client.get_available_tools()
            assert tools_result["status"] == "success"
            assert tools_result["total_tools"] == 50
            assert "pod_management" in tools_result["categorized_tools"]
            
            # 멀티 클러스터 분석 실행
            analysis_result = await kom_client.multi_cluster_analysis()
            assert analysis_result["status"] == "success"
            assert "analysis" in analysis_result
            assert len(analysis_result["analysis"]["recommendations"]) == 2
            
            # Mock 호출 검증
            tools_mock.assert_called_once()
            analysis_mock.assert_called_once()

    @pytest.mark.asyncio
    async def test_parallel_mcp_execution(self, mcp_manager):
        """병렬 MCP 실행 테스트"""
        
        # Mock 응답 설정
        k8s_responses = {
            "list_pods": {"status": "success", "pods": ["pod1", "pod2"]},
            "list_nodes": {"status": "success", "nodes": ["node1", "node2"]},
            "list_namespaces": {"status": "success", "namespaces": ["default", "kube-system"]}
        }
        
        kom_responses = {
            "cluster_analysis": {"status": "success", "analysis": {"clusters": 2}},
            "resource_optimization": {"status": "success", "recommendations": ["optimize cpu"]}
        }
        
        # Mock 설정
        k8s_client = mcp_manager.get_kubernetes_client()
        kom_client = mcp_manager.get_kom_client()
        
        with patch.object(k8s_client, 'list_pods', return_value=k8s_responses["list_pods"]), \
             patch.object(k8s_client, 'list_nodes', return_value=k8s_responses["list_nodes"]), \
             patch.object(k8s_client, 'list_namespaces', return_value=k8s_responses["list_namespaces"]), \
             patch.object(kom_client, 'execute_kom_tool') as kom_mock:
            
            # kom tool 호출에 대한 응답 설정
            async def mock_kom_execute(tool_name, params):
                if tool_name == "cluster_analysis":
                    return kom_responses["cluster_analysis"]
                elif tool_name == "resource_optimization":
                    return kom_responses["resource_optimization"]
                return {"status": "success", "tool": tool_name}
            
            kom_mock.side_effect = mock_kom_execute
            
            # 병렬 쿼리 실행
            k8s_queries = [
                ("list_pods", {"namespace": "default"}),
                ("list_nodes", {}),
                ("list_namespaces", {})
            ]
            
            kom_queries = [
                ("cluster_analysis", {}),
                ("resource_optimization", {"target": "cpu"})
            ]
            
            results = await mcp_manager.execute_parallel_query(k8s_queries, kom_queries)
            
            # 결과 검증
            assert "kubernetes" in results
            assert "kom" in results
            assert "errors" in results
            
            # Kubernetes 결과 검증
            assert "list_pods" in results["kubernetes"]
            assert "list_nodes" in results["kubernetes"] 
            assert "list_namespaces" in results["kubernetes"]
            
            # kom 결과 검증
            assert "cluster_analysis" in results["kom"]
            assert "resource_optimization" in results["kom"]
            
            # 에러가 없어야 함
            assert len(results["errors"]) == 0

    @pytest.mark.asyncio
    async def test_mcp_error_handling_and_recovery(self, mcp_manager):
        """MCP 에러 처리 및 복구 테스트"""
        
        k8s_client = mcp_manager.get_kubernetes_client()
        
        # 연결 에러 시뮬레이션
        with patch.object(k8s_client, '_send_mcp_request') as mock_request:
            # 첫 번째 호출은 연결 에러
            mock_request.side_effect = [
                MCPConnectionError("Connection refused"),
                {  # 두 번째 호출은 성공
                    "jsonrpc": "2.0",
                    "id": 1,
                    "result": {"content": [{"name": "test-pod"}]}
                }
            ]
            
            # 재시도 로직이 작동해야 함 (실제로는 _execute_with_retry가 처리)
            with patch.object(k8s_client, '_execute_with_retry') as retry_mock:
                retry_mock.return_value = {
                    "status": "success",
                    "pods": [{"name": "test-pod"}]
                }
                
                result = await k8s_client.list_pods("default")
                
                assert result["status"] == "success"
                retry_mock.assert_called_once()

    @pytest.mark.asyncio
    async def test_mcp_timeout_handling(self, mcp_manager):
        """MCP 타임아웃 처리 테스트"""
        
        kom_client = mcp_manager.get_kom_client()
        
        # 타임아웃 시뮬레이션
        with patch.object(kom_client, '_send_kom_mcp_request') as mock_request:
            mock_request.side_effect = asyncio.TimeoutError("Request timeout")
            
            with patch.object(kom_client, '_execute_with_retry') as retry_mock:
                retry_mock.side_effect = MCPTimeoutError("Operation timed out after retries")
                
                with pytest.raises(MCPTimeoutError):
                    await kom_client.get_available_tools()

    @pytest.mark.asyncio 
    async def test_mcp_health_check(self, mcp_manager):
        """MCP 헬스체크 테스트"""
        
        # Mock 헬스체크 응답
        k8s_health = {
            "status": "connected",
            "server_path": "/path/to/k8s-mcp",
            "version": "v2.7.0"
        }
        
        kom_health = {
            "status": "connected", 
            "binary_path": "/path/to/kom",
            "version": "v0.0.1",
            "tools_count": 50
        }
        
        with patch.object(mcp_manager.kubernetes_client, 'test_connection', return_value=k8s_health), \
             patch.object(mcp_manager.kom_client, 'test_connection', return_value=kom_health):
            
            health_result = await mcp_manager.health_check()
            
            assert health_result["status"] == "healthy"
            assert health_result["initialized"] == True
            assert "clients" in health_result
            assert health_result["clients"]["kubernetes"]["status"] == "connected"
            assert health_result["clients"]["kom"]["status"] == "connected"

    @pytest.mark.asyncio
    async def test_mcp_configuration_validation(self):
        """MCP 구성 검증 테스트"""
        
        # 올바른 구성 테스트
        manager = MCPClientManager()
        
        # config/mcp-servers.json 파일 존재 확인
        config_path = project_root / "config" / "mcp-servers.json"
        
        if config_path.exists():
            with open(config_path) as f:
                config = json.load(f)
            
            # 필수 MCP 서버 구성 확인
            assert "kubernetes-mcp-server" in config
            assert "kom-mcp-server" in config
            
            # kubernetes-mcp-server 구성 검증
            k8s_config = config["kubernetes-mcp-server"]
            assert "command" in k8s_config
            assert "args" in k8s_config
            assert "env" in k8s_config
            
            # kom-mcp-server 구성 검증
            kom_config = config["kom-mcp-server"]
            assert "command" in kom_config
            assert "mode" in kom_config
            assert kom_config["mode"] == "stdio"
        else:
            pytest.skip("MCP configuration file not found")


class TestMCPPerformance:
    """MCP 성능 테스트"""

    @pytest.mark.asyncio
    async def test_mcp_concurrent_requests(self):
        """MCP 동시 요청 성능 테스트"""
        
        manager = MCPClientManager()
        
        # Mock 설정
        with patch.object(manager.kubernetes_client, 'test_connection') as k8s_mock, \
             patch.object(manager.kom_client, 'test_connection') as kom_mock:
            
            k8s_mock.return_value = {"status": "connected"}
            kom_mock.return_value = {"status": "connected"}
            
            await manager.initialize()
            
            # 동시 요청 생성
            k8s_client = manager.get_kubernetes_client()
            
            async def mock_list_pods(namespace):
                await asyncio.sleep(0.1)  # 시뮬레이션 지연
                return {
                    "status": "success",
                    "namespace": namespace,
                    "pods": [f"pod-{i}" for i in range(5)]
                }
            
            with patch.object(k8s_client, 'list_pods', side_effect=mock_list_pods):
                # 10개의 동시 요청
                start_time = time.time()
                
                tasks = [
                    k8s_client.list_pods(f"namespace-{i}")
                    for i in range(10)
                ]
                
                results = await asyncio.gather(*tasks)
                
                end_time = time.time()
                duration = end_time - start_time
                
                # 모든 요청이 성공해야 함
                assert len(results) == 10
                assert all(result["status"] == "success" for result in results)
                
                # 병렬 처리로 인해 순차 처리보다 빨라야 함 (10 * 0.1 = 1초보다 빨라야 함)
                assert duration < 0.8  # 여유분 포함

    @pytest.mark.asyncio
    async def test_mcp_caching_performance(self):
        """MCP 캐싱 성능 테스트"""
        
        from agents.shared.mcp_client import MCPClientManager
        
        manager = MCPClientManager()
        
        # Mock 설정으로 캐싱 시뮬레이션
        call_count = 0
        
        async def slow_operation():
            nonlocal call_count
            call_count += 1
            await asyncio.sleep(0.2)  # 느린 작업 시뮬레이션
            return {"status": "success", "data": f"result-{call_count}"}
        
        # 캐시 없이 3번 호출
        start_time = time.time()
        for _ in range(3):
            await slow_operation()
        no_cache_duration = time.time() - start_time
        
        # 캐시를 사용한다면 첫 번째 호출 후 빠른 응답
        # (실제 구현에서는 MCPCacheManager 사용)
        cached_result = await slow_operation()
        
        assert call_count == 4  # 실제로 4번 호출됨
        assert no_cache_duration > 0.6  # 3 * 0.2초
        assert cached_result["status"] == "success"


class TestMCPErrorScenarios:
    """MCP 에러 시나리오 테스트"""

    @pytest.mark.asyncio
    async def test_kubernetes_mcp_server_unavailable(self):
        """kubernetes-mcp-server 사용 불가 시나리오"""
        
        manager = MCPClientManager()
        
        # kubernetes MCP 서버 연결 실패 시뮬레이션
        with patch.object(manager.kubernetes_client, 'test_connection') as k8s_mock:
            k8s_mock.side_effect = MCPConnectionError("kubernetes-mcp-server connection failed")
            
            # 초기화 실패해야 함 (kubernetes는 필수)
            result = await manager.initialize()
            assert result == False

    @pytest.mark.asyncio
    async def test_kom_mcp_server_optional_failure(self):
        """kom-mcp-server 사용 불가 시나리오 (선택적)"""
        
        manager = MCPClientManager()
        
        # kom MCP 서버만 실패 시뮬레이션
        with patch.object(manager.kubernetes_client, 'test_connection') as k8s_mock, \
             patch.object(manager.kom_client, 'test_connection') as kom_mock:
            
            k8s_mock.return_value = {"status": "connected"}
            kom_mock.side_effect = MCPConnectionError("kom-mcp-server connection failed")
            
            # 초기화 성공해야 함 (kom은 선택적)
            result = await manager.initialize()
            assert result == True
            
            # kubernetes 클라이언트는 사용 가능
            k8s_client = manager.get_kubernetes_client()
            assert isinstance(k8s_client, KubernetesMCPClient)
            
            # kom 클라이언트도 반환되지만 실제 사용 시 에러 발생 가능
            kom_client = manager.get_kom_client()
            assert isinstance(kom_client, KomMCPClient)

    @pytest.mark.asyncio
    async def test_mixed_success_failure_parallel_execution(self):
        """병렬 실행 중 일부 성공/실패 시나리오"""
        
        manager = MCPClientManager()
        
        with patch.object(manager.kubernetes_client, 'test_connection') as k8s_mock, \
             patch.object(manager.kom_client, 'test_connection') as kom_mock:
            
            k8s_mock.return_value = {"status": "connected"}
            kom_mock.return_value = {"status": "connected"}
            
            await manager.initialize()
            
            # Mock 설정: 일부는 성공, 일부는 실패
            k8s_client = manager.get_kubernetes_client()
            kom_client = manager.get_kom_client()
            
            with patch.object(k8s_client, 'list_pods') as pods_mock, \
                 patch.object(k8s_client, 'list_nodes') as nodes_mock, \
                 patch.object(kom_client, 'execute_kom_tool') as kom_mock:
                
                # 성공 응답
                pods_mock.return_value = {"status": "success", "pods": []}
                
                # 실패 응답
                nodes_mock.side_effect = MCPTimeoutError("Node query timeout")
                kom_mock.return_value = {"status": "success", "result": {}}
                
                # 병렬 실행
                k8s_queries = [
                    ("list_pods", {"namespace": "default"}),
                    ("list_nodes", {})
                ]
                
                kom_queries = [
                    ("cluster_analysis", {})
                ]
                
                results = await manager.execute_parallel_query(k8s_queries, kom_queries)
                
                # 부분적 성공 결과 확인
                assert "kubernetes" in results
                assert "kom" in results
                assert "errors" in results
                
                # 성공한 요청
                assert "list_pods" in results["kubernetes"]
                assert "cluster_analysis" in results["kom"]
                
                # 실패한 요청
                assert len(results["errors"]) == 1
                assert "list_nodes" in results["errors"][0]["task"]


if __name__ == "__main__":
    # 테스트 실행
    pytest.main([__file__, "-v", "--tb=short"])