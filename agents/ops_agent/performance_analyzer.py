"""Performance Analyzer for K8s OpsAgent.

Advanced performance analysis engine that provides intelligent insights
into cluster performance issues and optimization opportunities.

Phase 2.1: TeamA Operations & Performance - Core analysis engine.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from ..shared.cluster_state_models import (
    ClusterState,
    ErrorPattern,
    MetricData,
    NodeInfo,
    PodInfo,
    ResourceUsage,
)
from ..shared.evaluation_models import K8sPlan, PlanType


@dataclass
class PerformanceIssue:
    """Identified performance issue."""
    issue_id: str
    severity: str  # critical, high, medium, low
    category: str  # cpu, memory, storage, network, application
    title: str
    description: str
    affected_resources: List[str] = field(default_factory=list)
    metrics: Dict[str, float] = field(default_factory=dict)
    root_cause: Optional[str] = None
    impact_score: float = 0.0  # 0-100 scale
    resolution_priority: int = 1  # 1-10 priority
    estimated_fix_time: int = 0  # minutes
    recommendations: List[str] = field(default_factory=list)


@dataclass
class PerformanceOptimization:
    """Performance optimization opportunity."""
    optimization_id: str
    type: str  # resource_adjustment, scaling, configuration, architecture
    title: str
    description: str
    target_resources: List[str] = field(default_factory=list)
    expected_improvement: str = ""
    implementation_steps: List[str] = field(default_factory=list)
    risk_level: str = "medium"
    estimated_savings: Optional[str] = None
    prerequisites: List[str] = field(default_factory=list)


@dataclass
class PerformanceAnalysisResult:
    """Complete performance analysis result."""
    analysis_id: str
    timestamp: datetime
    cluster_health_score: float  # 0-100
    overall_status: str  # healthy, degraded, critical
    
    # Issues and optimizations
    critical_issues: List[PerformanceIssue] = field(default_factory=list)
    performance_issues: List[PerformanceIssue] = field(default_factory=list)
    optimization_opportunities: List[PerformanceOptimization] = field(default_factory=list)
    
    # Summary metrics
    total_issues: int = 0
    total_optimizations: int = 0
    estimated_total_improvement: str = ""
    
    # Recommendations
    immediate_actions: List[str] = field(default_factory=list)
    long_term_recommendations: List[str] = field(default_factory=list)


class PerformanceAnalyzer:
    """Advanced K8s cluster performance analyzer.
    
    Provides comprehensive performance analysis including:
    - Resource utilization analysis
    - Performance bottleneck identification
    - Optimization opportunity detection
    - Root cause analysis for performance issues
    - Intelligent recommendations with impact scoring
    """
    
    def __init__(self):
        """Initialize Performance Analyzer."""
        self.logger = logging.getLogger(__name__)
        
        # Analysis thresholds
        self.cpu_warning_threshold = 70.0
        self.cpu_critical_threshold = 85.0
        self.memory_warning_threshold = 75.0
        self.memory_critical_threshold = 90.0
        self.disk_warning_threshold = 80.0
        self.disk_critical_threshold = 95.0
        
        # Performance baselines (would be learned from historical data)
        self.baseline_response_time = 200.0  # ms
        self.baseline_throughput = 1000.0  # requests/sec
        self.baseline_error_rate = 0.01  # 1%
        
        # Analysis statistics
        self.analyses_performed = 0
        self.issues_identified = 0
        self.optimizations_suggested = 0
        
        # VictoriaMetrics integration for enhanced metrics
        self.vm_integration_enabled = False
        self.vm_historical_data = {}  # Cache for historical VictoriaMetrics data
        self.vm_trend_analysis_window = timedelta(hours=1)  # Analysis time window
    
    async def analyze_cluster_performance(
        self, 
        cluster_state: ClusterState,
        context: Optional[Dict[str, Any]] = None
    ) -> PerformanceAnalysisResult:
        """Perform comprehensive cluster performance analysis.
        
        Args:
            cluster_state: Current cluster state from MCP collectors
            context: Additional analysis context
            
        Returns:
            Detailed performance analysis with issues and optimizations
        """
        analysis_id = f"perf_analysis_{int(datetime.now().timestamp() * 1000)}"
        self.analyses_performed += 1
        
        self.logger.info(f"Starting performance analysis {analysis_id}")
        
        try:
            # Initialize analysis result
            result = PerformanceAnalysisResult(
                analysis_id=analysis_id,
                timestamp=cluster_state.timestamp,
                cluster_health_score=0.0,
                overall_status="unknown"
            )
            
            # Perform different analysis components
            await self._analyze_resource_utilization(cluster_state, result)
            await self._analyze_performance_bottlenecks(cluster_state, result)
            await self._analyze_application_performance(cluster_state, result)
            await self._identify_optimization_opportunities(cluster_state, result)
            await self._calculate_health_score(cluster_state, result)
            
            # Generate recommendations
            self._generate_recommendations(result)
            
            # Update statistics
            self.issues_identified += len(result.performance_issues) + len(result.critical_issues)
            self.optimizations_suggested += len(result.optimization_opportunities)
            
            self.logger.info(
                f"Performance analysis completed - Issues: {result.total_issues}, "
                f"Optimizations: {result.total_optimizations}, "
                f"Health Score: {result.cluster_health_score:.1f}"
            )
            
            return result
            
        except Exception as e:
            self.logger.error(f"Performance analysis failed: {str(e)}")
            raise Exception(f"Performance analysis failed: {str(e)}")
    
    async def analyze_with_victoriametrics(
        self, 
        cluster_state: ClusterState,
        context: Optional[Dict[str, Any]] = None
    ) -> PerformanceAnalysisResult:
        """Enhanced performance analysis with VictoriaMetrics time-series data.
        
        Args:
            cluster_state: Current cluster state with VictoriaMetrics data
            context: Additional analysis context
            
        Returns:
            Enhanced performance analysis with trend analysis
        """
        # First perform standard analysis
        result = await self.analyze_cluster_performance(cluster_state, context)
        
        # Check if VictoriaMetrics data is available
        if not hasattr(cluster_state, 'vm_alerts') or not cluster_state.vm_alerts:
            self.logger.debug("No VictoriaMetrics data available, using standard analysis")
            return result
        
        self.vm_integration_enabled = True
        self.logger.info("Enhancing performance analysis with VictoriaMetrics data")
        
        # Enhance with VM-specific analysis
        await self._analyze_victoriametrics_trends(cluster_state, result)
        await self._analyze_victoriametrics_alerts(cluster_state, result)
        await self._analyze_performance_trends(cluster_state, result)
        
        # Update health score with trend data
        await self._recalculate_health_with_trends(cluster_state, result)
        
        return result
    
    async def _analyze_victoriametrics_trends(
        self,
        cluster_state: ClusterState,
        result: PerformanceAnalysisResult
    ) -> None:
        """Analyze performance trends from VictoriaMetrics data."""
        if not hasattr(cluster_state, 'performance_trends'):
            return
            
        for trend in cluster_state.performance_trends:
            trend_metric = trend.get("metric", "")
            direction = trend.get("direction", "stable")
            rate_of_change = trend.get("rate_of_change", 0.0)
            confidence = trend.get("confidence", 0.0)
            
            # Analyze concerning trends
            if direction == "increasing" and confidence > 0.8:
                if "cpu" in trend_metric.lower() and rate_of_change > 5.0:
                    issue = PerformanceIssue(
                        issue_id=f"vm_trend_cpu_increasing",
                        severity="high",
                        category="cpu",
                        title="CPU usage trending upward",
                        description=f"CPU usage increasing at {rate_of_change:.1f}% per hour "
                                   f"with {confidence * 100:.1f}% confidence",
                        affected_resources=["cluster"],
                        metrics={"rate_of_change": rate_of_change, "confidence": confidence},
                        root_cause="Resource demand growth or application inefficiency",
                        impact_score=70.0,
                        resolution_priority=2,
                        estimated_fix_time=60,
                        recommendations=[
                            "Monitor CPU trends closely for next hour",
                            "Prepare scaling strategies",
                            "Investigate recent deployments or traffic changes"
                        ]
                    )
                    result.performance_issues.append(issue)
                
                elif "memory" in trend_metric.lower() and rate_of_change > 3.0:
                    issue = PerformanceIssue(
                        issue_id=f"vm_trend_memory_increasing",
                        severity="high",
                        category="memory",
                        title="Memory usage trending upward",
                        description=f"Memory usage increasing at {rate_of_change:.1f}% per hour "
                                   f"with {confidence * 100:.1f}% confidence",
                        affected_resources=["cluster"],
                        metrics={"rate_of_change": rate_of_change, "confidence": confidence},
                        root_cause="Memory leaks or increased workload",
                        impact_score=75.0,
                        resolution_priority=2,
                        estimated_fix_time=45,
                        recommendations=[
                            "Identify memory-intensive processes",
                            "Check for memory leaks in applications",
                            "Consider preemptive scaling"
                        ]
                    )
                    result.performance_issues.append(issue)
    
    async def _analyze_victoriametrics_alerts(
        self,
        cluster_state: ClusterState,
        result: PerformanceAnalysisResult
    ) -> None:
        """Process VictoriaMetrics alerts."""
        if not hasattr(cluster_state, 'vm_alerts'):
            return
            
        for alert in cluster_state.vm_alerts:
            alert_name = alert.get("alert_name", "")
            severity = alert.get("severity", "info")
            status = alert.get("status", "resolved")
            message = alert.get("message", "")
            
            if status == "firing":
                # Convert VM alert to performance issue
                vm_severity = "critical" if severity == "critical" else "high"
                issue = PerformanceIssue(
                    issue_id=f"vm_alert_{alert_name.lower()}",
                    severity=vm_severity,
                    category="monitoring",
                    title=f"VictoriaMetrics Alert: {alert_name}",
                    description=message,
                    affected_resources=["cluster"],
                    metrics={"alert_severity": severity},
                    root_cause="Threshold exceeded based on time-series analysis",
                    impact_score=85.0 if severity == "critical" else 65.0,
                    resolution_priority=1 if severity == "critical" else 2,
                    estimated_fix_time=30,
                    recommendations=[
                        "Investigate alert condition immediately",
                        "Check related metrics in VictoriaMetrics",
                        "Implement corrective actions per runbook"
                    ]
                )
                
                if vm_severity == "critical":
                    result.critical_issues.append(issue)
                else:
                    result.performance_issues.append(issue)
    
    async def _analyze_performance_trends(
        self,
        cluster_state: ClusterState,
        result: PerformanceAnalysisResult
    ) -> None:
        """Analyze time-series metrics for performance patterns."""
        if not hasattr(cluster_state, 'time_series_metrics'):
            return
            
        # Look for optimization opportunities based on VM data
        vm_metrics = getattr(cluster_state, 'time_series_metrics', [])
        network_metrics = [m for m in vm_metrics if 'network' in m.get('metric_name', '')]
        disk_metrics = [m for m in vm_metrics if 'disk' in m.get('metric_name', '')]
        
        # Network I/O optimization opportunities
        for metric in network_metrics:
            if metric.get('value', 0) > 10_000_000:  # > 10MB/s
                optimization = PerformanceOptimization(
                    optimization_id="vm_network_optimization",
                    type="configuration",
                    title="Optimize high network I/O",
                    description=f"Network I/O at {metric.get('value', 0) / 1_000_000:.1f} MB/s - "
                               f"consider optimizing data transfer patterns",
                    target_resources=["network-intensive-workloads"],
                    expected_improvement="Reduce network overhead by 15-25%",
                    implementation_steps=[
                        "Identify high network I/O workloads",
                        "Implement data compression",
                        "Optimize service mesh configuration",
                        "Consider local caching strategies"
                    ],
                    risk_level="low",
                    estimated_savings="10-20% network cost reduction"
                )
                result.optimization_opportunities.append(optimization)
        
        # Disk I/O optimization opportunities
        for metric in disk_metrics:
            if metric.get('value', 0) > 1000:  # > 1000 IOPS
                optimization = PerformanceOptimization(
                    optimization_id="vm_disk_optimization",
                    type="resource_adjustment",
                    title="Optimize disk I/O patterns",
                    description=f"Disk I/O at {metric.get('value', 0):.1f} IOPS - "
                               f"consider storage optimization",
                    target_resources=["storage-intensive-workloads"],
                    expected_improvement="Reduce disk latency by 20-30%",
                    implementation_steps=[
                        "Analyze disk access patterns",
                        "Implement SSD storage for high IOPS workloads",
                        "Optimize database query patterns",
                        "Configure appropriate storage classes"
                    ],
                    risk_level="medium",
                    prerequisites=["Storage performance analysis"]
                )
                result.optimization_opportunities.append(optimization)
    
    async def _recalculate_health_with_trends(
        self,
        cluster_state: ClusterState,
        result: PerformanceAnalysisResult
    ) -> None:
        """Recalculate health score incorporating trend analysis."""
        # Get current health score
        current_score = result.cluster_health_score
        
        # Adjust score based on trend analysis
        if hasattr(cluster_state, 'performance_trends'):
            for trend in cluster_state.performance_trends:
                direction = trend.get("direction", "stable")
                confidence = trend.get("confidence", 0.0)
                rate = trend.get("rate_of_change", 0.0)
                
                if direction == "increasing" and confidence > 0.8:
                    # Deduct points for concerning upward trends
                    if rate > 3.0:  # Significant rate of change
                        current_score -= (rate * confidence * 2)
                elif direction == "decreasing" and confidence > 0.8:
                    # Add points for improving trends
                    if rate > 2.0:
                        current_score += (rate * confidence * 1)
        
        # Consider VictoriaMetrics storage efficiency
        if hasattr(cluster_state, 'vm_storage_info'):
            storage_info = cluster_state.vm_storage_info
            compression_ratio = storage_info.get('compression_ratio', 1.0)
            query_performance = storage_info.get('query_performance_ms', 1000.0)
            
            # Bonus for good compression (storage efficiency)
            if compression_ratio > 5.0:
                current_score += 2.0
                
            # Bonus for fast queries
            if query_performance < 100.0:
                current_score += 3.0
        
        # Update final score
        result.cluster_health_score = max(0.0, min(100.0, current_score))
        
        # Update status based on enhanced score
        if result.cluster_health_score >= 85:
            result.overall_status = "healthy"
        elif result.cluster_health_score >= 65:
            result.overall_status = "degraded"
        else:
            result.overall_status = "critical"
    
    async def _analyze_resource_utilization(
        self, 
        cluster_state: ClusterState, 
        result: PerformanceAnalysisResult
    ) -> None:
        """Analyze cluster resource utilization patterns."""
        # Node-level resource analysis
        for node in cluster_state.nodes:
            if node.resource_usage:
                # CPU analysis
                if node.resource_usage.cpu_usage_percent > self.cpu_critical_threshold:
                    issue = PerformanceIssue(
                        issue_id=f"cpu_critical_{node.name}",
                        severity="critical",
                        category="cpu",
                        title=f"Critical CPU usage on node {node.name}",
                        description=f"Node {node.name} CPU usage is {node.resource_usage.cpu_usage_percent:.1f}%, "
                                   f"exceeding critical threshold of {self.cpu_critical_threshold}%",
                        affected_resources=[node.name],
                        metrics={"cpu_usage": node.resource_usage.cpu_usage_percent},
                        impact_score=90.0,
                        resolution_priority=1,
                        estimated_fix_time=15,
                        recommendations=[
                            f"Scale out workloads from node {node.name}",
                            "Consider adding more nodes to the cluster",
                            "Review resource requests and limits"
                        ]
                    )
                    result.critical_issues.append(issue)
                
                elif node.resource_usage.cpu_usage_percent > self.cpu_warning_threshold:
                    issue = PerformanceIssue(
                        issue_id=f"cpu_warning_{node.name}",
                        severity="medium",
                        category="cpu",
                        title=f"High CPU usage on node {node.name}",
                        description=f"Node {node.name} CPU usage is {node.resource_usage.cpu_usage_percent:.1f}%, "
                                   f"approaching warning threshold",
                        affected_resources=[node.name],
                        metrics={"cpu_usage": node.resource_usage.cpu_usage_percent},
                        impact_score=60.0,
                        resolution_priority=3,
                        estimated_fix_time=30,
                        recommendations=[
                            "Monitor CPU trends closely",
                            "Consider proactive scaling",
                            "Review workload distribution"
                        ]
                    )
                    result.performance_issues.append(issue)
                
                # Memory analysis
                if node.resource_usage.memory_usage_percent > self.memory_critical_threshold:
                    issue = PerformanceIssue(
                        issue_id=f"memory_critical_{node.name}",
                        severity="critical",
                        category="memory",
                        title=f"Critical memory usage on node {node.name}",
                        description=f"Node {node.name} memory usage is {node.resource_usage.memory_usage_percent:.1f}%, "
                                   f"risking OOM conditions",
                        affected_resources=[node.name],
                        metrics={"memory_usage": node.resource_usage.memory_usage_percent},
                        impact_score=95.0,
                        resolution_priority=1,
                        estimated_fix_time=10,
                        recommendations=[
                            f"Immediately drain workloads from node {node.name}",
                            "Add memory to the node or add new nodes",
                            "Identify memory-intensive pods for optimization"
                        ]
                    )
                    result.critical_issues.append(issue)
        
        # Pod-level resource analysis
        for pod in cluster_state.pods:
            if pod.resource_usage and pod.phase.value == "Running":
                # Check for resource starvation
                if (pod.resource_usage.cpu_usage_percent > 95.0 or 
                    pod.resource_usage.memory_usage_percent > 95.0):
                    
                    issue = PerformanceIssue(
                        issue_id=f"resource_starvation_{pod.namespace}_{pod.name}",
                        severity="high",
                        category="resource_starvation",
                        title=f"Resource starvation in pod {pod.namespace}/{pod.name}",
                        description=f"Pod is consuming {pod.resource_usage.cpu_usage_percent:.1f}% CPU, "
                                   f"{pod.resource_usage.memory_usage_percent:.1f}% memory",
                        affected_resources=[f"{pod.namespace}/{pod.name}"],
                        metrics={
                            "cpu_usage": pod.resource_usage.cpu_usage_percent,
                            "memory_usage": pod.resource_usage.memory_usage_percent
                        },
                        impact_score=75.0,
                        resolution_priority=2,
                        estimated_fix_time=20,
                        recommendations=[
                            "Increase resource limits for the pod",
                            "Scale horizontally if possible",
                            "Investigate application-level optimization"
                        ]
                    )
                    result.performance_issues.append(issue)
                
                # Check for pods with high restart counts
                if pod.restart_count > 5:
                    issue = PerformanceIssue(
                        issue_id=f"frequent_restarts_{pod.namespace}_{pod.name}",
                        severity="medium",
                        category="stability",
                        title=f"Frequent restarts in pod {pod.namespace}/{pod.name}",
                        description=f"Pod has restarted {pod.restart_count} times, indicating instability",
                        affected_resources=[f"{pod.namespace}/{pod.name}"],
                        metrics={"restart_count": pod.restart_count},
                        impact_score=50.0,
                        resolution_priority=4,
                        estimated_fix_time=45,
                        recommendations=[
                            "Check pod logs for error patterns",
                            "Review liveness and readiness probes",
                            "Investigate resource constraints"
                        ]
                    )
                    result.performance_issues.append(issue)
    
    async def _analyze_performance_bottlenecks(
        self, 
        cluster_state: ClusterState, 
        result: PerformanceAnalysisResult
    ) -> None:
        """Identify performance bottlenecks in the cluster."""
        # Analyze error patterns from logs
        for error_pattern in cluster_state.error_patterns:
            if error_pattern.count > 10:  # Frequent errors
                severity = "critical" if error_pattern.count > 50 else "high"
                issue = PerformanceIssue(
                    issue_id=f"error_pattern_{hash(error_pattern.pattern)}",
                    severity=severity,
                    category="application",
                    title=f"Frequent error pattern: {error_pattern.pattern}",
                    description=f"Error pattern '{error_pattern.pattern}' occurred {error_pattern.count} times, "
                               f"affecting {len(error_pattern.affected_pods)} pods",
                    affected_resources=error_pattern.affected_pods,
                    metrics={"error_count": error_pattern.count},
                    root_cause=error_pattern.root_cause_suggestions[0] if error_pattern.root_cause_suggestions else None,
                    impact_score=min(error_pattern.count * 2, 100),
                    resolution_priority=1 if severity == "critical" else 2,
                    estimated_fix_time=60,
                    recommendations=error_pattern.root_cause_suggestions or ["Investigate error logs"]
                )
                
                if severity == "critical":
                    result.critical_issues.append(issue)
                else:
                    result.performance_issues.append(issue)
        
        # Analyze metrics for performance anomalies
        for metric in cluster_state.metrics:
            if metric.metric_name == "cluster_cpu_usage_percent" and metric.value > self.cpu_critical_threshold:
                issue = PerformanceIssue(
                    issue_id="cluster_cpu_bottleneck",
                    severity="critical",
                    category="cpu",
                    title="Cluster-wide CPU bottleneck",
                    description=f"Overall cluster CPU usage is {metric.value:.1f}%, indicating system-wide bottleneck",
                    affected_resources=["cluster"],
                    metrics={"cluster_cpu": metric.value},
                    impact_score=85.0,
                    resolution_priority=1,
                    estimated_fix_time=30,
                    recommendations=[
                        "Add more compute nodes to the cluster",
                        "Optimize high-CPU workloads",
                        "Implement horizontal pod autoscaling"
                    ]
                )
                result.critical_issues.append(issue)
    
    async def _analyze_application_performance(
        self, 
        cluster_state: ClusterState, 
        result: PerformanceAnalysisResult
    ) -> None:
        """Analyze application-level performance issues."""
        # This would integrate with APM tools, for now we'll use heuristics
        
        # Check for pods in non-running states
        failed_pods = [pod for pod in cluster_state.pods if pod.phase.value == "Failed"]
        if failed_pods:
            issue = PerformanceIssue(
                issue_id="failed_pods",
                severity="high",
                category="application",
                title=f"Failed pods detected ({len(failed_pods)} total)",
                description=f"Found {len(failed_pods)} pods in Failed state, indicating application issues",
                affected_resources=[f"{pod.namespace}/{pod.name}" for pod in failed_pods[:5]],
                metrics={"failed_pod_count": len(failed_pods)},
                impact_score=70.0,
                resolution_priority=2,
                estimated_fix_time=45,
                recommendations=[
                    "Investigate pod failure reasons",
                    "Check container logs and events",
                    "Review deployment configurations"
                ]
            )
            result.performance_issues.append(issue)
        
        # Check for pending pods (scheduling issues)
        pending_pods = [pod for pod in cluster_state.pods if pod.phase.value == "Pending"]
        if pending_pods:
            issue = PerformanceIssue(
                issue_id="pending_pods",
                severity="medium",
                category="scheduling",
                title=f"Pending pods detected ({len(pending_pods)} total)",
                description=f"Found {len(pending_pods)} pods in Pending state, indicating scheduling constraints",
                affected_resources=[f"{pod.namespace}/{pod.name}" for pod in pending_pods[:5]],
                metrics={"pending_pod_count": len(pending_pods)},
                impact_score=40.0,
                resolution_priority=3,
                estimated_fix_time=30,
                recommendations=[
                    "Check node resource availability",
                    "Review pod resource requests",
                    "Investigate taints and tolerations"
                ]
            )
            result.performance_issues.append(issue)
    
    async def _identify_optimization_opportunities(
        self, 
        cluster_state: ClusterState, 
        result: PerformanceAnalysisResult
    ) -> None:
        """Identify performance optimization opportunities."""
        # Check for overprovisioned resources
        underutilized_nodes = []
        for node in cluster_state.nodes:
            if (node.resource_usage and 
                node.resource_usage.cpu_usage_percent < 20.0 and 
                node.resource_usage.memory_usage_percent < 30.0):
                underutilized_nodes.append(node.name)
        
        if underutilized_nodes:
            optimization = PerformanceOptimization(
                optimization_id="consolidate_underutilized_nodes",
                type="resource_adjustment",
                title="Consolidate underutilized nodes",
                description=f"Found {len(underutilized_nodes)} underutilized nodes that could be consolidated",
                target_resources=underutilized_nodes,
                expected_improvement="Reduce cluster costs by 20-40%",
                implementation_steps=[
                    "Drain workloads from underutilized nodes",
                    "Migrate workloads to other nodes",
                    "Remove or scale down underutilized nodes"
                ],
                risk_level="medium",
                estimated_savings="20-40% cost reduction",
                prerequisites=["Ensure adequate capacity on other nodes"]
            )
            result.optimization_opportunities.append(optimization)
        
        # Check for pods without resource limits
        pods_without_limits = []
        for pod in cluster_state.pods:
            if (pod.resource_usage and 
                not pod.resource_usage.cpu_limit and 
                not pod.resource_usage.memory_limit):
                pods_without_limits.append(f"{pod.namespace}/{pod.name}")
        
        if pods_without_limits:
            optimization = PerformanceOptimization(
                optimization_id="add_resource_limits",
                type="configuration",
                title="Add resource limits to pods",
                description=f"Found {len(pods_without_limits)} pods without resource limits",
                target_resources=pods_without_limits[:10],  # Limit to first 10
                expected_improvement="Improve cluster stability and prevent resource starvation",
                implementation_steps=[
                    "Analyze historical resource usage",
                    "Set appropriate CPU and memory limits",
                    "Implement gradually with monitoring"
                ],
                risk_level="low",
                prerequisites=["Historical resource usage data"]
            )
            result.optimization_opportunities.append(optimization)
        
        # Check for scaling opportunities
        high_utilization_deployments = []
        for pod in cluster_state.pods:
            if (pod.resource_usage and 
                pod.owner_kind == "ReplicaSet" and 
                pod.resource_usage.cpu_usage_percent > 80.0):
                high_utilization_deployments.append(pod.owner_name)
        
        # Remove duplicates
        high_utilization_deployments = list(set(high_utilization_deployments))
        
        if high_utilization_deployments:
            optimization = PerformanceOptimization(
                optimization_id="implement_hpa",
                type="scaling",
                title="Implement Horizontal Pod Autoscaling",
                description=f"Found {len(high_utilization_deployments)} deployments with high utilization",
                target_resources=high_utilization_deployments,
                expected_improvement="Automatic scaling based on demand",
                implementation_steps=[
                    "Create HPA resources for high-utilization deployments",
                    "Set appropriate scaling thresholds",
                    "Monitor scaling behavior"
                ],
                risk_level="low",
                prerequisites=["Metrics server installed", "Resource requests defined"]
            )
            result.optimization_opportunities.append(optimization)
    
    async def _calculate_health_score(
        self, 
        cluster_state: ClusterState, 
        result: PerformanceAnalysisResult
    ) -> None:
        """Calculate overall cluster health score."""
        base_score = 100.0
        
        # Deduct points for critical issues
        for issue in result.critical_issues:
            base_score -= issue.impact_score * 0.3  # Critical issues have high impact
        
        # Deduct points for performance issues
        for issue in result.performance_issues:
            base_score -= issue.impact_score * 0.1  # Performance issues have lower impact
        
        # Bonus points for optimization opportunities (shows room for improvement)
        base_score += min(len(result.optimization_opportunities) * 2, 10)
        
        # Ensure score is within bounds
        result.cluster_health_score = max(0.0, min(100.0, base_score))
        
        # Determine overall status
        if result.cluster_health_score >= 80:
            result.overall_status = "healthy"
        elif result.cluster_health_score >= 60:
            result.overall_status = "degraded"
        else:
            result.overall_status = "critical"
    
    def _generate_recommendations(self, result: PerformanceAnalysisResult) -> None:
        """Generate actionable recommendations."""
        result.total_issues = len(result.critical_issues) + len(result.performance_issues)
        result.total_optimizations = len(result.optimization_opportunities)
        
        # Immediate actions for critical issues
        for issue in result.critical_issues:
            if issue.recommendations:
                result.immediate_actions.append(f"[{issue.category.upper()}] {issue.recommendations[0]}")
        
        # Long-term recommendations
        if result.optimization_opportunities:
            result.long_term_recommendations.append(
                f"Implement {len(result.optimization_opportunities)} identified optimizations"
            )
        
        if result.total_issues == 0:
            result.immediate_actions.append("No critical issues detected - cluster is performing well")
        
        result.long_term_recommendations.extend([
            "Establish performance monitoring dashboards",
            "Implement proactive alerting for resource thresholds",
            "Regular performance analysis and optimization reviews"
        ])
        
        # Estimate total improvement
        if result.optimization_opportunities:
            result.estimated_total_improvement = "15-30% performance improvement possible"
    
    def create_performance_plan(
        self, 
        analysis_result: PerformanceAnalysisResult,
        focus_area: Optional[str] = None
    ) -> K8sPlan:
        """Create a performance optimization plan based on analysis results.
        
        Args:
            analysis_result: Performance analysis results
            focus_area: Optional focus area (cpu, memory, scaling, etc.)
            
        Returns:
            Executable K8s plan for performance optimization
        """
        plan_id = f"perf_plan_{analysis_result.analysis_id}"
        
        # Determine plan focus
        if not focus_area:
            if analysis_result.critical_issues:
                focus_area = "critical_issues"
            elif analysis_result.optimization_opportunities:
                focus_area = "optimization"
            else:
                focus_area = "monitoring"
        
        # Build plan steps based on focus area
        steps = []
        kubectl_commands = []
        rollback_steps = []
        
        if focus_area == "critical_issues":
            # Address critical issues first
            for issue in analysis_result.critical_issues[:3]:  # Top 3 critical issues
                if issue.category == "cpu":
                    steps.append({
                        "description": f"Scale out workloads to reduce CPU pressure on {issue.affected_resources[0]}",
                        "command": f"kubectl drain {issue.affected_resources[0]} --ignore-daemonsets",
                        "risk_level": "medium"
                    })
                    kubectl_commands.append(f"kubectl drain {issue.affected_resources[0]} --ignore-daemonsets")
                    rollback_steps.append({
                        "description": f"Uncordon node {issue.affected_resources[0]}",
                        "command": f"kubectl uncordon {issue.affected_resources[0]}"
                    })
                
                elif issue.category == "memory":
                    steps.append({
                        "description": f"Add memory limits and optimize pods on {issue.affected_resources[0]}",
                        "command": "kubectl top pods --all-namespaces --sort-by=memory",
                        "risk_level": "low"
                    })
                    kubectl_commands.append("kubectl top pods --all-namespaces --sort-by=memory")
        
        elif focus_area == "optimization":
            # Implement optimization opportunities
            for opt in analysis_result.optimization_opportunities[:2]:  # Top 2 optimizations
                if opt.type == "scaling":
                    steps.append({
                        "description": f"Implement HPA for {opt.target_resources[0]}",
                        "command": f"kubectl autoscale deployment {opt.target_resources[0]} --cpu-percent=70 --min=2 --max=10",
                        "risk_level": "low"
                    })
                    kubectl_commands.append(f"kubectl autoscale deployment {opt.target_resources[0]} --cpu-percent=70 --min=2 --max=10")
                    rollback_steps.append({
                        "description": f"Remove HPA for {opt.target_resources[0]}",
                        "command": f"kubectl delete hpa {opt.target_resources[0]}"
                    })
        
        # Default monitoring step
        if not steps:
            steps.append({
                "description": "Set up performance monitoring",
                "command": "kubectl get nodes -o wide",
                "risk_level": "low"
            })
            kubectl_commands.append("kubectl get nodes -o wide")
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=PlanType.PERFORMANCE_OPTIMIZATION,
            title=f"Performance Optimization Plan - {focus_area.replace('_', ' ').title()}",
            description=f"Automated performance optimization plan targeting {focus_area} "
                       f"based on analysis of {analysis_result.total_issues} issues and "
                       f"{analysis_result.total_optimizations} opportunities",
            target_resources=[resource for issue in analysis_result.critical_issues for resource in issue.affected_resources][:5],
            affected_namespaces=["default"],  # Would be extracted from actual resources
            estimated_execution_time=30,
            steps=steps,
            kubectl_commands=kubectl_commands,
            rollback_steps=rollback_steps,
            business_context={
                "focus_area": focus_area,
                "health_score": analysis_result.cluster_health_score,
                "critical_issues": len(analysis_result.critical_issues)
            },
            technical_context={
                "analysis_id": analysis_result.analysis_id,
                "total_issues": analysis_result.total_issues,
                "total_optimizations": analysis_result.total_optimizations
            },
            priority="high" if analysis_result.critical_issues else "medium"
        )
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance analyzer statistics."""
        return {
            "analyses_performed": self.analyses_performed,
            "issues_identified": self.issues_identified,
            "optimizations_suggested": self.optimizations_suggested,
            "avg_issues_per_analysis": (
                self.issues_identified / self.analyses_performed 
                if self.analyses_performed > 0 else 0
            ),
            "thresholds": {
                "cpu_warning": self.cpu_warning_threshold,
                "cpu_critical": self.cpu_critical_threshold,
                "memory_warning": self.memory_warning_threshold,
                "memory_critical": self.memory_critical_threshold,
                "disk_warning": self.disk_warning_threshold,
                "disk_critical": self.disk_critical_threshold
            }
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check of the performance analyzer."""
        try:
            return {
                "status": "healthy",
                "component": "PerformanceAnalyzer",
                "analyses_performed": self.analyses_performed,
                "last_check": datetime.now().isoformat(),
                "thresholds_configured": True,
                "ready": True
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "component": "PerformanceAnalyzer",
                "error": str(e),
                "ready": False
            }