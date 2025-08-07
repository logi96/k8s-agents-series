"""Cluster State Models for PEE Cycle Integration.

Real-time cluster state data models used by the MCP State Collector
to provide comprehensive cluster information for intelligent agent decision making.

Phase 1.1: Core component for Plan-Evaluate-Execute cycle.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union


class NodeStatus(Enum):
    """Kubernetes node status."""
    READY = "Ready"
    NOT_READY = "NotReady"
    UNKNOWN = "Unknown"
    SCHEDULING_DISABLED = "SchedulingDisabled"


class PodPhase(Enum):
    """Kubernetes pod phase."""
    PENDING = "Pending"
    RUNNING = "Running"
    SUCCEEDED = "Succeeded"
    FAILED = "Failed"
    UNKNOWN = "Unknown"


class DeploymentStatus(Enum):
    """ArgoCD deployment status."""
    HEALTHY = "Healthy"
    PROGRESSING = "Progressing"
    DEGRADED = "Degraded"
    SUSPENDED = "Suspended"
    MISSING = "Missing"
    UNKNOWN = "Unknown"


class SecuritySeverity(Enum):
    """Security vulnerability severity levels."""
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"
    NEGLIGIBLE = "Negligible"
    UNKNOWN = "Unknown"


@dataclass
class ResourceUsage:
    """Resource usage metrics."""
    cpu_usage_percent: float
    memory_usage_percent: float
    cpu_request: str
    cpu_limit: str
    memory_request: str
    memory_limit: str
    storage_usage: Optional[str] = None


@dataclass
class NodeInfo:
    """Kubernetes node information."""
    name: str
    status: NodeStatus
    version: str
    os_image: str
    container_runtime: str
    cpu_capacity: str
    memory_capacity: str
    storage_capacity: str
    cpu_allocatable: str
    memory_allocatable: str
    storage_allocatable: str
    resource_usage: Optional[ResourceUsage] = None
    conditions: List[Dict[str, Any]] = field(default_factory=list)
    labels: Dict[str, str] = field(default_factory=dict)
    annotations: Dict[str, str] = field(default_factory=dict)


@dataclass
class PodInfo:
    """Kubernetes pod information."""
    name: str
    namespace: str
    phase: PodPhase
    node_name: Optional[str]
    resource_usage: Optional[ResourceUsage] = None
    restart_count: int = 0
    age: str = ""
    labels: Dict[str, str] = field(default_factory=dict)
    owner_kind: Optional[str] = None
    owner_name: Optional[str] = None
    containers: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class NamespaceInfo:
    """Kubernetes namespace information."""
    name: str
    status: str
    age: str
    labels: Dict[str, str] = field(default_factory=dict)
    resource_quota: Optional[Dict[str, Any]] = None
    pod_count: int = 0
    service_count: int = 0


@dataclass
class MetricData:
    """Prometheus metric data."""
    metric_name: str
    value: Union[float, int]
    unit: str
    timestamp: datetime
    labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class ClusterHealthMetrics:
    """Overall cluster health metrics from KOM MCP."""
    cluster_status: str
    node_health_score: float
    pod_health_score: float
    resource_utilization_score: float
    error_rate: float
    warning_count: int
    critical_issues: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)


@dataclass
class LogEvent:
    """Log event from FluentBit."""
    timestamp: datetime
    level: str
    source: str
    namespace: str
    pod_name: str
    container: str
    message: str
    labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class ErrorPattern:
    """Error pattern analysis from logs."""
    pattern: str
    count: int
    first_seen: datetime
    last_seen: datetime
    affected_pods: List[str] = field(default_factory=list)
    severity: str = "medium"
    root_cause_suggestions: List[str] = field(default_factory=list)


@dataclass
class SecurityVulnerability:
    """Security vulnerability information."""
    cve_id: str
    severity: SecuritySeverity
    package_name: str
    current_version: str
    fixed_version: Optional[str]
    description: str
    score: Optional[float] = None
    vector: Optional[str] = None


@dataclass
class SecurityScanResult:
    """Kubescape security scan result."""
    resource_name: str
    resource_type: str
    namespace: str
    scan_timestamp: datetime
    total_vulnerabilities: int
    vulnerabilities_by_severity: Dict[str, int] = field(default_factory=dict)
    vulnerabilities: List[SecurityVulnerability] = field(default_factory=list)
    compliance_score: float = 0.0
    failed_controls: List[str] = field(default_factory=list)
    framework_results: Dict[str, Dict[str, Any]] = field(default_factory=dict)


@dataclass
class DeploymentInfo:
    """ArgoCD deployment information."""
    app_name: str
    namespace: str
    status: DeploymentStatus
    sync_status: str
    health_status: str
    target_revision: str
    actual_revision: str
    last_sync: Optional[datetime]
    sync_errors: List[str] = field(default_factory=list)
    resources: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class ClusterState:
    """Comprehensive cluster state aggregated from all MCP sources.
    
    This is the core data structure used by agents in the PEE cycle
    for making informed decisions based on real-time cluster state.
    """
    timestamp: datetime
    collection_duration_ms: float
    
    # Node and Pod Information (from kubernetes-mcp-server)
    nodes: List[NodeInfo] = field(default_factory=list)
    pods: List[PodInfo] = field(default_factory=list)
    namespaces: List[NamespaceInfo] = field(default_factory=list)
    
    # Performance Metrics (TODO: Phase 2에서 prometheus-mcp-server 통합 예정)
    metrics: List[MetricData] = field(default_factory=list)
    cluster_cpu_usage: float = 0.0
    cluster_memory_usage: float = 0.0
    cluster_storage_usage: float = 0.0
    
    # VictoriaMetrics Information (from victoriametrics-mcp-server)
    vm_alerts: List[Dict[str, Any]] = field(default_factory=list)
    performance_trends: List[Dict[str, Any]] = field(default_factory=list)
    vm_storage_info: Dict[str, Any] = field(default_factory=dict)
    
    # Health Information (from kom-mcp-server)
    cluster_health: Optional[ClusterHealthMetrics] = None
    
    # Log Analysis (TODO: Phase 3에서 fluentbit-mcp-server 통합 예정)
    recent_logs: List[LogEvent] = field(default_factory=list)
    error_patterns: List[ErrorPattern] = field(default_factory=list)
    
    # Security Information (from kubescape-mcp-server)
    security_scans: List[SecurityScanResult] = field(default_factory=list)
    overall_security_score: float = 0.0
    critical_security_issues: List[str] = field(default_factory=list)
    
    # Deployment Information (from argocd-mcp-server)
    deployments: List[DeploymentInfo] = field(default_factory=list)
    failed_deployments: List[str] = field(default_factory=list)
    
    # Collection Metadata
    successful_mcp_clients: List[str] = field(default_factory=list)
    failed_mcp_clients: List[str] = field(default_factory=list)
    partial_data_warning: bool = False
    
    def get_critical_issues(self) -> List[str]:
        """Get all critical issues across the cluster."""
        issues = []
        
        # Node issues
        not_ready_nodes = [node.name for node in self.nodes if node.status != NodeStatus.READY]
        if not_ready_nodes:
            issues.append(f"Nodes not ready: {', '.join(not_ready_nodes)}")
        
        # Pod issues
        failed_pods = [f"{pod.namespace}/{pod.name}" for pod in self.pods if pod.phase == PodPhase.FAILED]
        if failed_pods:
            issues.append(f"Failed pods: {', '.join(failed_pods[:5])}")
        
        # High restart pods
        high_restart_pods = [f"{pod.namespace}/{pod.name}" for pod in self.pods if pod.restart_count > 10]
        if high_restart_pods:
            issues.append(f"High restart pods: {', '.join(high_restart_pods[:3])}")
        
        # Security issues
        issues.extend(self.critical_security_issues)
        
        # Deployment issues
        if self.failed_deployments:
            issues.append(f"Failed deployments: {', '.join(self.failed_deployments[:3])}")
        
        # Health issues
        if self.cluster_health and self.cluster_health.critical_issues:
            issues.extend(self.cluster_health.critical_issues)
        
        return issues
    
    def get_resource_pressure_points(self) -> Dict[str, Any]:
        """Identify resource pressure points in the cluster."""
        pressure_points = {
            "high_cpu_nodes": [],
            "high_memory_nodes": [],
            "high_cpu_pods": [],
            "high_memory_pods": [],
            "resource_exhausted_namespaces": []
        }
        
        # Node pressure
        for node in self.nodes:
            if node.resource_usage:
                if node.resource_usage.cpu_usage_percent > 80:
                    pressure_points["high_cpu_nodes"].append(node.name)
                if node.resource_usage.memory_usage_percent > 80:
                    pressure_points["high_memory_nodes"].append(node.name)
        
        # Pod pressure
        for pod in self.pods:
            if pod.resource_usage:
                if pod.resource_usage.cpu_usage_percent > 90:
                    pressure_points["high_cpu_pods"].append(f"{pod.namespace}/{pod.name}")
                if pod.resource_usage.memory_usage_percent > 90:
                    pressure_points["high_memory_pods"].append(f"{pod.namespace}/{pod.name}")
        
        return pressure_points
    
    def get_optimization_opportunities(self) -> Dict[str, Any]:
        """Identify cost optimization opportunities."""
        opportunities = {
            "overprovisioned_pods": [],
            "idle_nodes": [],
            "underutilized_namespaces": [],
            "potential_savings": 0.0
        }
        
        # Overprovisioned pods (low usage but high requests)
        for pod in self.pods:
            if pod.resource_usage:
                if (pod.resource_usage.cpu_usage_percent < 20 and 
                    pod.resource_usage.memory_usage_percent < 20):
                    opportunities["overprovisioned_pods"].append(f"{pod.namespace}/{pod.name}")
        
        # Idle nodes (very low utilization)
        for node in self.nodes:
            if node.resource_usage:
                if (node.resource_usage.cpu_usage_percent < 10 and 
                    node.resource_usage.memory_usage_percent < 10):
                    opportunities["idle_nodes"].append(node.name)
        
        return opportunities
    
    def is_healthy(self) -> bool:
        """Check if the cluster is in a healthy state."""
        # Check for critical issues
        if len(self.get_critical_issues()) > 0:
            return False
        
        # Check node health
        ready_nodes = sum(1 for node in self.nodes if node.status == NodeStatus.READY)
        if ready_nodes < len(self.nodes) * 0.8:  # At least 80% nodes should be ready
            return False
        
        # Check overall health score if available
        if self.cluster_health and self.cluster_health.cluster_status != "healthy":
            return False
        
        return True
    
    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the cluster state."""
        return {
            "timestamp": self.timestamp.isoformat(),
            "collection_time_ms": self.collection_duration_ms,
            "nodes_total": len(self.nodes),
            "nodes_ready": sum(1 for node in self.nodes if node.status == NodeStatus.READY),
            "pods_total": len(self.pods),
            "pods_running": sum(1 for pod in self.pods if pod.phase == PodPhase.RUNNING),
            "pods_failed": sum(1 for pod in self.pods if pod.phase == PodPhase.FAILED),
            "namespaces_total": len(self.namespaces),
            "cluster_cpu_usage": f"{self.cluster_cpu_usage:.1f}%",
            "cluster_memory_usage": f"{self.cluster_memory_usage:.1f}%",
            "security_score": f"{self.overall_security_score:.1f}",
            "critical_issues_count": len(self.get_critical_issues()),
            "deployments_total": len(self.deployments),
            "failed_deployments_count": len(self.failed_deployments),
            "is_healthy": self.is_healthy(),
            "mcp_clients_successful": len(self.successful_mcp_clients),
            "mcp_clients_failed": len(self.failed_mcp_clients),
            "has_partial_data": self.partial_data_warning
        }