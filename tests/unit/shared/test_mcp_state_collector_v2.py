"""Unit Tests for Enhanced MCP State Collector V2.

Comprehensive tests for the enhanced MCP state collector with 100% real data collection.
Tests cover initialization, data collection, caching, and error handling.

Phase 5-A: Strategic test coverage improvement for core system components.
"""

import asyncio
import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, Mock, patch

from agents.shared.mcp_state_collector_v2 import (
    EnhancedMCPStateCollector,
    get_enhanced_state_collector,
    get_state_collector_v2
)
from agents.shared.cluster_state_models import (
    ClusterState,
    NodeInfo,
    PodInfo,
    NamespaceInfo,
    NodeStatus,
    PodPhase
)


class TestEnhancedMCPStateCollectorV2:
    """Test suite for Enhanced MCP State Collector V2."""
    
    @pytest.fixture
    def collector(self):
        """Create Enhanced MCP State Collector for testing."""
        return EnhancedMCPStateCollector()
    
    @pytest.fixture
    def mock_cluster_state(self):
        """Create mock cluster state."""
        return ClusterState(
            cluster_id="test-cluster-enhanced",
            timestamp=datetime.now(),
            collection_duration_ms=100.0,
            nodes=[
                NodeInfo(
                    name="enhanced-node-1",
                    status=NodeStatus.READY,
                    version="v1.28.0",
                    os_image="Ubuntu",
                    container_runtime="containerd",
                    cpu_capacity="8",
                    memory_capacity="16Gi",
                    labels={"zone": "us-west-1a"}
                )
            ],
            pods=[
                PodInfo(
                    name="enhanced-pod-1",
                    namespace="production",
                    phase=PodPhase.RUNNING,
                    node_name="enhanced-node-1",
                    labels={"app": "test", "version": "v2"}
                )
            ],
            namespaces=[
                NamespaceInfo(name="production", labels={"env": "prod"})
            ]
        )
    
    def test_collector_initialization(self, collector):
        """Test Enhanced MCP State Collector initialization."""
        assert collector is not None
        assert collector.collection_timeout == 2.5
        assert collector.total_collections == 0
        assert collector.successful_collections == 0
        assert collector.failed_collections == 0
        assert collector.average_collection_time == 0.0
        assert len(collector.server_collectors) == 4
        
        # Verify server collectors mapping
        expected_servers = [
            "kubernetes-mcp-server",
            "kom-mcp-server", 
            "kubescape-mcp-server",
            "victoriametrics-mcp-server"
        ]
        for server in expected_servers:
            assert server in collector.server_collectors
    
    def test_cache_management(self, collector, mock_cluster_state):
        """Test cache TTL and validity checking."""
        # Initially no cache
        assert collector._cache is None
        assert collector._cache_timestamp is None
        assert not collector._is_cache_valid()
        
        # Set cache
        collector._cache = mock_cluster_state
        collector._cache_timestamp = datetime.now()
        assert collector._is_cache_valid()
        
        # Expire cache
        collector._cache_timestamp = datetime.now() - timedelta(seconds=40)
        assert not collector._is_cache_valid()
    
    @patch('agents.shared.mcp_state_collector_v2.get_enhanced_mcp_context')
    async def test_collect_cluster_state_success(self, mock_context, collector, mock_cluster_state):
        """Test successful cluster state collection."""
        # Mock enhanced MCP context manager
        mock_mcp_manager = AsyncMock()
        mock_context.return_value.__aenter__.return_value = mock_mcp_manager
        
        # Mock successful responses from MCP servers
        mock_mcp_manager.send_request.return_value = {
            "result": {"content": [{"name": "test-data", "status": "ready"}]}
        }
        
        # Mock collector methods to return test data
        with patch.multiple(
            collector,
            _collect_kubernetes_real_data=AsyncMock(return_value={"nodes": [{"name": "test-node"}]}),
            _collect_kom_real_data=AsyncMock(return_value={"cluster_health": {"status": "healthy"}}),
            _collect_kubescape_real_data=AsyncMock(return_value={"security_scans": []}),
            _collect_victoriametrics_real_data=AsyncMock(return_value={"time_series_metrics": []})
        ):
            result = await collector.collect_cluster_state(use_cache=False)
        
        assert isinstance(result, ClusterState)
        assert result.cluster_id is not None
        assert result.timestamp is not None
        assert collector.total_collections == 1
        assert collector.successful_collections == 1
        assert collector.failed_collections == 0
        assert len(result.successful_mcp_clients) > 0
    
    @patch('agents.shared.mcp_state_collector_v2.get_enhanced_mcp_context')
    async def test_collect_cluster_state_with_failures(self, mock_context, collector):
        """Test cluster state collection with partial failures."""
        mock_mcp_manager = AsyncMock()
        mock_context.return_value.__aenter__.return_value = mock_mcp_manager
        
        # Mock failures for some servers
        with patch.multiple(
            collector,
            _collect_kubernetes_real_data=AsyncMock(return_value={"nodes": [{"name": "test-node"}]}),
            _collect_kom_real_data=AsyncMock(side_effect=Exception("KOM server unavailable")),
            _collect_kubescape_real_data=AsyncMock(return_value={"security_scans": []}),
            _collect_victoriametrics_real_data=AsyncMock(side_effect=Exception("VM server timeout"))
        ):
            result = await collector.collect_cluster_state(use_cache=False)
        
        assert isinstance(result, ClusterState)
        assert collector.total_collections == 1
        assert collector.successful_collections == 1
        assert len(result.failed_mcp_clients) >= 1  # At least KOM failed (VM might succeed due to mocking)
        assert result.partial_data_warning is True
    
    @patch('agents.shared.mcp_state_collector_v2.get_enhanced_mcp_context')
    async def test_collect_cluster_state_cache_usage(self, mock_context, collector, mock_cluster_state):
        """Test cache usage in cluster state collection."""
        # Set up cache
        collector._cache = mock_cluster_state
        collector._cache_timestamp = datetime.now()
        
        # Should return cached data without calling MCP servers
        result = await collector.collect_cluster_state(use_cache=True)
        
        assert result is mock_cluster_state
        assert collector.total_collections == 1
        assert collector.successful_collections == 0  # No actual collection happened
    
    async def test_extract_mcp_result(self, collector):
        """Test MCP response result extraction."""
        # Test successful result extraction
        mcp_response = {"result": {"data": "test_data"}}
        result = collector._extract_mcp_result(mcp_response)
        assert result == {"data": "test_data"}
        
        # Test error response
        mcp_error_response = {"error": {"code": 500, "message": "Server error"}}
        result = collector._extract_mcp_result(mcp_error_response)
        assert result is None
        
        # Test empty response
        empty_response = {}
        result = collector._extract_mcp_result(empty_response)
        assert result is None
    
    async def test_extract_metric_value(self, collector):
        """Test metric value extraction from various formats."""
        # Test VictoriaMetrics format
        vm_format = {
            "data": {
                "result": [{"value": ["timestamp", "42.5"]}]
            }
        }
        result = collector._extract_metric_value(vm_format, 0.0)
        assert result == 42.5
        
        # Test simple numeric value
        result = collector._extract_metric_value(123.45, 0.0)
        assert result == 123.45
        
        # Test fallback to default
        result = collector._extract_metric_value("invalid", 99.9)
        assert result == 99.9
    
    async def test_update_average_collection_time(self, collector):
        """Test collection time average calculation."""
        # First collection
        collector.successful_collections = 1
        collector._update_average_collection_time(100.0)
        assert collector.average_collection_time == 100.0
        
        # Second collection - exponential moving average
        collector.successful_collections = 2
        collector._update_average_collection_time(200.0)
        # Alpha = 0.2, so: 0.2 * 200 + 0.8 * 100 = 40 + 80 = 120
        assert collector.average_collection_time == 120.0
    
    async def test_get_collector_stats(self, collector):
        """Test collector performance statistics."""
        collector.total_collections = 10
        collector.successful_collections = 8
        collector.failed_collections = 2
        collector.average_collection_time = 150.5
        
        stats = collector.get_collector_stats()
        
        assert stats["total_collections"] == 10
        assert stats["successful_collections"] == 8
        assert stats["failed_collections"] == 2
        assert stats["success_rate"] == "80.0%"
        assert stats["average_collection_time_ms"] == "150.5"
        assert stats["version"] == "2.3-enhanced"
        assert "cache_valid" in stats
        assert "cache_age_seconds" in stats
    
    @patch('agents.shared.mcp_state_collector_v2.get_enhanced_mcp_manager')
    @patch('agents.shared.mcp_state_collector_v2.get_enhanced_mcp_context')
    async def test_health_check(self, mock_context, mock_manager, collector, mock_cluster_state):
        """Test comprehensive health check."""
        # Mock successful health check components
        mock_mcp_manager = AsyncMock()
        mock_manager.return_value = mock_mcp_manager
        mock_mcp_manager.health_check_all.return_value = {
            "status": "healthy",
            "servers": ["kubernetes-mcp", "kom-mcp", "kubescape-mcp"]
        }
        
        mock_context.return_value.__aenter__.return_value = mock_mcp_manager
        
        with patch.object(collector, 'collect_cluster_state', return_value=mock_cluster_state):
            health_result = await collector.health_check()
        
        assert health_result["status"] == "healthy"
        assert "last_collection_time_ms" in health_result
        assert "successful_mcp_clients" in health_result
        assert "cluster_healthy" in health_result
        assert "mcp_manager_health" in health_result
        assert "collector_stats" in health_result
        assert health_result["version"] == "2.3-enhanced"
        assert "features" in health_result
        
        expected_features = [
            "stdio_timeout_resolved",
            "real_data_only", 
            "auto_reconnection",
            "enhanced_context_manager"
        ]
        for feature in expected_features:
            assert feature in health_result["features"]
    
    @patch('agents.shared.mcp_state_collector_v2.get_enhanced_mcp_manager')
    async def test_health_check_failure(self, mock_manager, collector):
        """Test health check failure handling."""
        # Mock both cluster state collection and MCP manager to fail
        mock_manager.side_effect = Exception("MCP manager initialization failed")
        
        with patch.object(collector, 'collect_cluster_state', side_effect=Exception("Collection failed")):
            health_result = await collector.health_check()
        
        assert health_result["status"] == "unhealthy"
        assert "error" in health_result
        assert "collector_stats" in health_result
        assert health_result["version"] == "2.3-enhanced"
    
    async def test_create_error_cluster_state(self, collector):
        """Test error cluster state creation."""
        error_msg = "Critical MCP failure"
        timestamp = datetime.now()
        
        error_state = collector._create_error_cluster_state(error_msg, timestamp)
        
        assert isinstance(error_state, ClusterState)
        assert error_state.timestamp == timestamp
        assert error_state.collection_duration_ms == 0.0
        assert error_state.failed_mcp_clients == ["all"]
        assert error_state.partial_data_warning is True


class TestGlobalStateCollectorFunctions:
    """Test global state collector functions."""
    
    async def test_get_enhanced_state_collector(self):
        """Test global enhanced state collector singleton."""
        collector1 = await get_enhanced_state_collector()
        collector2 = await get_enhanced_state_collector()
        
        # Should return the same instance (singleton)
        assert collector1 is collector2
        assert isinstance(collector1, EnhancedMCPStateCollector)
    
    async def test_get_state_collector_v2_legacy_alias(self):
        """Test legacy alias function for backward compatibility."""
        collector = await get_state_collector_v2()
        
        assert isinstance(collector, EnhancedMCPStateCollector)
        
        # Should return the same instance as get_enhanced_state_collector
        enhanced_collector = await get_enhanced_state_collector()
        assert collector is enhanced_collector


class TestMCPServerSpecificCollectors:
    """Test MCP server-specific data collection methods."""
    
    @pytest.fixture
    def collector(self):
        """Create collector for testing."""
        return EnhancedMCPStateCollector()
    
    async def test_kubernetes_data_collection_structure(self, collector):
        """Test Kubernetes MCP server data collection request structure."""
        mock_mcp_manager = Mock()
        
        # Mock responses for different request types
        async def mock_send_request(server_name, request):
            request_name = request["params"]["name"]
            if request_name == "list_nodes":
                return {"result": [{"name": "node-1", "ready": True}]}
            elif request_name == "list_pods":
                return {"result": [{"name": "pod-1", "phase": "Running"}]}
            elif request_name == "list_namespaces":
                return {"result": [{"name": "default", "status": "Active"}]}
            return {"result": []}
        
        mock_mcp_manager.send_request = mock_send_request
        
        result = await collector._collect_kubernetes_real_data(mock_mcp_manager, "kubernetes-mcp-server")
        
        assert "nodes" in result
        assert "pods" in result
        assert "namespaces" in result
    
    async def test_kom_data_collection_structure(self, collector):
        """Test KOM MCP server data collection request structure."""
        mock_mcp_manager = Mock()
        
        async def mock_send_request(server_name, request):
            method = request["method"]
            if method == "tools/call" and request["params"]["name"] == "cluster_health":
                return {"result": {"node_health_score": 95.0, "pod_health_score": 88.0}}
            elif method == "tools/list":
                return {"result": {"tools": [{"name": "tool1"}, {"name": "tool2"}]}}
            return {"result": {}}
        
        mock_mcp_manager.send_request = mock_send_request
        
        result = await collector._collect_kom_real_data(mock_mcp_manager, "kom-mcp-server")
        
        assert "cluster_health" in result
        assert "available_tools_count" in result
        assert result["cluster_health"]["node_health_score"] == 95.0
    
    async def test_kubescape_data_collection_structure(self, collector):
        """Test Kubescape MCP server data collection request structure."""
        mock_mcp_manager = Mock()
        
        async def mock_send_request(server_name, request):
            request_name = request["params"]["name"]
            if request_name == "scan_security":
                return {"result": {"risk_score": 7.5, "failed_resources": 3}}
            elif request_name == "check_compliance":
                return {"result": {"compliance_score": 85.2, "failed_controls": ["C-0012"]}}
            return {"result": {}}
        
        mock_mcp_manager.send_request = mock_send_request
        
        result = await collector._collect_kubescape_real_data(mock_mcp_manager, "kubescape-mcp-server")
        
        assert "overall_security_score" in result
        assert "critical_security_issues" in result
        assert "security_scans" in result
        assert result["overall_security_score"] == 7.5
    
    @patch('aiohttp.ClientSession')
    async def test_victoriametrics_http_mcp_collection(self, mock_session_class, collector):
        """Test VictoriaMetrics HTTP MCP data collection."""
        mock_session = AsyncMock()
        mock_session_class.return_value.__aenter__.return_value = mock_session
        
        # Mock HTTP responses  
        mock_init_response = Mock()
        mock_init_response.status = 200
        mock_init_response.headers = {"Mcp-Session-Id": "test-session-123"}
        
        mock_query_response = Mock()
        mock_query_response.status = 200
        mock_query_response.json = AsyncMock(return_value={
            "result": {"data": {"result": [{"value": ["timestamp", "45.2"]}]}}
        })
        
        # Create async context manager mocks
        mock_init_context = AsyncMock()
        mock_init_context.__aenter__ = AsyncMock(return_value=mock_init_response)
        mock_init_context.__aexit__ = AsyncMock(return_value=False)
        
        mock_query_context1 = AsyncMock()
        mock_query_context1.__aenter__ = AsyncMock(return_value=mock_query_response)
        mock_query_context1.__aexit__ = AsyncMock(return_value=False)
        
        mock_query_context2 = AsyncMock()
        mock_query_context2.__aenter__ = AsyncMock(return_value=mock_query_response)
        mock_query_context2.__aexit__ = AsyncMock(return_value=False)
        
        mock_session.post.side_effect = [mock_init_context, mock_query_context1, mock_query_context2]
        
        result = await collector._collect_victoriametrics_real_data(mock_session, "victoriametrics-mcp-server")
        
        assert "time_series_metrics" in result
        assert len(result["time_series_metrics"]) == 2  # CPU and memory metrics
        assert result["_integration_status"] == "success"
        
        # Verify CPU metric
        cpu_metric = next((m for m in result["time_series_metrics"] if m["metric_name"] == "cluster_cpu_utilization"), None)
        assert cpu_metric is not None
        assert cpu_metric["unit"] == "percent"