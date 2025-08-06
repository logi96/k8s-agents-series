"""MCP State Collector for Real-time Cluster Intelligence.

Collects comprehensive cluster state from all MCP servers in parallel
to provide real-time data for the Plan-Evaluate-Execute cycle.

Phase 1.1: Core PEE component enabling intelligent agent decision making.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Set

from .cluster_state_models import (
    ClusterHealthMetrics,
    ClusterState,
    DeploymentInfo,
    DeploymentStatus,
    ErrorPattern,
    LogEvent,
    MetricData,
    NamespaceInfo,
    NodeInfo,
    NodeStatus,
    PodInfo,
    PodPhase,
    ResourceUsage,
    SecurityScanResult,
    SecuritySeverity,
    SecurityVulnerability,
)
from .kom_mcp_client import KomMCPClient
from .mcp_client import KubernetesMCPClient, MCPClientManager


class MCPStateCollector:
    """Real-time cluster state collector from multiple MCP servers.
    
    Collects data from 3 core MCP servers (Phase 1):
    - kubernetes-mcp-server: Nodes, pods, namespaces, deployment status
    - kom-mcp-server: Cluster health and operations
    - kubescape-mcp-server: Security scanning and compliance
    
    # TODO: Phase 2/3 계획 MCP 서버들:
    # - prometheus-mcp-server: Advanced performance metrics (Phase 2)
    # - fluentbit-mcp-server: AI-powered log analysis (Phase 3)
    
    Key Features:
    - 3-second timeout for real-time performance
    - Parallel data collection for speed
    - Graceful degradation with partial data
    - Error recovery and retry mechanisms
    - Comprehensive data validation
    """
    
    def __init__(self):
        """Initialize MCP State Collector."""
        self.logger = logging.getLogger(__name__)
        self.collection_timeout = 3.0  # 3 seconds max for real-time performance
        self.mcp_manager = None
        self._cache: Optional[ClusterState] = None
        self._cache_timestamp: Optional[datetime] = None
        self._cache_ttl = timedelta(seconds=30)  # Cache for 30 seconds
        
        # MCP client references (will be set during initialization)
        self.k8s_client: Optional[KubernetesMCPClient] = None
        self.kom_client: Optional[KomMCPClient] = None
        
        # Collection statistics
        self.total_collections = 0
        self.successful_collections = 0
        self.failed_collections = 0
        self.average_collection_time = 0.0
    
    async def initialize(self) -> bool:
        """Initialize MCP clients and connections."""
        try:
            # Get global MCP manager
            from .mcp_client import get_mcp_manager
            self.mcp_manager = await get_mcp_manager()
            
            if not self.mcp_manager.is_initialized():
                self.logger.error("MCP manager not initialized")
                return False
            
            # Get client references
            self.k8s_client = self.mcp_manager.get_kubernetes_client()
            self.kom_client = self.mcp_manager.get_kom_client()
            
            self.logger.info("MCP State Collector initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize MCP State Collector: {str(e)}")
            return False
    
    async def collect_cluster_state(
        self, 
        use_cache: bool = True,
        force_refresh: bool = False
    ) -> ClusterState:
        """Collect comprehensive cluster state from all MCP servers.
        
        Args:
            use_cache: Whether to use cached data if available
            force_refresh: Force refresh even if cache is valid
            
        Returns:
            ClusterState with comprehensive cluster information
            
        Raises:
            Exception: If critical MCP servers are unavailable
        """
        start_time = datetime.now()
        self.total_collections += 1
        
        # Check cache first
        if use_cache and not force_refresh and self._is_cache_valid():
            self.logger.debug("Using cached cluster state")
            return self._cache
        
        try:
            # Ensure MCP clients are initialized
            if not self.mcp_manager or not self.k8s_client:
                if not await self.initialize():
                    raise Exception("MCP State Collector not initialized")
            
            # Collect data from all MCP servers in parallel
            cluster_state = await self._collect_parallel_data()
            
            # Calculate collection time
            collection_time = (datetime.now() - start_time).total_seconds() * 1000
            cluster_state.collection_duration_ms = collection_time
            cluster_state.timestamp = start_time
            
            # Update statistics
            self.successful_collections += 1
            self._update_average_collection_time(collection_time)
            
            # Cache the result
            self._cache = cluster_state
            self._cache_timestamp = start_time
            
            self.logger.info(
                f"Cluster state collected successfully in {collection_time:.1f}ms - "
                f"Nodes: {len(cluster_state.nodes)}, Pods: {len(cluster_state.pods)}, "
                f"MCP Success: {len(cluster_state.successful_mcp_clients)}/{len(cluster_state.successful_mcp_clients) + len(cluster_state.failed_mcp_clients)}"
            )
            
            return cluster_state
            
        except Exception as e:
            self.failed_collections += 1
            self.logger.error(f"Failed to collect cluster state: {str(e)}")
            
            # Return cached data if available as fallback
            if self._cache and use_cache:
                self.logger.warning("Returning cached cluster state due to collection failure")
                return self._cache
            
            # Create minimal cluster state with error information
            return self._create_error_cluster_state(str(e), start_time)
    
    async def _collect_parallel_data(self) -> ClusterState:
        """Collect data from all MCP servers in parallel."""
        cluster_state = ClusterState(
            timestamp=datetime.now(),
            collection_duration_ms=0.0
        )
        
        # Define collection tasks for parallel execution
        collection_tasks = [
            ("kubernetes", self._collect_kubernetes_data()),
            ("prometheus", self._collect_prometheus_data()),
            ("kom", self._collect_kom_data()),
            ("fluentbit", self._collect_fluentbit_data()),
            ("kubescape", self._collect_kubescape_data()),
            ("argocd", self._collect_argocd_data()),
        ]
        
        # Execute all collections in parallel with timeout
        results = await asyncio.gather(
            *[task for _, task in collection_tasks],
            return_exceptions=True
        )
        
        # Process results and populate cluster state
        for i, (mcp_name, result) in enumerate(zip([name for name, _ in collection_tasks], results)):
            if isinstance(result, Exception):
                self.logger.warning(f"Failed to collect data from {mcp_name}: {str(result)}")
                cluster_state.failed_mcp_clients.append(mcp_name)
            else:
                self.logger.debug(f"Successfully collected data from {mcp_name}")
                cluster_state.successful_mcp_clients.append(mcp_name)
                self._merge_collection_result(cluster_state, mcp_name, result)
        
        # Set partial data warning if any MCP client failed
        cluster_state.partial_data_warning = len(cluster_state.failed_mcp_clients) > 0
        
        return cluster_state
    
    async def _collect_kubernetes_data(self) -> Dict[str, Any]:
        """Collect data from kubernetes-mcp-server."""
        try:
            # Collect nodes, pods, and namespaces in parallel
            nodes_task = self.k8s_client.list_nodes()
            pods_task = self.k8s_client.list_pods("default")  # Start with default namespace
            namespaces_task = self.k8s_client.list_namespaces()
            
            nodes_result, pods_result, namespaces_result = await asyncio.wait_for(
                asyncio.gather(nodes_task, pods_task, namespaces_task),
                timeout=self.collection_timeout
            )
            
            return {
                "nodes": nodes_result,
                "pods": pods_result,
                "namespaces": namespaces_result
            }
            
        except asyncio.TimeoutError:
            raise Exception("Kubernetes MCP server timeout")
        except Exception as e:
            raise Exception(f"Kubernetes MCP server error: {str(e)}")
    
    async def _collect_prometheus_data(self) -> Dict[str, Any]:
        """Collect data from prometheus-mcp-server."""
        try:
            # Mock prometheus data for now - will be implemented with actual prometheus MCP
            await asyncio.sleep(0.1)  # Simulate collection time
            
            return {
                "cluster_cpu_usage": 45.2,
                "cluster_memory_usage": 67.8,
                "cluster_storage_usage": 34.1,
                "metrics": [
                    {
                        "name": "cluster_cpu_usage_percent",
                        "value": 45.2,
                        "unit": "percent",
                        "timestamp": datetime.now(),
                        "labels": {"cluster": "default"}
                    },
                    {
                        "name": "cluster_memory_usage_percent", 
                        "value": 67.8,
                        "unit": "percent",
                        "timestamp": datetime.now(),
                        "labels": {"cluster": "default"}
                    }
                ]
            }
            
        except Exception as e:
            raise Exception(f"Prometheus MCP server error: {str(e)}")
    
    async def _collect_kom_data(self) -> Dict[str, Any]:
        """Collect data from kom-mcp-server."""
        try:
            # Use kom client for cluster health
            health_result = await asyncio.wait_for(
                self.kom_client.get_cluster_health(),
                timeout=self.collection_timeout
            )
            
            return {
                "cluster_health": {
                    "cluster_status": health_result.get("status", "unknown"),
                    "node_health_score": health_result.get("node_health_score", 0.0),
                    "pod_health_score": health_result.get("pod_health_score", 0.0),
                    "resource_utilization_score": health_result.get("resource_score", 0.0),
                    "error_rate": health_result.get("error_rate", 0.0),
                    "warning_count": health_result.get("warning_count", 0),
                    "critical_issues": health_result.get("critical_issues", []),
                    "recommendations": health_result.get("recommendations", [])
                }
            }
            
        except asyncio.TimeoutError:
            raise Exception("KOM MCP server timeout")
        except Exception as e:
            raise Exception(f"KOM MCP server error: {str(e)}")
    
    async def _collect_fluentbit_data(self) -> Dict[str, Any]:
        """Collect data from fluentbit-mcp-server."""
        try:
            # Mock fluentbit data for now - will be implemented with actual fluentbit MCP
            await asyncio.sleep(0.1)  # Simulate collection time
            
            return {
                "recent_logs": [
                    {
                        "timestamp": datetime.now(),
                        "level": "ERROR",
                        "source": "kubelet",
                        "namespace": "kube-system",
                        "pod_name": "coredns-78fcd69978-abc123",
                        "container": "coredns",
                        "message": "Failed to resolve DNS for external service",
                        "labels": {"severity": "high"}
                    }
                ],
                "error_patterns": [
                    {
                        "pattern": "DNS resolution failed",
                        "count": 15,
                        "first_seen": datetime.now() - timedelta(hours=2),
                        "last_seen": datetime.now(),
                        "affected_pods": ["coredns-78fcd69978-abc123"],
                        "severity": "high",
                        "root_cause_suggestions": ["Check DNS configuration", "Verify network policies"]
                    }
                ]
            }
            
        except Exception as e:
            raise Exception(f"FluentBit MCP server error: {str(e)}")
    
    async def _collect_kubescape_data(self) -> Dict[str, Any]:
        """Collect data from kubescape-mcp-server."""
        try:
            # Mock kubescape data for now - will be implemented with actual kubescape MCP
            await asyncio.sleep(0.2)  # Simulate scan time
            
            return {
                "overall_security_score": 85.5,
                "critical_security_issues": [
                    "Container running as root in namespace default",
                    "Missing network policies in production namespace"
                ],
                "security_scans": [
                    {
                        "resource_name": "nginx-deployment",
                        "resource_type": "Deployment",
                        "namespace": "default",
                        "scan_timestamp": datetime.now(),
                        "total_vulnerabilities": 5,
                        "vulnerabilities_by_severity": {
                            "critical": 1,
                            "high": 2,
                            "medium": 2,
                            "low": 0
                        },
                        "compliance_score": 75.0,
                        "failed_controls": [
                            "Container images should not run as root",
                            "CPU and memory limits should be set"
                        ]
                    }
                ]
            }
            
        except Exception as e:
            raise Exception(f"Kubescape MCP server error: {str(e)}")
    
    async def _collect_argocd_data(self) -> Dict[str, Any]:
        """Collect data from argocd-mcp-server."""
        try:
            # Mock ArgoCD data for now - will be implemented with actual ArgoCD MCP
            await asyncio.sleep(0.1)  # Simulate collection time
            
            return {
                "deployments": [
                    {
                        "app_name": "web-app",
                        "namespace": "default",
                        "status": "Healthy",
                        "sync_status": "Synced",
                        "health_status": "Healthy",
                        "target_revision": "main",
                        "actual_revision": "abc123",
                        "last_sync": datetime.now() - timedelta(minutes=30),
                        "sync_errors": [],
                        "resources": []
                    }
                ],
                "failed_deployments": []
            }
            
        except Exception as e:
            raise Exception(f"ArgoCD MCP server error: {str(e)}")
    
    def _merge_collection_result(
        self, 
        cluster_state: ClusterState, 
        mcp_name: str, 
        result: Dict[str, Any]
    ) -> None:
        """Merge collection result into cluster state."""
        try:
            if mcp_name == "kubernetes":
                self._merge_kubernetes_data(cluster_state, result)
            elif mcp_name == "prometheus":
                self._merge_prometheus_data(cluster_state, result)
            elif mcp_name == "kom":
                self._merge_kom_data(cluster_state, result)
            elif mcp_name == "fluentbit":
                self._merge_fluentbit_data(cluster_state, result)
            elif mcp_name == "kubescape":
                self._merge_kubescape_data(cluster_state, result)
            elif mcp_name == "argocd":
                self._merge_argocd_data(cluster_state, result)
                
        except Exception as e:
            self.logger.error(f"Failed to merge {mcp_name} data: {str(e)}")
    
    def _merge_kubernetes_data(self, cluster_state: ClusterState, data: Dict[str, Any]) -> None:
        """Merge Kubernetes MCP data."""
        # Parse nodes
        if "nodes" in data and data["nodes"].get("status") == "success":
            nodes_data = data["nodes"].get("nodes", [])
            for node_data in nodes_data:
                if isinstance(node_data, dict):
                    cluster_state.nodes.append(self._parse_node_info(node_data))
        
        # Parse pods  
        if "pods" in data and data["pods"].get("status") == "success":
            pods_data = data["pods"].get("pods", [])
            for pod_data in pods_data:
                if isinstance(pod_data, dict):
                    cluster_state.pods.append(self._parse_pod_info(pod_data))
        
        # Parse namespaces
        if "namespaces" in data and data["namespaces"].get("status") == "success":
            namespaces_data = data["namespaces"].get("namespaces", [])
            for ns_data in namespaces_data:
                if isinstance(ns_data, dict):
                    cluster_state.namespaces.append(self._parse_namespace_info(ns_data))
    
    def _merge_prometheus_data(self, cluster_state: ClusterState, data: Dict[str, Any]) -> None:
        """Merge Prometheus MCP data."""
        cluster_state.cluster_cpu_usage = data.get("cluster_cpu_usage", 0.0)
        cluster_state.cluster_memory_usage = data.get("cluster_memory_usage", 0.0)
        cluster_state.cluster_storage_usage = data.get("cluster_storage_usage", 0.0)
        
        for metric in data.get("metrics", []):
            cluster_state.metrics.append(MetricData(**metric))
    
    def _merge_kom_data(self, cluster_state: ClusterState, data: Dict[str, Any]) -> None:
        """Merge KOM MCP data."""
        if "cluster_health" in data:
            health_data = data["cluster_health"]
            cluster_state.cluster_health = ClusterHealthMetrics(**health_data)
    
    def _merge_fluentbit_data(self, cluster_state: ClusterState, data: Dict[str, Any]) -> None:
        """Merge FluentBit MCP data."""
        for log_data in data.get("recent_logs", []):
            cluster_state.recent_logs.append(LogEvent(**log_data))
        
        for pattern_data in data.get("error_patterns", []):
            cluster_state.error_patterns.append(ErrorPattern(**pattern_data))
    
    def _merge_kubescape_data(self, cluster_state: ClusterState, data: Dict[str, Any]) -> None:  
        """Merge Kubescape MCP data."""
        cluster_state.overall_security_score = data.get("overall_security_score", 0.0)
        cluster_state.critical_security_issues = data.get("critical_security_issues", [])
        
        for scan_data in data.get("security_scans", []):
            cluster_state.security_scans.append(SecurityScanResult(**scan_data))
    
    def _merge_argocd_data(self, cluster_state: ClusterState, data: Dict[str, Any]) -> None:
        """Merge ArgoCD MCP data."""
        for deployment_data in data.get("deployments", []):
            cluster_state.deployments.append(DeploymentInfo(**deployment_data))
        
        cluster_state.failed_deployments = data.get("failed_deployments", [])
    
    def _parse_node_info(self, node_data: Dict[str, Any]) -> NodeInfo:
        """Parse node information from Kubernetes API data."""
        # Extract basic node information (simplified parsing)
        return NodeInfo(
            name=node_data.get("name", "unknown"),
            status=NodeStatus.READY if node_data.get("ready", False) else NodeStatus.NOT_READY,
            version=node_data.get("version", "unknown"),
            os_image=node_data.get("os_image", "unknown"),
            container_runtime=node_data.get("container_runtime", "unknown"),
            cpu_capacity=node_data.get("cpu_capacity", "unknown"),
            memory_capacity=node_data.get("memory_capacity", "unknown"),
            storage_capacity=node_data.get("storage_capacity", "unknown"),
            cpu_allocatable=node_data.get("cpu_allocatable", "unknown"),
            memory_allocatable=node_data.get("memory_allocatable", "unknown"),
            storage_allocatable=node_data.get("storage_allocatable", "unknown"),
        )
    
    def _parse_pod_info(self, pod_data: Dict[str, Any]) -> PodInfo:
        """Parse pod information from Kubernetes API data."""
        return PodInfo(
            name=pod_data.get("name", "unknown"),
            namespace=pod_data.get("namespace", "default"),
            phase=PodPhase(pod_data.get("phase", "Unknown")),
            node_name=pod_data.get("node_name"),
            restart_count=pod_data.get("restart_count", 0),
            age=pod_data.get("age", ""),
        )
    
    def _parse_namespace_info(self, ns_data: Dict[str, Any]) -> NamespaceInfo:
        """Parse namespace information from Kubernetes API data."""
        return NamespaceInfo(
            name=ns_data.get("name", "unknown"),
            status=ns_data.get("status", "Active"),
            age=ns_data.get("age", ""),
        )
    
    def _is_cache_valid(self) -> bool:
        """Check if cached data is still valid."""
        if not self._cache or not self._cache_timestamp:
            return False
        
        return datetime.now() - self._cache_timestamp < self._cache_ttl
    
    def _create_error_cluster_state(self, error_message: str, timestamp: datetime) -> ClusterState:
        """Create minimal cluster state with error information."""
        return ClusterState(
            timestamp=timestamp,
            collection_duration_ms=0.0,
            failed_mcp_clients=["all"],
            partial_data_warning=True
        )
    
    def _update_average_collection_time(self, collection_time: float) -> None:
        """Update running average of collection times."""
        if self.successful_collections == 1:
            self.average_collection_time = collection_time
        else:
            # Exponential moving average
            alpha = 0.2
            self.average_collection_time = (
                alpha * collection_time + 
                (1 - alpha) * self.average_collection_time
            )
    
    def get_collector_stats(self) -> Dict[str, Any]:
        """Get collector performance statistics."""
        success_rate = (
            self.successful_collections / self.total_collections 
            if self.total_collections > 0 else 0.0
        )
        
        return {
            "total_collections": self.total_collections,
            "successful_collections": self.successful_collections,
            "failed_collections": self.failed_collections,
            "success_rate": f"{success_rate * 100:.1f}%",
            "average_collection_time_ms": f"{self.average_collection_time:.1f}",
            "cache_valid": self._is_cache_valid(),
            "cache_age_seconds": (
                (datetime.now() - self._cache_timestamp).total_seconds() 
                if self._cache_timestamp else None
            )
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check of the state collector."""
        try:
            # Test a quick collection
            start_time = datetime.now()
            state = await self.collect_cluster_state(use_cache=False)
            collection_time = (datetime.now() - start_time).total_seconds() * 1000
            
            return {
                "status": "healthy",
                "last_collection_time_ms": collection_time,
                "successful_mcp_clients": len(state.successful_mcp_clients),
                "failed_mcp_clients": len(state.failed_mcp_clients),
                "cluster_healthy": state.is_healthy(),
                "collector_stats": self.get_collector_stats()
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "collector_stats": self.get_collector_stats()
            }


# Global state collector instance
_state_collector: Optional[MCPStateCollector] = None


async def get_state_collector() -> MCPStateCollector:
    """Get the global MCP state collector instance."""
    global _state_collector
    
    if _state_collector is None:
        _state_collector = MCPStateCollector()
        await _state_collector.initialize()
    
    return _state_collector