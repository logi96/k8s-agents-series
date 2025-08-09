"""Scaling Manager for K8s OpsAgent - Quick Implementation.

Auto-scaling analysis and recommendations for HPA, VPA, and cluster autoscaling.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from ..shared.cluster_state_models import ClusterState
from ..shared.evaluation_models import K8sPlan, PlanType


@dataclass
class ScalingRecommendation:
    """Scaling recommendation."""
    resource_name: str
    resource_type: str  # deployment, hpa, vpa
    namespace: str
    current_replicas: int
    recommended_replicas: int
    scaling_reason: str
    confidence_score: float = 0.8


@dataclass
class ScalingAction:
    """Scaling action to be taken."""
    action_type: str  # scale_up, scale_down, create_hpa
    target_resource: str
    parameters: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ScalingAnalysisResult:
    """Scaling analysis result."""
    analysis_id: str
    timestamp: datetime
    workload_scaling_recommendations: List[ScalingRecommendation] = field(default_factory=list)
    node_scaling_recommendations: List[ScalingRecommendation] = field(default_factory=list)
    hpa_recommendations: List[ScalingAction] = field(default_factory=list)
    resource_pressure_score: float = 0.0  # 0-100 scale
    total_recommendations: int = 0


class ScalingManager:
    """Kubernetes scaling management."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.analyses_performed = 0
        self.recommendations_generated = 0
        
        # Scaling thresholds
        self.cpu_scale_up_threshold = 80.0
        self.cpu_scale_down_threshold = 30.0
        self.memory_scale_up_threshold = 85.0
        self.memory_scale_down_threshold = 40.0
    
    async def analyze_cluster_scaling(
        self, 
        cluster_state: ClusterState, 
        historical_data: Optional[Dict[str, Any]] = None
    ) -> ScalingAnalysisResult:
        """Analyze scaling opportunities and requirements."""
        analysis_id = f"scaling_analysis_{int(datetime.now().timestamp() * 1000)}"
        self.analyses_performed += 1
        
        self.logger.info(f"Starting scaling analysis {analysis_id}")
        
        result = ScalingAnalysisResult(
            analysis_id=analysis_id,
            timestamp=cluster_state.timestamp
        )
        
        # Analyze workload scaling needs
        await self._analyze_workload_scaling(cluster_state, result)
        
        # Analyze node scaling needs
        await self._analyze_node_scaling(cluster_state, result)
        
        # Generate HPA recommendations
        await self._generate_hpa_recommendations(cluster_state, result)
        
        # Calculate resource pressure score
        self._calculate_resource_pressure(cluster_state, result)
        
        # Update statistics
        result.total_recommendations = (
            len(result.workload_scaling_recommendations) +
            len(result.node_scaling_recommendations) + 
            len(result.hpa_recommendations)
        )
        self.recommendations_generated += result.total_recommendations
        
        self.logger.info(
            f"Scaling analysis completed - {result.total_recommendations} recommendations, "
            f"pressure score: {result.resource_pressure_score:.1f}"
        )
        
        return result
    
    async def _analyze_workload_scaling(
        self, 
        cluster_state: ClusterState,
        result: ScalingAnalysisResult
    ) -> None:
        """Analyze workload scaling needs."""
        # Group pods by owner (deployment/replicaset)
        workload_pods = {}
        for pod in cluster_state.pods:
            if pod.owner_kind == "ReplicaSet" and pod.resource_usage:
                owner_key = f"{pod.namespace}/{pod.owner_name}"
                if owner_key not in workload_pods:
                    workload_pods[owner_key] = []
                workload_pods[owner_key].append(pod)
        
        # Analyze each workload
        for owner_key, pods in workload_pods.items():
            if not pods:
                continue
                
            namespace, owner_name = owner_key.split('/', 1)
            avg_cpu = sum(pod.resource_usage.cpu_usage_percent for pod in pods) / len(pods)
            avg_memory = sum(pod.resource_usage.memory_usage_percent for pod in pods) / len(pods)
            
            # Scale up recommendations
            if avg_cpu > self.cpu_scale_up_threshold or avg_memory > self.memory_scale_up_threshold:
                reason = []
                if avg_cpu > self.cpu_scale_up_threshold:
                    reason.append(f"High CPU usage ({avg_cpu:.1f}%)")
                if avg_memory > self.memory_scale_up_threshold:
                    reason.append(f"High memory usage ({avg_memory:.1f}%)")
                
                rec = ScalingRecommendation(
                    resource_name=owner_name,
                    resource_type="deployment",
                    namespace=namespace,
                    current_replicas=len(pods),
                    recommended_replicas=min(len(pods) * 2, 10),  # Cap at 10 replicas
                    scaling_reason=", ".join(reason),
                    confidence_score=0.9 if avg_cpu > 90 or avg_memory > 90 else 0.7
                )
                result.workload_scaling_recommendations.append(rec)
            
            # Scale down recommendations (only if all pods are very underutilized)
            elif (avg_cpu < self.cpu_scale_down_threshold and 
                  avg_memory < self.memory_scale_down_threshold and 
                  len(pods) > 1):
                rec = ScalingRecommendation(
                    resource_name=owner_name,
                    resource_type="deployment", 
                    namespace=namespace,
                    current_replicas=len(pods),
                    recommended_replicas=max(1, len(pods) // 2),  # At least 1 replica
                    scaling_reason=f"Low resource usage (CPU: {avg_cpu:.1f}%, Memory: {avg_memory:.1f}%)",
                    confidence_score=0.6  # Lower confidence for scale down
                )
                result.workload_scaling_recommendations.append(rec)
    
    async def _analyze_node_scaling(
        self,
        cluster_state: ClusterState,
        result: ScalingAnalysisResult
    ) -> None:
        """Analyze node scaling needs."""
        if not cluster_state.nodes:
            return
        
        # Calculate average node utilization
        total_cpu = sum(node.resource_usage.cpu_usage_percent 
                       for node in cluster_state.nodes 
                       if node.resource_usage)
        total_memory = sum(node.resource_usage.memory_usage_percent 
                          for node in cluster_state.nodes 
                          if node.resource_usage)
        
        node_count = len([node for node in cluster_state.nodes if node.resource_usage])
        if node_count == 0:
            return
        
        avg_cpu = total_cpu / node_count
        avg_memory = total_memory / node_count
        
        # Node scale up recommendation
        if avg_cpu > 85.0 or avg_memory > 90.0:
            rec = ScalingRecommendation(
                resource_name="cluster-nodes",
                resource_type="node",
                namespace="",
                current_replicas=node_count,
                recommended_replicas=node_count + 1,
                scaling_reason=f"High cluster utilization (CPU: {avg_cpu:.1f}%, Memory: {avg_memory:.1f}%)",
                confidence_score=0.8
            )
            result.node_scaling_recommendations.append(rec)
        
        # Node scale down recommendation (conservative)
        elif avg_cpu < 30.0 and avg_memory < 40.0 and node_count > 2:
            # Check if we have underutilized nodes
            underutilized_nodes = [
                node for node in cluster_state.nodes
                if (node.resource_usage and 
                    node.resource_usage.cpu_usage_percent < 20.0 and
                    node.resource_usage.memory_usage_percent < 30.0)
            ]
            
            if underutilized_nodes:
                rec = ScalingRecommendation(
                    resource_name="cluster-nodes",
                    resource_type="node",
                    namespace="",
                    current_replicas=node_count,
                    recommended_replicas=node_count - len(underutilized_nodes),
                    scaling_reason=f"Low cluster utilization with {len(underutilized_nodes)} underutilized nodes",
                    confidence_score=0.6
                )
                result.node_scaling_recommendations.append(rec)
    
    async def _generate_hpa_recommendations(
        self,
        cluster_state: ClusterState,
        result: ScalingAnalysisResult
    ) -> None:
        """Generate HPA recommendations for workloads without autoscaling."""
        # Find workloads that could benefit from HPA
        workload_usage = {}
        for pod in cluster_state.pods:
            if (pod.owner_kind == "ReplicaSet" and 
                pod.resource_usage and
                pod.phase.value == "Running"):
                owner_key = f"{pod.namespace}/{pod.owner_name}"
                if owner_key not in workload_usage:
                    workload_usage[owner_key] = []
                workload_usage[owner_key].append(pod.resource_usage.cpu_usage_percent)
        
        for owner_key, cpu_usages in workload_usage.items():
            if len(cpu_usages) < 2:  # Need multiple pods to justify HPA
                continue
            
            namespace, owner_name = owner_key.split('/', 1)
            avg_cpu = sum(cpu_usages) / len(cpu_usages)
            max_cpu = max(cpu_usages)
            
            # Recommend HPA if there's variable load or consistently high usage
            if max_cpu > 70.0 or (max_cpu - min(cpu_usages)) > 40.0:
                action = ScalingAction(
                    action_type="create_hpa",
                    target_resource=f"{namespace}/{owner_name}",
                    parameters={
                        "min_replicas": max(1, len(cpu_usages) // 2),
                        "max_replicas": min(10, len(cpu_usages) * 3),
                        "target_cpu_percent": 70,
                        "reason": f"Variable CPU usage (avg: {avg_cpu:.1f}%, max: {max_cpu:.1f}%)"
                    }
                )
                result.hpa_recommendations.append(action)
    
    def _calculate_resource_pressure(
        self,
        cluster_state: ClusterState,
        result: ScalingAnalysisResult
    ) -> None:
        """Calculate overall resource pressure score."""
        if not cluster_state.nodes:
            result.resource_pressure_score = 0.0
            return
        
        # Calculate pressure based on node utilization
        cpu_pressures = []
        memory_pressures = []
        
        for node in cluster_state.nodes:
            if node.resource_usage:
                cpu_pressures.append(node.resource_usage.cpu_usage_percent)
                memory_pressures.append(node.resource_usage.memory_usage_percent)
        
        if not cpu_pressures or not memory_pressures:
            result.resource_pressure_score = 0.0
            return
        
        # Use max pressure as the score (most constrained resource)
        max_cpu_pressure = max(cpu_pressures)
        max_memory_pressure = max(memory_pressures)
        
        # Weight memory pressure slightly higher (OOM is worse than CPU throttling)
        pressure_score = max(max_cpu_pressure, max_memory_pressure * 1.1)
        
        # Add bonus pressure for high number of scaling recommendations
        if result.workload_scaling_recommendations:
            scale_up_count = sum(1 for rec in result.workload_scaling_recommendations 
                               if rec.recommended_replicas > rec.current_replicas)
            pressure_score += min(scale_up_count * 5, 20)  # Max 20 bonus points
        
        result.resource_pressure_score = min(100.0, pressure_score)
    
    def create_scaling_plan(
        self,
        analysis_result: ScalingAnalysisResult,
        focus_area: Optional[str] = None
    ) -> K8sPlan:
        """Create a scaling plan based on analysis results."""
        plan_id = f"scaling_plan_{analysis_result.analysis_id}"
        
        # Determine which recommendations to include
        steps = []
        kubectl_commands = []
        
        if focus_area == "scale_up" or not focus_area:
            # Include scale up recommendations
            scale_up_workloads = [
                rec for rec in analysis_result.workload_scaling_recommendations
                if rec.recommended_replicas > rec.current_replicas
            ]
            
            for rec in scale_up_workloads[:3]:  # Limit to top 3
                steps.append({
                    "description": f"Scale up {rec.resource_name} in {rec.namespace}",
                    "command": f"kubectl scale deployment {rec.resource_name} -n {rec.namespace} --replicas={rec.recommended_replicas}",
                    "risk_level": "low"
                })
                kubectl_commands.append(f"kubectl scale deployment {rec.resource_name} -n {rec.namespace} --replicas={rec.recommended_replicas}")
        
        if focus_area == "scale_down":
            # Include scale down recommendations (higher risk)
            scale_down_workloads = [
                rec for rec in analysis_result.workload_scaling_recommendations
                if rec.recommended_replicas < rec.current_replicas
            ]
            
            for rec in scale_down_workloads[:2]:  # Limit to top 2 (more conservative)
                steps.append({
                    "description": f"Scale down {rec.resource_name} in {rec.namespace}",
                    "command": f"kubectl scale deployment {rec.resource_name} -n {rec.namespace} --replicas={rec.recommended_replicas}",
                    "risk_level": "medium"
                })
                kubectl_commands.append(f"kubectl scale deployment {rec.resource_name} -n {rec.namespace} --replicas={rec.recommended_replicas}")
        
        if focus_area == "hpa_setup":
            # Include HPA setup recommendations
            for hpa_rec in analysis_result.hpa_recommendations[:2]:  # Limit to 2
                namespace, deployment = hpa_rec.target_resource.split('/', 1)
                min_replicas = hpa_rec.parameters.get("min_replicas", 1)
                max_replicas = hpa_rec.parameters.get("max_replicas", 5)
                target_cpu = hpa_rec.parameters.get("target_cpu_percent", 70)
                
                steps.append({
                    "description": f"Create HPA for {deployment} in {namespace}",
                    "command": f"kubectl autoscale deployment {deployment} -n {namespace} --cpu-percent={target_cpu} --min={min_replicas} --max={max_replicas}",
                    "risk_level": "low"
                })
                kubectl_commands.append(f"kubectl autoscale deployment {deployment} -n {namespace} --cpu-percent={target_cpu} --min={min_replicas} --max={max_replicas}")
        
        # Default monitoring step
        if not steps:
            steps.append({
                "description": "Monitor resource utilization for scaling opportunities",
                "command": "kubectl top pods --all-namespaces --sort-by=cpu",
                "risk_level": "low"
            })
            kubectl_commands.append("kubectl top pods --all-namespaces --sort-by=cpu")
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=PlanType.SCALING,
            title=f"Scaling Plan - {focus_area or 'Mixed'} ({len(steps)} actions)",
            description=f"Automated scaling plan with {analysis_result.total_recommendations} recommendations "
                       f"based on {analysis_result.resource_pressure_score:.1f}% resource pressure",
            target_resources=[f"deployments in various namespaces"],
            affected_namespaces=["default"],
            estimated_execution_time=30,
            steps=steps,
            kubectl_commands=kubectl_commands,
            business_context={
                "focus_area": focus_area or "mixed",
                "resource_pressure_score": analysis_result.resource_pressure_score,
                "workload_recommendations": len(analysis_result.workload_scaling_recommendations),
                "node_recommendations": len(analysis_result.node_scaling_recommendations),
                "hpa_recommendations": len(analysis_result.hpa_recommendations)
            },
            technical_context={
                "analysis_id": analysis_result.analysis_id,
                "total_recommendations": analysis_result.total_recommendations
            },
            priority="high" if analysis_result.resource_pressure_score > 80 else "medium"
        )
    
    def get_scaling_stats(self) -> Dict[str, Any]:
        """Get scaling manager statistics."""
        return {
            "analyses_performed": self.analyses_performed,
            "recommendations_generated": self.recommendations_generated,
            "avg_recommendations_per_analysis": (
                self.recommendations_generated / self.analyses_performed
                if self.analyses_performed > 0 else 0
            ),
            "scaling_thresholds": {
                "cpu_scale_up": self.cpu_scale_up_threshold,
                "cpu_scale_down": self.cpu_scale_down_threshold,
                "memory_scale_up": self.memory_scale_up_threshold,
                "memory_scale_down": self.memory_scale_down_threshold
            }
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Health check for scaling manager."""
        try:
            return {
                "status": "healthy",
                "component": "ScalingManager",
                "analyses_performed": self.analyses_performed,
                "last_check": datetime.now().isoformat(),
                "thresholds_configured": True,
                "ready": True
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "component": "ScalingManager",
                "error": str(e),
                "ready": False
            }