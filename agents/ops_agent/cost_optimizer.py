"""Cost Optimizer for K8s OpsAgent.

Advanced cost optimization engine that identifies cost-saving opportunities
and provides intelligent recommendations for cluster cost reduction.

Phase 2.1: TeamA Operations & Performance - Cost optimization engine.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from ..shared.cluster_state_models import ClusterState, NodeInfo, PodInfo, NamespaceInfo
from ..shared.evaluation_models import K8sPlan, PlanType


@dataclass
class CostSavingOpportunity:
    """Identified cost saving opportunity."""
    opportunity_id: str
    category: str  # overprovisioning, idle_resources, rightsizing, scheduling
    title: str
    description: str
    affected_resources: List[str] = field(default_factory=list)
    current_cost_monthly: float = 0.0  # USD per month
    potential_savings_monthly: float = 0.0  # USD per month
    savings_percentage: float = 0.0  # 0-100%
    implementation_effort: str = "low"  # low, medium, high
    risk_level: str = "low"  # low, medium, high
    payback_period_days: int = 0
    prerequisites: List[str] = field(default_factory=list)
    implementation_steps: List[str] = field(default_factory=list)
    monitoring_requirements: List[str] = field(default_factory=list)


@dataclass
class ResourceRightsizing:
    """Resource rightsizing recommendation."""
    resource_name: str
    resource_type: str  # pod, deployment, node
    namespace: str
    current_requests: Dict[str, str] = field(default_factory=dict)
    current_limits: Dict[str, str] = field(default_factory=dict)
    recommended_requests: Dict[str, str] = field(default_factory=dict)
    recommended_limits: Dict[str, str] = field(default_factory=dict)
    utilization_data: Dict[str, float] = field(default_factory=dict)
    potential_savings: float = 0.0
    confidence_score: float = 0.0  # 0-1 scale


@dataclass
class CostAnalysisResult:
    """Complete cost analysis result."""
    analysis_id: str
    timestamp: datetime
    total_monthly_cost: float  # USD per month
    potential_total_savings: float  # USD per month
    potential_savings_percentage: float  # 0-100%
    
    # Opportunities by category
    overprovisioning_opportunities: List[CostSavingOpportunity] = field(default_factory=list)
    idle_resource_opportunities: List[CostSavingOpportunity] = field(default_factory=list)
    rightsizing_opportunities: List[CostSavingOpportunity] = field(default_factory=list)
    scheduling_opportunities: List[CostSavingOpportunity] = field(default_factory=list)
    
    # Detailed recommendations
    rightsizing_recommendations: List[ResourceRightsizing] = field(default_factory=list)
    
    # Summary metrics
    total_opportunities: int = 0
    quick_wins: List[CostSavingOpportunity] = field(default_factory=list)  # Low effort, high impact
    
    # Cost breakdown by namespace
    cost_by_namespace: Dict[str, float] = field(default_factory=dict)
    cost_by_node: Dict[str, float] = field(default_factory=dict)


class CostOptimizer:
    """Advanced K8s cluster cost optimizer.
    
    Provides comprehensive cost analysis including:
    - Resource overprovisioning detection
    - Idle resource identification
    - Rightsizing recommendations
    - Scheduling optimization opportunities
    - Cost-aware autoscaling suggestions
    """
    
    def __init__(self):
        """Initialize Cost Optimizer."""
        self.logger = logging.getLogger(__name__)
        
        # Cost estimation parameters (simplified pricing model)
        self.cost_per_cpu_hour = 0.0416  # ~$30/month per vCPU
        self.cost_per_gb_memory_hour = 0.0056  # ~$4/month per GB RAM
        self.cost_per_gb_storage_hour = 0.00014  # ~$0.10/month per GB storage
        
        # Optimization thresholds
        self.cpu_overprovisioning_threshold = 0.2  # 20% utilization or less
        self.memory_overprovisioning_threshold = 0.3  # 30% utilization or less
        self.idle_threshold_days = 7  # Resource idle for 7 days
        self.rightsizing_confidence_threshold = 0.7  # 70% confidence required
        
        # Analysis statistics
        self.analyses_performed = 0
        self.opportunities_identified = 0
        self.total_potential_savings = 0.0
    
    async def analyze_cluster_costs(
        self, 
        cluster_state: ClusterState,
        historical_data: Optional[Dict[str, Any]] = None
    ) -> CostAnalysisResult:
        """Perform comprehensive cluster cost analysis.
        
        Args:
            cluster_state: Current cluster state from MCP collectors
            historical_data: Historical usage data for trend analysis
            
        Returns:
            Detailed cost analysis with optimization opportunities
        """
        analysis_id = f"cost_analysis_{int(datetime.now().timestamp() * 1000)}"
        self.analyses_performed += 1
        
        self.logger.info(f"Starting cost analysis {analysis_id}")
        
        try:
            # Initialize analysis result
            result = CostAnalysisResult(
                analysis_id=analysis_id,
                timestamp=cluster_state.timestamp,
                total_monthly_cost=0.0,
                potential_total_savings=0.0,
                potential_savings_percentage=0.0
            )
            
            # Calculate current costs
            await self._calculate_current_costs(cluster_state, result)
            
            # Identify cost optimization opportunities
            await self._identify_overprovisioning(cluster_state, result)
            await self._identify_idle_resources(cluster_state, result)
            await self._generate_rightsizing_recommendations(cluster_state, result, historical_data)
            await self._identify_scheduling_optimizations(cluster_state, result)
            
            # Calculate potential savings
            self._calculate_total_savings(result)
            
            # Identify quick wins
            self._identify_quick_wins(result)
            
            # Update statistics
            self.opportunities_identified += result.total_opportunities
            self.total_potential_savings += result.potential_total_savings
            
            self.logger.info(
                f"Cost analysis completed - Current: ${result.total_monthly_cost:.2f}/month, "
                f"Potential savings: ${result.potential_total_savings:.2f}/month "
                f"({result.potential_savings_percentage:.1f}%)"
            )
            
            return result
            
        except Exception as e:
            self.logger.error(f"Cost analysis failed: {str(e)}")
            raise Exception(f"Cost analysis failed: {str(e)}")
    
    async def _calculate_current_costs(
        self, 
        cluster_state: ClusterState, 
        result: CostAnalysisResult
    ) -> None:
        """Calculate current cluster costs."""
        total_monthly_cost = 0.0
        namespace_costs = {}
        node_costs = {}
        
        # Calculate node-level costs
        for node in cluster_state.nodes:
            # Parse capacity (simplified parsing)
            cpu_cores = self._parse_cpu_capacity(node.cpu_capacity)
            memory_gb = self._parse_memory_capacity(node.memory_capacity)
            
            # Calculate monthly cost for this node
            monthly_cpu_cost = cpu_cores * self.cost_per_cpu_hour * 24 * 30
            monthly_memory_cost = memory_gb * self.cost_per_gb_memory_hour * 24 * 30
            node_monthly_cost = monthly_cpu_cost + monthly_memory_cost
            
            node_costs[node.name] = node_monthly_cost
            total_monthly_cost += node_monthly_cost
        
        # Allocate costs by namespace based on resource usage
        for namespace in cluster_state.namespaces:
            namespace_pods = [pod for pod in cluster_state.pods if pod.namespace == namespace.name]
            if namespace_pods:
                # Simplified cost allocation based on pod count
                namespace_cost = total_monthly_cost * (len(namespace_pods) / len(cluster_state.pods))
                namespace_costs[namespace.name] = namespace_cost
        
        result.total_monthly_cost = total_monthly_cost
        result.cost_by_namespace = namespace_costs
        result.cost_by_node = node_costs
    
    async def _identify_overprovisioning(
        self, 
        cluster_state: ClusterState, 
        result: CostAnalysisResult
    ) -> None:
        """Identify overprovisioned resources."""
        # Check for overprovisioned pods
        overprovisioned_pods = []
        
        for pod in cluster_state.pods:
            if pod.resource_usage and pod.phase.value == "Running":
                cpu_utilization = pod.resource_usage.cpu_usage_percent / 100.0
                memory_utilization = pod.resource_usage.memory_usage_percent / 100.0
                
                if (cpu_utilization < self.cpu_overprovisioning_threshold and 
                    memory_utilization < self.memory_overprovisioning_threshold):
                    overprovisioned_pods.append(pod)
        
        if overprovisioned_pods:
            # Calculate potential savings from rightsizing
            total_savings = 0.0
            for pod in overprovisioned_pods:
                if pod.resource_usage:
                    # Estimate savings from reducing resource requests
                    pod_cpu_savings = self._estimate_cpu_cost_savings(pod)
                    pod_memory_savings = self._estimate_memory_cost_savings(pod)
                    total_savings += pod_cpu_savings + pod_memory_savings
            
            opportunity = CostSavingOpportunity(
                opportunity_id="overprovisioned_pods",
                category="overprovisioning",
                title=f"Overprovisionioned pods detected ({len(overprovisioned_pods)} pods)",
                description=f"Found {len(overprovisioned_pods)} pods with low resource utilization "
                           f"(<{self.cpu_overprovisioning_threshold*100:.0f}% CPU, "
                           f"<{self.memory_overprovisioning_threshold*100:.0f}% memory)",
                affected_resources=[f"{pod.namespace}/{pod.name}" for pod in overprovisioned_pods[:10]],
                potential_savings_monthly=total_savings,
                savings_percentage=(total_savings / result.total_monthly_cost * 100) if result.total_monthly_cost > 0 else 0,
                implementation_effort="medium",
                risk_level="low",
                payback_period_days=30,
                implementation_steps=[
                    "Analyze historical resource usage patterns",
                    "Reduce resource requests gradually",
                    "Monitor application performance after changes",
                    "Implement vertical pod autoscaling"
                ],
                monitoring_requirements=[
                    "Monitor CPU and memory utilization",
                    "Track application response times",
                    "Set up alerts for resource starvation"
                ]
            )
            result.overprovisioning_opportunities.append(opportunity)
        
        # Check for overprovisioned nodes
        underutilized_nodes = []
        for node in cluster_state.nodes:
            if (node.resource_usage and 
                node.resource_usage.cpu_usage_percent < 25.0 and 
                node.resource_usage.memory_usage_percent < 30.0):
                underutilized_nodes.append(node)
        
        if underutilized_nodes:
            node_savings = sum(result.cost_by_node.get(node.name, 0) for node in underutilized_nodes)
            
            opportunity = CostSavingOpportunity(
                opportunity_id="underutilized_nodes",
                category="overprovisioning",
                title=f"Underutilized nodes detected ({len(underutilized_nodes)} nodes)",
                description=f"Found {len(underutilized_nodes)} nodes with low utilization "
                           f"that could be consolidated or removed",
                affected_resources=[node.name for node in underutilized_nodes],
                potential_savings_monthly=node_savings * 0.6,  # 60% savings from consolidation
                savings_percentage=(node_savings * 0.6 / result.total_monthly_cost * 100) if result.total_monthly_cost > 0 else 0,
                implementation_effort="high",
                risk_level="medium",
                payback_period_days=60,
                prerequisites=["Ensure adequate capacity on remaining nodes"],
                implementation_steps=[
                    "Drain workloads from underutilized nodes",
                    "Migrate workloads to other nodes",
                    "Remove or resize underutilized nodes",
                    "Update cluster autoscaling policies"
                ],
                monitoring_requirements=[
                    "Monitor remaining node utilization",
                    "Track workload distribution",
                    "Ensure no performance degradation"
                ]
            )
            result.overprovisioning_opportunities.append(opportunity)
    
    async def _identify_idle_resources(
        self, 
        cluster_state: ClusterState, 
        result: CostAnalysisResult
    ) -> None:
        """Identify idle or unused resources."""
        # Check for deployments with 0 replicas
        zero_replica_deployments = []
        
        # This is simplified - in reality, we'd track deployment replica counts
        # For now, we'll identify namespaces with very few pods as potentially idle
        for namespace in cluster_state.namespaces:
            namespace_pods = [pod for pod in cluster_state.pods if pod.namespace == namespace.name]
            if len(namespace_pods) == 0 and namespace.name not in ["kube-system", "kube-public", "kube-node-lease"]:
                zero_replica_deployments.append(namespace.name)
        
        if zero_replica_deployments:
            # Estimate cost of idle namespaces
            idle_cost = sum(result.cost_by_namespace.get(ns, 0) for ns in zero_replica_deployments)
            
            opportunity = CostSavingOpportunity(
                opportunity_id="idle_namespaces",
                category="idle_resources",
                title=f"Idle namespaces detected ({len(zero_replica_deployments)} namespaces)",
                description=f"Found {len(zero_replica_deployments)} namespaces with no running pods",
                affected_resources=zero_replica_deployments,
                potential_savings_monthly=idle_cost,
                savings_percentage=(idle_cost / result.total_monthly_cost * 100) if result.total_monthly_cost > 0 else 0,
                implementation_effort="low",
                risk_level="low",
                payback_period_days=1,
                implementation_steps=[
                    "Verify namespaces are truly unused",
                    "Check for persistent volumes or other resources",
                    "Clean up unused namespaces and resources"
                ],
                monitoring_requirements=["Monitor for any reactivation needs"]
            )
            result.idle_resource_opportunities.append(opportunity)
        
        # Check for pods with very low utilization over time
        consistently_idle_pods = []
        for pod in cluster_state.pods:
            if (pod.resource_usage and 
                pod.resource_usage.cpu_usage_percent < 5.0 and 
                pod.resource_usage.memory_usage_percent < 10.0 and
                pod.phase.value == "Running"):
                consistently_idle_pods.append(pod)
        
        if consistently_idle_pods:
            idle_pod_savings = sum(self._estimate_pod_cost(pod) for pod in consistently_idle_pods)
            
            opportunity = CostSavingOpportunity(
                opportunity_id="consistently_idle_pods",
                category="idle_resources",
                title=f"Consistently idle pods detected ({len(consistently_idle_pods)} pods)",
                description=f"Found {len(consistently_idle_pods)} pods with consistently very low utilization",
                affected_resources=[f"{pod.namespace}/{pod.name}" for pod in consistently_idle_pods[:10]],
                potential_savings_monthly=idle_pod_savings * 0.8,  # 80% savings potential
                savings_percentage=(idle_pod_savings * 0.8 / result.total_monthly_cost * 100) if result.total_monthly_cost > 0 else 0,
                implementation_effort="medium",
                risk_level="medium",
                payback_period_days=30,
                implementation_steps=[
                    "Investigate why pods are idle",
                    "Consider scaling down or removing idle workloads",
                    "Implement application-level optimizations"
                ],
                monitoring_requirements=[
                    "Monitor for any usage spikes",
                    "Track business impact of changes"
                ]
            )
            result.idle_resource_opportunities.append(opportunity)
    
    async def _generate_rightsizing_recommendations(
        self, 
        cluster_state: ClusterState, 
        result: CostAnalysisResult,
        historical_data: Optional[Dict[str, Any]]
    ) -> None:
        """Generate resource rightsizing recommendations."""
        rightsizing_recommendations = []
        total_rightsizing_savings = 0.0
        
        for pod in cluster_state.pods:
            if pod.resource_usage and pod.phase.value == "Running":
                # Generate rightsizing recommendation
                recommendation = self._generate_pod_rightsizing(pod, historical_data)
                if recommendation and recommendation.potential_savings > 0:
                    rightsizing_recommendations.append(recommendation)
                    total_rightsizing_savings += recommendation.potential_savings
        
        result.rightsizing_recommendations = rightsizing_recommendations
        
        if rightsizing_recommendations:
            opportunity = CostSavingOpportunity(
                opportunity_id="resource_rightsizing",
                category="rightsizing",
                title=f"Resource rightsizing opportunities ({len(rightsizing_recommendations)} resources)",
                description=f"Generated rightsizing recommendations for {len(rightsizing_recommendations)} resources",
                affected_resources=[rec.resource_name for rec in rightsizing_recommendations[:10]],
                potential_savings_monthly=total_rightsizing_savings,
                savings_percentage=(total_rightsizing_savings / result.total_monthly_cost * 100) if result.total_monthly_cost > 0 else 0,
                implementation_effort="medium",
                risk_level="low",
                payback_period_days=45,
                implementation_steps=[
                    "Review rightsizing recommendations",
                    "Implement changes gradually with monitoring",
                    "Set up vertical pod autoscaling",
                    "Establish continuous rightsizing process"
                ],
                monitoring_requirements=[
                    "Monitor application performance",
                    "Track resource utilization trends",
                    "Set up alerts for resource constraints"
                ]
            )
            result.rightsizing_opportunities.append(opportunity)
    
    async def _identify_scheduling_optimizations(
        self, 
        cluster_state: ClusterState, 
        result: CostAnalysisResult
    ) -> None:
        """Identify scheduling optimization opportunities."""
        # Check for opportunities to use spot instances or preemptible nodes
        regular_nodes = [node for node in cluster_state.nodes if "spot" not in node.labels.get("node-type", "")]
        
        if regular_nodes:
            # Estimate savings from using spot instances (typically 60-80% savings)
            spot_savings = sum(result.cost_by_node.get(node.name, 0) for node in regular_nodes) * 0.7
            
            opportunity = CostSavingOpportunity(
                opportunity_id="spot_instance_optimization",
                category="scheduling",
                title="Spot instance optimization opportunity",
                description=f"Consider using spot/preemptible instances for {len(regular_nodes)} nodes",
                affected_resources=[node.name for node in regular_nodes],
                potential_savings_monthly=spot_savings,
                savings_percentage=(spot_savings / result.total_monthly_cost * 100) if result.total_monthly_cost > 0 else 0,
                implementation_effort="high",
                risk_level="high",
                payback_period_days=30,
                prerequisites=[
                    "Applications must handle node preemption",
                    "Implement proper pod disruption budgets",
                    "Set up node affinity rules"
                ],
                implementation_steps=[
                    "Identify fault-tolerant workloads",
                    "Create spot instance node pools",
                    "Migrate suitable workloads to spot nodes",
                    "Implement automated failover to regular nodes"
                ],
                monitoring_requirements=[
                    "Monitor spot instance availability",
                    "Track preemption rates",
                    "Ensure application resilience"
                ]
            )
            result.scheduling_opportunities.append(opportunity)
        
        # Check for scheduling efficiency (pod distribution)
        node_pod_counts = {}
        for node in cluster_state.nodes:
            node_pods = [pod for pod in cluster_state.pods if pod.node_name == node.name]
            node_pod_counts[node.name] = len(node_pods)
        
        if node_pod_counts:
            max_pods = max(node_pod_counts.values())
            min_pods = min(node_pod_counts.values())
            
            if max_pods > min_pods * 2:  # Significant imbalance
                opportunity = CostSavingOpportunity(
                    opportunity_id="pod_distribution_optimization",
                    category="scheduling",
                    title="Pod distribution optimization",
                    description=f"Uneven pod distribution across nodes (max: {max_pods}, min: {min_pods})",
                    affected_resources=list(node_pod_counts.keys()),
                    potential_savings_monthly=result.total_monthly_cost * 0.05,  # 5% savings from better utilization
                    savings_percentage=5.0,
                    implementation_effort="low",
                    risk_level="low",
                    payback_period_days=7,
                    implementation_steps=[
                        "Implement pod anti-affinity rules",
                        "Use cluster autoscaler for better distribution",
                        "Review and optimize node selectors"
                    ],
                    monitoring_requirements=[
                        "Monitor pod distribution across nodes",
                        "Track node utilization balance"
                    ]
                )
                result.scheduling_opportunities.append(opportunity)
    
    def _generate_pod_rightsizing(
        self, 
        pod: PodInfo, 
        historical_data: Optional[Dict[str, Any]]
    ) -> Optional[ResourceRightsizing]:
        """Generate rightsizing recommendation for a pod."""
        if not pod.resource_usage:
            return None
        
        current_cpu_usage = pod.resource_usage.cpu_usage_percent
        current_memory_usage = pod.resource_usage.memory_usage_percent
        
        # Simple rightsizing logic (would be more sophisticated with historical data)
        if current_cpu_usage < 30 and current_memory_usage < 40:
            # Parse current requests (simplified)
            current_cpu_request = self._parse_cpu_request(pod.resource_usage.cpu_request)
            current_memory_request = self._parse_memory_request(pod.resource_usage.memory_request)
            
            # Recommend reducing by 30-50% based on utilization
            cpu_reduction_factor = 0.6 if current_cpu_usage < 20 else 0.8
            memory_reduction_factor = 0.7 if current_memory_usage < 30 else 0.8
            
            recommended_cpu = current_cpu_request * cpu_reduction_factor
            recommended_memory = current_memory_request * memory_reduction_factor
            
            # Calculate potential savings
            cpu_savings = (current_cpu_request - recommended_cpu) * self.cost_per_cpu_hour * 24 * 30
            memory_savings = (current_memory_request - recommended_memory) * self.cost_per_gb_memory_hour * 24 * 30
            
            return ResourceRightsizing(
                resource_name=pod.name,
                resource_type="pod",
                namespace=pod.namespace,
                current_requests={
                    "cpu": f"{current_cpu_request:.2f}",
                    "memory": f"{current_memory_request:.2f}Gi"
                },
                recommended_requests={
                    "cpu": f"{recommended_cpu:.2f}",
                    "memory": f"{recommended_memory:.2f}Gi"
                },
                utilization_data={
                    "cpu_usage_percent": current_cpu_usage,
                    "memory_usage_percent": current_memory_usage
                },
                potential_savings=cpu_savings + memory_savings,
                confidence_score=0.8 if current_cpu_usage < 20 else 0.6
            )
        
        return None
    
    def _calculate_total_savings(self, result: CostAnalysisResult) -> None:
        """Calculate total potential savings."""
        all_opportunities = (
            result.overprovisioning_opportunities +
            result.idle_resource_opportunities +
            result.rightsizing_opportunities +
            result.scheduling_opportunities
        )
        
        result.total_opportunities = len(all_opportunities)
        result.potential_total_savings = sum(opp.potential_savings_monthly for opp in all_opportunities)
        
        if result.total_monthly_cost > 0:
            result.potential_savings_percentage = (
                result.potential_total_savings / result.total_monthly_cost * 100
            )
    
    def _identify_quick_wins(self, result: CostAnalysisResult) -> None:
        """Identify quick win opportunities (low effort, high impact)."""
        all_opportunities = (
            result.overprovisioning_opportunities +
            result.idle_resource_opportunities +
            result.rightsizing_opportunities +
            result.scheduling_opportunities
        )
        
        # Quick wins: low effort and > 5% savings or > $100/month savings
        for opp in all_opportunities:
            if (opp.implementation_effort == "low" and 
                (opp.savings_percentage > 5.0 or opp.potential_savings_monthly > 100.0)):
                result.quick_wins.append(opp)
        
        # Sort by potential savings
        result.quick_wins.sort(key=lambda x: x.potential_savings_monthly, reverse=True)
    
    def _parse_cpu_capacity(self, cpu_capacity: str) -> float:
        """Parse CPU capacity string to float cores."""
        # Simplified parsing - would handle various formats in production
        try:
            if cpu_capacity.endswith('m'):
                return float(cpu_capacity[:-1]) / 1000.0
            else:
                return float(cpu_capacity)
        except:
            return 2.0  # Default assumption
    
    def _parse_memory_capacity(self, memory_capacity: str) -> float:
        """Parse memory capacity string to GB."""
        # Simplified parsing - would handle various formats in production
        try:
            if memory_capacity.endswith('Ki'):
                return float(memory_capacity[:-2]) / (1024 * 1024)
            elif memory_capacity.endswith('Mi'):
                return float(memory_capacity[:-2]) / 1024
            elif memory_capacity.endswith('Gi'):
                return float(memory_capacity[:-2])
            else:
                return float(memory_capacity) / (1024**3)
        except:
            return 4.0  # Default assumption
    
    def _parse_cpu_request(self, cpu_request: str) -> float:
        """Parse CPU request string to float cores."""
        if not cpu_request:
            return 0.1  # Default assumption
        return self._parse_cpu_capacity(cpu_request)
    
    def _parse_memory_request(self, memory_request: str) -> float:
        """Parse memory request string to GB."""
        if not memory_request:
            return 0.5  # Default assumption
        return self._parse_memory_capacity(memory_request)
    
    def _estimate_pod_cost(self, pod: PodInfo) -> float:
        """Estimate monthly cost of a pod."""
        if not pod.resource_usage:
            return 0.0
        
        cpu_cores = self._parse_cpu_request(pod.resource_usage.cpu_request)
        memory_gb = self._parse_memory_request(pod.resource_usage.memory_request)
        
        monthly_cpu_cost = cpu_cores * self.cost_per_cpu_hour * 24 * 30
        monthly_memory_cost = memory_gb * self.cost_per_gb_memory_hour * 24 * 30
        
        return monthly_cpu_cost + monthly_memory_cost
    
    def _estimate_cpu_cost_savings(self, pod: PodInfo) -> float:
        """Estimate CPU cost savings from rightsizing a pod."""
        if not pod.resource_usage:
            return 0.0
        
        current_cpu = self._parse_cpu_request(pod.resource_usage.cpu_request)
        utilization_factor = pod.resource_usage.cpu_usage_percent / 100.0
        
        # Assume we can reduce by 50% of over-provisioning
        if utilization_factor < 0.5:
            potential_reduction = current_cpu * (0.5 - utilization_factor) * 0.5
            return potential_reduction * self.cost_per_cpu_hour * 24 * 30
        
        return 0.0
    
    def _estimate_memory_cost_savings(self, pod: PodInfo) -> float:
        """Estimate memory cost savings from rightsizing a pod."""
        if not pod.resource_usage:
            return 0.0
        
        current_memory = self._parse_memory_request(pod.resource_usage.memory_request)
        utilization_factor = pod.resource_usage.memory_usage_percent / 100.0
        
        # Assume we can reduce by 50% of over-provisioning
        if utilization_factor < 0.6:
            potential_reduction = current_memory * (0.6 - utilization_factor) * 0.5
            return potential_reduction * self.cost_per_gb_memory_hour * 24 * 30
        
        return 0.0
    
    def create_cost_optimization_plan(
        self, 
        analysis_result: CostAnalysisResult,
        focus_area: Optional[str] = None,
        target_savings: Optional[float] = None
    ) -> K8sPlan:
        """Create a cost optimization plan based on analysis results.
        
        Args:
            analysis_result: Cost analysis results
            focus_area: Optional focus area (quick_wins, overprovisioning, etc.)
            target_savings: Optional target savings amount
            
        Returns:
            Executable K8s plan for cost optimization
        """
        plan_id = f"cost_plan_{analysis_result.analysis_id}"
        
        # Determine which opportunities to include
        if focus_area == "quick_wins":
            opportunities = analysis_result.quick_wins[:3]
        elif focus_area == "overprovisioning":
            opportunities = analysis_result.overprovisioning_opportunities[:2]
        elif focus_area == "idle_resources":
            opportunities = analysis_result.idle_resource_opportunities[:2]
        else:
            # Include top opportunities by savings
            all_opportunities = (
                analysis_result.overprovisioning_opportunities +
                analysis_result.idle_resource_opportunities +
                analysis_result.rightsizing_opportunities[:1]  # Limit rightsizing to avoid complexity
            )
            opportunities = sorted(all_opportunities, key=lambda x: x.potential_savings_monthly, reverse=True)[:3]
        
        # Build plan steps
        steps = []
        kubectl_commands = []
        rollback_steps = []
        
        for opp in opportunities:
            if opp.category == "idle_resources":
                # Build grep pattern outside f-string to avoid backslash issues
                resource_pattern = "|".join(opp.affected_resources)
                steps.append({
                    "description": f"Clean up idle resources: {opp.title}",
                    "command": f"kubectl get all --all-namespaces | grep -E '({resource_pattern})'",
                    "risk_level": "low"
                })
                kubectl_commands.append(f"kubectl get all --all-namespaces")
            
            elif opp.category == "overprovisioning":
                steps.append({
                    "description": f"Address overprovisioning: {opp.title}",
                    "command": "kubectl top pods --all-namespaces --sort-by=cpu",
                    "risk_level": opp.risk_level
                })
                kubectl_commands.append("kubectl top pods --all-namespaces --sort-by=cpu")
                
                if "nodes" in opp.title.lower():
                    steps.append({
                        "description": "Analyze node utilization for consolidation",
                        "command": "kubectl top nodes",
                        "risk_level": "medium"
                    })
                    kubectl_commands.append("kubectl top nodes")
        
        # Default monitoring step
        if not steps:
            steps.append({
                "description": "Set up cost monitoring and analysis",
                "command": "kubectl get nodes -o wide",
                "risk_level": "low"
            })
            kubectl_commands.append("kubectl get nodes -o wide")
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=PlanType.COST_OPTIMIZATION,
            title=f"Cost Optimization Plan - {focus_area or 'Mixed'} (${analysis_result.potential_total_savings:.0f}/month savings)",
            description=f"Automated cost optimization plan targeting {len(opportunities)} opportunities "
                       f"with potential savings of ${sum(opp.potential_savings_monthly for opp in opportunities):.0f}/month "
                       f"({sum(opp.potential_savings_monthly for opp in opportunities) / analysis_result.total_monthly_cost * 100:.1f}% reduction)",
            target_resources=[resource for opp in opportunities for resource in opp.affected_resources][:10],
            affected_namespaces=["default"],  # Would be extracted from actual resources
            estimated_execution_time=60,
            steps=steps,
            kubectl_commands=kubectl_commands,
            rollback_steps=rollback_steps,
            business_context={
                "focus_area": focus_area or "mixed",
                "potential_monthly_savings": sum(opp.potential_savings_monthly for opp in opportunities),
                "current_monthly_cost": analysis_result.total_monthly_cost,
                "savings_percentage": sum(opp.potential_savings_monthly for opp in opportunities) / analysis_result.total_monthly_cost * 100 if analysis_result.total_monthly_cost > 0 else 0
            },
            technical_context={
                "analysis_id": analysis_result.analysis_id,
                "opportunities_count": len(opportunities),
                "quick_wins_available": len(analysis_result.quick_wins)
            },
            priority="medium"
        )
    
    def get_cost_stats(self) -> Dict[str, Any]:
        """Get cost optimizer statistics."""
        return {
            "analyses_performed": self.analyses_performed,
            "opportunities_identified": self.opportunities_identified,
            "total_potential_savings": self.total_potential_savings,
            "avg_opportunities_per_analysis": (
                self.opportunities_identified / self.analyses_performed 
                if self.analyses_performed > 0 else 0
            ),
            "cost_parameters": {
                "cpu_cost_per_hour": self.cost_per_cpu_hour,
                "memory_cost_per_gb_hour": self.cost_per_gb_memory_hour,
                "storage_cost_per_gb_hour": self.cost_per_gb_storage_hour
            },
            "optimization_thresholds": {
                "cpu_overprovisioning": self.cpu_overprovisioning_threshold,
                "memory_overprovisioning": self.memory_overprovisioning_threshold,
                "rightsizing_confidence": self.rightsizing_confidence_threshold
            }
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check of the cost optimizer."""
        try:
            return {
                "status": "healthy",
                "component": "CostOptimizer",
                "analyses_performed": self.analyses_performed,
                "last_check": datetime.now().isoformat(),
                "cost_model_configured": True,
                "thresholds_configured": True,
                "ready": True
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "component": "CostOptimizer",
                "error": str(e),
                "ready": False
            }