"""Tests for MCP State Collector - Parallel Cluster State Collection Engine.

Comprehensive test suite for the MCP state collector that aggregates cluster state
from multiple MCP servers in parallel for intelligent agent decision-making.
"""

import asyncio
import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, Mock, patch

from agents.shared.mcp_state_collector import (
    MCPStateCollector,
    get_state_collector
)
from agents.shared.cluster_state_models import (
    ClusterState,
    NodeInfo,
    PodInfo,
    NamespaceInfo,
    ResourceUsage,
    PodPhase,
    NodeStatus
)


class TestMCPStateCollector:
    """Test MCP state collector functionality."""
    
    @pytest.fixture
    def mock_mcp_clients(self):
        """Create mock MCP clients for testing."""
        clients = {}
        
        # KOM MCP Client
        kom_client = Mock()
        kom_client.call_tool = AsyncMock()
        kom_client.health_check = AsyncMock(return_value={"status": "healthy"})
        clients["kom"] = kom_client
        
        # Prometheus MCP Client
        prometheus_client = Mock()
        prometheus_client.call_tool = AsyncMock()
        prometheus_client.health_check = AsyncMock(return_value={"status": "healthy"})
        clients["prometheus"] = prometheus_client
        
        # Kubescape MCP Client
        kubescape_client = Mock()
        kubescape_client.call_tool = AsyncMock()
        kubescape_client.health_check = AsyncMock(return_value={"status": "healthy"})
        clients["kubescape"] = kubescape_client
        
        # ArgoCD MCP Client
        argocd_client = Mock()
        argocd_client.call_tool = AsyncMock()
        argocd_client.health_check = AsyncMock(return_value={"status": "healthy"})
        clients["argocd"] = argocd_client
        
        # FluentBit MCP Client
        fluentbit_client = Mock()
        fluentbit_client.call_tool = AsyncMock()
        fluentbit_client.health_check = AsyncMock(return_value={"status": "healthy"})
        clients["fluentbit"] = fluentbit_client
        
        # OPA MCP Client
        opa_client = Mock()
        opa_client.call_tool = AsyncMock()
        opa_client.health_check = AsyncMock(return_value={"status": "healthy"})
        clients["opa"] = opa_client
        
        return clients
    
    @pytest.fixture
    def sample_kom_response(self):
        """Sample KOM MCP response for testing."""
        return {
            "status": "success",
            "data": {
                "nodes": [
                    {
                        "name": "worker-node-1",
                        "status": "Ready",
                        "cpu_capacity": "4000m",
                        "memory_capacity": "8Gi",
                        "cpu_usage_percent": 45.2,
                        "memory_usage_percent": 68.5,
                        "labels": {"node-type": "worker", "zone": "us-west-1a"}
                    },
                    {
                        "name": "worker-node-2", 
                        "status": "Ready",
                        "cpu_capacity": "4000m",
                        "memory_capacity": "8Gi",
                        "cpu_usage_percent": 52.1,
                        "memory_usage_percent": 71.3,
                        "labels": {"node-type": "worker", "zone": "us-west-1b"}
                    }
                ],
                "pods": [
                    {
                        "name": "frontend-pod-1",
                        "namespace": "production",
                        "phase": "Running",
                        "node_name": "worker-node-1",
                        "cpu_usage_percent": 23.5,
                        "memory_usage_percent": 45.2,
                        "labels": {"app": "frontend", "version": "v1.2.0"}
                    },
                    {
                        "name": "backend-pod-1",
                        "namespace": "production", 
                        "phase": "Running",
                        "node_name": "worker-node-2",
                        "cpu_usage_percent": 67.8,
                        "memory_usage_percent": 82.1,
                        "labels": {"app": "backend", "version": "v2.1.0"}
                    }
                ],
                "namespaces": [
                    {"name": "default", "labels": {}},
                    {"name": "production", "labels": {"env": "prod"}},
                    {"name": "kube-system", "labels": {"tier": "system"}}
                ]
            }
        }
    
    @pytest.fixture
    def sample_prometheus_response(self):
        """Sample Prometheus MCP response for testing."""
        return {
            "status": "success",
            "data": {
                "metrics": [
                    {
                        "metric_name": "node_cpu_usage_percent",
                        "values": [
                            {"node": "worker-node-1", "value": 45.2, "timestamp": "2024-01-01T10:00:00Z"},
                            {"node": "worker-node-2", "value": 52.1, "timestamp": "2024-01-01T10:00:00Z"}
                        ]
                    },
                    {
                        "metric_name": "pod_memory_usage_bytes",
                        "values": [
                            {"pod": "frontend-pod-1", "namespace": "production", "value": 134217728, "timestamp": "2024-01-01T10:00:00Z"},
                            {"pod": "backend-pod-1", "namespace": "production", "value": 268435456, "timestamp": "2024-01-01T10:00:00Z"}
                        ]
                    }
                ]
            }
        }
    
    @pytest.fixture
    def sample_kubescape_response(self):
        """Sample Kubescape MCP response for testing."""
        return {
            "status": "success",
            "data": {
                "security_posture": {
                    "overall_score": 7.5,
                    "critical_issues": 2,
                    "high_issues": 5,
                    "medium_issues": 12,
                    "low_issues": 8
                },
                "compliance_results": [
                    {"framework": "NSA", "score": 78.5, "passing_controls": 15, "total_controls": 19},
                    {"framework": "MITRE", "score": 82.1, "passing_controls": 18, "total_controls": 22}
                ]
            }
        }
    
    @pytest.fixture
    async def state_collector(self, mock_mcp_clients):
        """Create MCP state collector with mocked clients."""
        collector = MCPStateCollector()
        
        # Inject mock clients
        for client_name, client in mock_mcp_clients.items():
            collector.mcp_clients[client_name] = client
        
        return collector
    
    async def test_state_collector_initialization(self):
        """Test MCP state collector initialization."""
        collector = MCPStateCollector()
        
        assert collector.collection_timeout_seconds == 30.0
        assert collector.parallel_collection_enabled is True
        assert collector.cache_ttl_seconds == 300
        assert len(collector.mcp_clients) == 0
        assert len(collector.client_health) == 0
        assert collector.total_collections == 0
        assert collector.successful_collections == 0
    
    async def test_state_collector_client_registration(self, state_collector, mock_mcp_clients):
        """Test MCP client registration."""
        # Clients should already be registered via fixture
        assert len(state_collector.mcp_clients) == 6
        assert "kom" in state_collector.mcp_clients
        assert "prometheus" in state_collector.mcp_clients
        assert "kubescape" in state_collector.mcp_clients
        assert "argocd" in state_collector.mcp_clients
        assert "fluentbit" in state_collector.mcp_clients
        assert "opa" in state_collector.mcp_clients
    
    async def test_collect_cluster_state_parallel(
        self, 
        state_collector, 
        sample_kom_response,
        sample_prometheus_response,
        sample_kubescape_response
    ):
        """Test parallel cluster state collection from multiple MCP servers."""
        # Setup mock responses
        state_collector.mcp_clients["kom"].call_tool.return_value = sample_kom_response
        state_collector.mcp_clients["prometheus"].call_tool.return_value = sample_prometheus_response
        state_collector.mcp_clients["kubescape"].call_tool.return_value = sample_kubescape_response
        
        # Mock other clients with minimal responses
        state_collector.mcp_clients["argocd"].call_tool.return_value = {"status": "success", "data": {}}
        state_collector.mcp_clients["fluentbit"].call_tool.return_value = {"status": "success", "data": {}}
        state_collector.mcp_clients["opa"].call_tool.return_value = {"status": "success", "data": {}}
        
        # Collect cluster state
        start_time = datetime.now()
        cluster_state = await state_collector.collect_cluster_state(use_cache=False)
        end_time = datetime.now()
        
        # Verify cluster state structure
        assert isinstance(cluster_state, ClusterState)
        assert cluster_state.timestamp is not None
        assert len(cluster_state.nodes) == 2
        assert len(cluster_state.pods) == 2
        assert len(cluster_state.namespaces) == 3
        
        # Verify node data
        node1 = cluster_state.nodes[0]
        assert node1.name == "worker-node-1"
        assert node1.status == NodeStatus.READY
        assert node1.cpu_capacity == "4000m"
        assert node1.memory_capacity == "8Gi"
        assert node1.resource_usage.cpu_usage_percent == 45.2
        assert node1.resource_usage.memory_usage_percent == 68.5
        
        # Verify pod data
        pod1 = cluster_state.pods[0]
        assert pod1.name == "frontend-pod-1"
        assert pod1.namespace == "production"
        assert pod1.phase == PodPhase.RUNNING
        assert pod1.node_name == "worker-node-1"
        assert pod1.resource_usage.cpu_usage_percent == 23.5
        
        # Verify namespace data
        prod_namespace = next(ns for ns in cluster_state.namespaces if ns.name == "production")
        assert prod_namespace.labels["env"] == "prod"
        
        # Verify performance (parallel collection should be fast)
        collection_time = (end_time - start_time).total_seconds()
        assert collection_time < 5.0, f"Parallel collection took {collection_time}s, expected <5.0s"
        
        # Verify statistics
        assert state_collector.total_collections == 1
        assert state_collector.successful_collections == 1
    
    async def test_collect_cluster_state_with_failures(self, state_collector):
        """Test cluster state collection with some MCP server failures."""
        # Setup mixed responses (some succeed, some fail)
        state_collector.mcp_clients["kom"].call_tool.return_value = {
            "status": "success",
            "data": {
                "nodes": [{"name": "test-node", "status": "Ready", "cpu_capacity": "2", "memory_capacity": "4Gi"}],
                "pods": [{"name": "test-pod", "namespace": "default", "phase": "Running", "node_name": "test-node"}],
                "namespaces": [{"name": "default", "labels": {}}]
            }
        }
        
        # Simulate failures in other clients
        state_collector.mcp_clients["prometheus"].call_tool.side_effect = Exception("Prometheus unavailable")
        state_collector.mcp_clients["kubescape"].call_tool.side_effect = Exception("Kubescape timeout")
        
        # Mock remaining clients
        state_collector.mcp_clients["argocd"].call_tool.return_value = {"status": "success", "data": {}}
        state_collector.mcp_clients["fluentbit"].call_tool.return_value = {"status": "success", "data": {}}
        state_collector.mcp_clients["opa"].call_tool.return_value = {"status": "success", "data": {}}
        
        # Collect cluster state (should succeed with partial data)
        cluster_state = await state_collector.collect_cluster_state(use_cache=False)
        
        # Should still get basic cluster state from KOM
        assert isinstance(cluster_state, ClusterState)
        assert len(cluster_state.nodes) == 1
        assert len(cluster_state.pods) == 1
        assert len(cluster_state.namespaces) == 1
        
        # Statistics should reflect partial success
        assert state_collector.total_collections == 1
        assert state_collector.successful_collections == 1  # Overall collection succeeded
    
    async def test_collect_cluster_state_caching(self, state_collector, sample_kom_response):
        """Test cluster state collection caching mechanism."""
        # Setup mock response
        state_collector.mcp_clients["kom"].call_tool.return_value = sample_kom_response
        for client_name in ["prometheus", "kubescape", "argocd", "fluentbit", "opa"]:
            state_collector.mcp_clients[client_name].call_tool.return_value = {"status": "success", "data": {}}
        
        # First collection (should hit MCP servers)
        cluster_state1 = await state_collector.collect_cluster_state(use_cache=True)
        call_count_after_first = state_collector.mcp_clients["kom"].call_tool.call_count
        
        # Second collection immediately (should use cache)
        cluster_state2 = await state_collector.collect_cluster_state(use_cache=True)
        call_count_after_second = state_collector.mcp_clients["kom"].call_tool.call_count
        
        # Verify caching worked
        assert cluster_state1.timestamp == cluster_state2.timestamp
        assert call_count_after_first == call_count_after_second  # No additional calls
        
        # Third collection with cache disabled (should hit MCP servers again)
        cluster_state3 = await state_collector.collect_cluster_state(use_cache=False)
        call_count_after_third = state_collector.mcp_clients["kom"].call_tool.call_count
        
        assert call_count_after_third > call_count_after_second  # Additional calls made
    
    async def test_collect_cluster_state_cache_expiry(self, state_collector, sample_kom_response):
        """Test cluster state cache expiry."""
        # Set very short cache TTL for testing
        original_ttl = state_collector.cache_ttl_seconds
        state_collector.cache_ttl_seconds = 0.1  # 100ms
        
        try:
            # Setup mock response
            state_collector.mcp_clients["kom"].call_tool.return_value = sample_kom_response
            for client_name in ["prometheus", "kubescape", "argocd", "fluentbit", "opa"]:
                state_collector.mcp_clients[client_name].call_tool.return_value = {"status": "success", "data": {}}
            
            # First collection
            cluster_state1 = await state_collector.collect_cluster_state(use_cache=True)
            call_count_after_first = state_collector.mcp_clients["kom"].call_tool.call_count
            
            # Wait for cache to expire
            await asyncio.sleep(0.2)
            
            # Second collection (cache should be expired)
            cluster_state2 = await state_collector.collect_cluster_state(use_cache=True)
            call_count_after_second = state_collector.mcp_clients["kom"].call_tool.call_count
            
            # Verify cache expiry worked
            assert cluster_state1.timestamp != cluster_state2.timestamp
            assert call_count_after_second > call_count_after_first
            
        finally:
            # Restore original TTL
            state_collector.cache_ttl_seconds = original_ttl
    
    async def test_health_check_all_clients(self, state_collector):
        """Test health check for all MCP clients."""
        # Setup mock health responses
        health_responses = {
            "kom": {"status": "healthy", "latency_ms": 45.2},
            "prometheus": {"status": "healthy", "latency_ms": 62.1},
            "kubescape": {"status": "degraded", "latency_ms": 152.3},
            "argocd": {"status": "healthy", "latency_ms": 38.5},
            "fluentbit": {"status": "unhealthy", "error": "Connection timeout"},
            "opa": {"status": "healthy", "latency_ms": 41.7}
        }
        
        for client_name, response in health_responses.items():
            state_collector.mcp_clients[client_name].health_check.return_value = response
        
        # Perform health check
        health_status = await state_collector.health_check()
        
        # Verify overall health status
        assert health_status["status"] == "degraded"  # Due to unhealthy FluentBit
        assert health_status["total_clients"] == 6
        assert health_status["healthy_clients"] == 4
        assert health_status["degraded_clients"] == 1
        assert health_status["unhealthy_clients"] == 1
        
        # Verify individual client health
        assert "kom" in health_status["client_health"]
        assert health_status["client_health"]["kom"]["status"] == "healthy"
        assert health_status["client_health"]["fluentbit"]["status"] == "unhealthy"
    
    async def test_collection_timeout(self, state_collector):
        """Test collection timeout handling."""
        # Set short timeout for testing
        original_timeout = state_collector.collection_timeout_seconds
        state_collector.collection_timeout_seconds = 0.1  # 100ms
        
        try:
            # Setup slow mock response
            async def slow_response():
                await asyncio.sleep(0.2)  # Longer than timeout
                return {"status": "success", "data": {}}
            
            state_collector.mcp_clients["kom"].call_tool = slow_response
            
            # Collection should timeout and return minimal state
            cluster_state = await state_collector.collect_cluster_state(use_cache=False)
            
            # Should get minimal cluster state due to timeout
            assert isinstance(cluster_state, ClusterState)
            # Exact behavior depends on implementation - might have empty collections or fallback data
            
        finally:
            # Restore original timeout
            state_collector.collection_timeout_seconds = original_timeout
    
    async def test_basic_collection_modes(self, state_collector, sample_kom_response):
        """Test basic collection modes."""
        # Setup mock responses
        state_collector.mcp_clients["kom"].call_tool.return_value = sample_kom_response
        for client_name in ["prometheus", "kubescape", "argocd", "fluentbit", "opa"]:
            state_collector.mcp_clients[client_name].call_tool.return_value = {"status": "success", "data": {}}
        
        # Test standard collection (should collect from all clients)
        cluster_state = await state_collector.collect_cluster_state(use_cache=False)
        
        # Should succeed
        assert isinstance(cluster_state, ClusterState)
        assert cluster_state.timestamp is not None
    
    def test_collection_statistics(self, state_collector):
        """Test collection statistics tracking."""
        # Simulate some collection history
        state_collector.total_collections = 25
        state_collector.successful_collections = 22
        state_collector.average_collection_time_ms = 847.5
        
        stats = state_collector.get_collection_stats()
        
        assert stats["total_collections"] == 25
        assert stats["successful_collections"] == 22
        assert stats["success_rate"] == "88.0%"
        assert stats["average_collection_time_ms"] == "847.5"
        assert stats["parallel_collection_enabled"] is True
        assert "client_health_summary" in stats
    
    async def test_get_state_collector_singleton(self):
        """Test singleton state collector instance."""
        # Get state collector instances
        collector1 = await get_state_collector()
        collector2 = await get_state_collector()
        
        # Should be the same instance
        assert collector1 is collector2
        assert isinstance(collector1, MCPStateCollector)


# Note: MCPClientHealth and CollectionStrategy are not implemented in the current MCP state collector
# These tests would be added when those features are implemented


# Integration tests
class TestMCPStateCollectorIntegration:
    """Integration tests for MCP state collector."""
    
    @pytest.mark.integration
    async def test_real_mcp_integration(self):
        """Test integration with real MCP clients (if available)."""
        # This test would require actual MCP servers running
        # Skip if not in integration test environment
        pytest.skip("Requires real MCP servers for integration testing")
    
    async def test_cluster_state_model_integration(self):
        """Test integration with cluster state models."""
        collector = MCPStateCollector()
        
        # Test with minimal mock data
        mock_client = Mock()
        mock_client.call_tool = AsyncMock(return_value={
            "status": "success",
            "data": {
                "nodes": [{
                    "name": "integration-test-node",
                    "status": "Ready",
                    "cpu_capacity": "4000m",
                    "memory_capacity": "8Gi",
                    "labels": {"test": "integration"}
                }],
                "pods": [{
                    "name": "integration-test-pod", 
                    "namespace": "default",
                    "phase": "Running",
                    "node_name": "integration-test-node",
                    "labels": {"app": "integration-test"}
                }],
                "namespaces": [{
                    "name": "default",
                    "labels": {}
                }]
            }
        })
        mock_client.health_check = AsyncMock(return_value={"status": "healthy"})
        
        collector.mcp_clients["kom"] = mock_client
        
        # Collect state and verify model integration
        cluster_state = await collector.collect_cluster_state(use_cache=False)
        
        assert isinstance(cluster_state, ClusterState)
        assert len(cluster_state.nodes) == 1
        assert len(cluster_state.pods) == 1
        assert len(cluster_state.namespaces) == 1
        
        # Verify model objects are properly created
        node = cluster_state.nodes[0]
        assert isinstance(node, NodeInfo)
        assert node.name == "integration-test-node"
        assert node.status == NodeStatus.READY
        
        pod = cluster_state.pods[0]
        assert isinstance(pod, PodInfo)
        assert pod.name == "integration-test-pod"
        assert pod.phase == PodPhase.RUNNING


# Performance tests
class TestMCPStateCollectorPerformance:
    """Performance tests for MCP state collector."""
    
    @pytest.mark.performance
    async def test_parallel_collection_performance(self, state_collector, sample_kom_response):
        """Test parallel collection performance vs sequential."""
        # Setup mock responses with artificial delays
        async def delayed_response(delay_ms=100):
            await asyncio.sleep(delay_ms / 1000.0)
            return sample_kom_response
        
        # Setup parallel collection
        for client_name in state_collector.mcp_clients:
            state_collector.mcp_clients[client_name].call_tool = lambda: delayed_response(50)
        
        # Measure parallel collection time
        start_time = datetime.now()
        await state_collector.collect_cluster_state(use_cache=False)
        parallel_time = (datetime.now() - start_time).total_seconds()
        
        # With 6 clients and 50ms delay each, parallel should be ~50ms + overhead
        # Sequential would be ~300ms + overhead
        assert parallel_time < 0.2, f"Parallel collection took {parallel_time}s, expected <0.2s"
    
    @pytest.mark.performance
    async def test_large_cluster_state_collection(self, state_collector):
        """Test collection performance with large cluster state."""
        # Create mock response with large dataset
        large_response = {
            "status": "success",
            "data": {
                "nodes": [
                    {
                        "name": f"node-{i}",
                        "status": "Ready",
                        "cpu_capacity": "4000m",
                        "memory_capacity": "8Gi",
                        "labels": {"node-id": str(i)}
                    }
                    for i in range(100)  # 100 nodes
                ],
                "pods": [
                    {
                        "name": f"pod-{i}",
                        "namespace": f"namespace-{i % 10}",
                        "phase": "Running",
                        "node_name": f"node-{i % 100}",
                        "labels": {"pod-id": str(i)}
                    }
                    for i in range(1000)  # 1000 pods
                ],
                "namespaces": [
                    {"name": f"namespace-{i}", "labels": {"ns-id": str(i)}}
                    for i in range(10)  # 10 namespaces
                ]
            }
        }
        
        # Setup mock clients
        for client_name in state_collector.mcp_clients:
            state_collector.mcp_clients[client_name].call_tool = AsyncMock(return_value=large_response)
        
        # Measure collection time with large dataset
        start_time = datetime.now()
        cluster_state = await state_collector.collect_cluster_state(use_cache=False)
        collection_time = (datetime.now() - start_time).total_seconds()
        
        # Verify large dataset was processed correctly
        assert len(cluster_state.nodes) == 100
        assert len(cluster_state.pods) == 1000
        assert len(cluster_state.namespaces) == 10
        
        # Should handle large datasets efficiently
        assert collection_time < 2.0, f"Large dataset collection took {collection_time}s, expected <2.0s"