"""DeploymentAgent PEE Manager - Intelligent Deployment & GitOps Agent.

TeamC 구현: PEE 사이클을 통한 지능형 배포 관리 및 GitOps
- GitOpsManager, RollbackManager 통합
- kubernetes-mcp-server와의 실시간 연동
- 자율적 배포 최적화 및 롤백 관리
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from ..shared.cluster_state_models import ClusterState
from ..shared.evaluation_models import K8sPlan, PlanType
from ..shared.pee_cycle_manager import PEECycleManager
from ...mcp_wrappers.kom_mcp.client import (
    KomMCPClient, 
    KOMCommandResult,
    KOMClusterInfo,
    KOMResourceInfo
)
from .gitops_manager import GitOpsManager, DeploymentPlan, GitOpsAnalysisResult, DeploymentStrategy
from .rollback_manager import RollbackManager, RollbackPlan, RollbackAnalysisResult, RollbackStrategy


class DeploymentAgentPEEManager(PEECycleManager):
    """DeploymentAgent PEE Cycle Manager - TeamC Implementation.
    
    지능형 배포 및 GitOps 관리를 위한 PEE 사이클 구현:
    
    PLAN Phase:
    - 배포 전략 분석: Rolling Update, Blue-Green, Canary 전략 결정
    - GitOps 워크플로우: ArgoCD, Flux 기반 배포 파이프라인 관리
    - 롤백 계획: 자동 롤백 조건 및 전략 수립
    
    EVALUATE Phase:
    - Flash LLM을 통한 배포 리스크 평가
    - 비즈니스 영향도 및 배포 우선순위 결정
    - 자동 배포 vs 수동 승인 판단
    
    EXECUTE Phase:
    - 자동 배포 실행
    - 실시간 모니터링
    - 자동 롤백 또는 진행
    """
    
    def __init__(self, agent_name: str = "DeploymentAgent"):
        """Initialize DeploymentAgent PEE Manager."""
        super().__init__(agent_name)
        
        # Core deployment management components
        self.gitops_manager = GitOpsManager()
        self.rollback_manager = RollbackManager()
        
        # MCP integration
        self.kom_client = None  # Will be initialized when needed
        
        # Deployment metrics
        self.deployments_analyzed = 0
        self.deployments_executed = 0
        self.rollbacks_performed = 0
        self.gitops_syncs = 0
        self.deployment_successes = 0
        self.deployment_failures = 0
        
        # Configuration
        self.enable_auto_deployment = True
        self.enable_auto_rollback = True  
        self.enable_gitops_sync = True
        self.deployment_timeout_minutes = 15
        self.rollback_trigger_threshold = 0.8  # 80% success rate threshold
        self.canary_success_threshold = 0.95  # 95% success rate for canary
        
        # Deployment strategies preference
        self.preferred_strategies = [
            DeploymentStrategy.CANARY,
            DeploymentStrategy.ROLLING_UPDATE,
            DeploymentStrategy.BLUE_GREEN
        ]
        
        self.logger = logging.getLogger(f"deployment.pee.{agent_name}")
    
    async def _create_plan(
        self,
        query: str,
        cluster_state: ClusterState,
        context: Optional[Dict[str, Any]] = None,
        plan_type: Optional[PlanType] = None
    ) -> K8sPlan:
        """Create intelligent deployment & GitOps plan.
        
        Analyzes deployment requirements using GitOpsManager, RollbackManager 
        and KOM MCP integration for optimal deployment strategy.
        """
        plan_id = f"deployment_plan_{int(datetime.now().timestamp() * 1000)}"
        self.logger.info(f"Creating deployment plan {plan_id} for query: {query[:100]}...")
        
        try:
            # Step 1: Comprehensive Deployment Analysis
            analyses = await self._perform_comprehensive_deployment_analysis(cluster_state, query, context)
            
            # Step 2: Classify plan type if not provided
            if not plan_type:
                plan_type = self._classify_deployment_plan_type(query, analyses)
            
            # Step 3: Generate plan based on analysis results
            plan = await self._generate_deployment_plan_from_analyses(
                plan_id, query, cluster_state, analyses, plan_type, context
            )
            
            self.logger.info(f"Created deployment plan with {len(plan.steps)} steps")
            return plan
            
        except Exception as e:
            self.logger.error(f"Failed to create deployment plan: {str(e)}")
            # Return fallback plan
            return self._create_fallback_deployment_plan(plan_id, query, cluster_state, str(e))
    
    async def _perform_comprehensive_deployment_analysis(
        self, 
        cluster_state: ClusterState, 
        query: str,
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Perform comprehensive deployment analysis."""
        analyses = {}
        
        # GitOps Analysis
        if self.enable_gitops_sync:
            try:
                self.logger.info("Performing GitOps analysis...")
                gitops_result = await self.gitops_manager.analyze_deployment_requirements(
                    cluster_state, 
                    context
                )
                analyses["gitops"] = gitops_result
                self.gitops_syncs += 1
                
                if gitops_result:
                    self.deployments_analyzed += len(gitops_result.deployment_plans)
                    self.logger.info(
                        f"GitOps analysis completed: {len(gitops_result.deployment_plans)} deployment plans, "
                        f"strategy: {gitops_result.recommended_strategy}"
                    )
                
            except Exception as e:
                self.logger.warning(f"GitOps analysis failed: {str(e)}")
                analyses["gitops"] = None
        
        # Rollback Analysis  
        try:
            self.logger.info("Performing rollback analysis...")
            rollback_result = await self.rollback_manager.analyze_rollback_readiness(
                cluster_state,
                context
            )
            analyses["rollback"] = rollback_result
            
            if rollback_result:
                self.logger.info(
                    f"Rollback analysis completed: {rollback_result.rollback_readiness_score:.1f}% ready, "
                    f"{len(rollback_result.rollback_plans)} rollback plans available"
                )
            
        except Exception as e:
            self.logger.warning(f"Rollback analysis failed: {str(e)}")
            analyses["rollback"] = None
        
        # KOM MCP Integration - Real-time cluster state
        try:
            self.logger.info("Performing KOM MCP cluster analysis...")
            kom_analysis = await self._perform_kom_cluster_analysis(cluster_state)
            analyses["kom_cluster"] = kom_analysis
            
        except Exception as e:
            self.logger.warning(f"KOM cluster analysis failed: {str(e)}")
            analyses["kom_cluster"] = None
        
        return analyses
    
    async def _perform_kom_cluster_analysis(self, cluster_state: ClusterState) -> Optional[Dict[str, Any]]:
        """Perform cluster analysis using KOM MCP."""
        try:
            async with KomMCPClient() as kom:
                # Health check first
                health = await kom.health_check()
                if health.get("status") != "healthy":
                    self.logger.warning("KOM MCP server not healthy")
                    return None
                
                # Get cluster info
                cluster_info = await kom.get_cluster_info()
                
                # Get deployment resources
                deployments = await kom.get_resources("deployments")
                services = await kom.get_resources("services") 
                ingresses = await kom.get_resources("ingresses")
                
                # Get cluster metrics
                metrics = await kom.get_cluster_metrics()
                
                analysis = {
                    "cluster_info": cluster_info,
                    "deployments_count": len(deployments),
                    "services_count": len(services),
                    "ingresses_count": len(ingresses),
                    "cluster_metrics": metrics,
                    "deployment_readiness": self._assess_deployment_readiness(deployments, metrics),
                    "resource_availability": self._assess_resource_availability(metrics)
                }
                
                self.logger.info(f"KOM analysis: {len(deployments)} deployments, cluster utilization: {metrics.cpu_usage_percent:.1f}%")
                return analysis
                
        except Exception as e:
            self.logger.warning(f"KOM cluster analysis failed: {str(e)}")
        
        return None
    
    def _assess_deployment_readiness(self, deployments: List[KOMResourceInfo], metrics: Any) -> Dict[str, Any]:
        """Assess cluster readiness for new deployments."""
        ready_deployments = sum(1 for d in deployments if d.ready)
        total_deployments = len(deployments)
        readiness_ratio = ready_deployments / total_deployments if total_deployments > 0 else 1.0
        
        # Check resource availability
        cpu_available = 100 - metrics.cpu_usage_percent
        memory_available = 100 - metrics.memory_usage_percent
        
        readiness_score = (readiness_ratio * 0.5 + 
                          (cpu_available / 100) * 0.3 + 
                          (memory_available / 100) * 0.2) * 100
        
        return {
            "readiness_score": readiness_score,
            "ready_deployments": ready_deployments,
            "total_deployments": total_deployments,
            "cpu_available_percent": cpu_available,
            "memory_available_percent": memory_available,
            "recommendation": "ready" if readiness_score > 70 else "wait"
        }
    
    def _assess_resource_availability(self, metrics: Any) -> Dict[str, Any]:
        """Assess resource availability for deployments."""
        return {
            "cpu_usage": metrics.cpu_usage_percent,
            "memory_usage": metrics.memory_usage_percent,
            "disk_usage": metrics.disk_usage_percent,
            "availability_status": "high" if metrics.cpu_usage_percent < 60 else "medium" if metrics.cpu_usage_percent < 80 else "low"
        }
    
    def _classify_deployment_plan_type(self, query: str, analyses: Dict[str, Any]) -> PlanType:
        """Classify deployment plan type based on query and analysis results."""
        query_lower = query.lower()
        
        # Emergency deployment situations
        if any(term in query_lower for term in ["emergency", "urgent", "hotfix", "critical"]):
            return PlanType.EMERGENCY_RESPONSE
            
        # Standard deployment
        if any(term in query_lower for term in ["deploy", "release", "rollout", "update"]):
            return PlanType.DEPLOYMENT
            
        # Rollback operations
        if any(term in query_lower for term in ["rollback", "revert", "undo"]):
            return PlanType.DEPLOYMENT  # Rollback is still a deployment operation
            
        # GitOps sync operations
        if any(term in query_lower for term in ["sync", "gitops", "argocd", "flux"]):
            return PlanType.DEPLOYMENT
        
        # Check analysis results for emergency conditions
        rollback_result = analyses.get("rollback")
        if rollback_result and hasattr(rollback_result, 'immediate_rollback_required'):
            if rollback_result.immediate_rollback_required:
                return PlanType.EMERGENCY_RESPONSE
        
        return PlanType.DEPLOYMENT  # Default for deployment agent
    
    async def _generate_deployment_plan_from_analyses(
        self,
        plan_id: str,
        query: str, 
        cluster_state: ClusterState,
        analyses: Dict[str, Any],
        plan_type: PlanType,
        context: Optional[Dict[str, Any]]
    ) -> K8sPlan:
        """Generate deployment execution plan from analysis results."""
        
        if plan_type == PlanType.EMERGENCY_RESPONSE:
            return await self._create_emergency_deployment_plan(
                plan_id, query, cluster_state, analyses, context
            )
        elif plan_type == PlanType.DEPLOYMENT:
            return await self._create_standard_deployment_plan(
                plan_id, query, cluster_state, analyses, context
            )
        else:
            # General deployment assessment plan
            return await self._create_comprehensive_deployment_plan(
                plan_id, query, cluster_state, analyses, context
            )
    
    async def _create_standard_deployment_plan(
        self,
        plan_id: str,
        query: str,
        cluster_state: ClusterState, 
        analyses: Dict[str, Any],
        context: Optional[Dict[str, Any]]
    ) -> K8sPlan:
        """Create standard deployment plan."""
        steps = []
        kubectl_commands = []
        target_resources = []
        
        # Extract analysis results
        gitops_result = analyses.get("gitops")
        rollback_result = analyses.get("rollback")
        kom_analysis = analyses.get("kom_cluster")
        
        # Pre-deployment validation
        steps.append({
            "description": "Pre-deployment validation",
            "command": "kubectl get deployments --all-namespaces -o wide",
            "risk_level": "low"
        })
        kubectl_commands.append("kubectl get deployments --all-namespaces")
        
        # Check cluster readiness
        if kom_analysis:
            readiness = kom_analysis.get("deployment_readiness", {})
            if readiness.get("recommendation") == "wait":
                steps.append({
                    "description": f"Cluster readiness check (score: {readiness.get('readiness_score', 0):.1f}%)",
                    "command": "kubectl top nodes",
                    "risk_level": "medium"
                })
                kubectl_commands.append("kubectl top nodes")
        
        # GitOps deployment steps
        if gitops_result and hasattr(gitops_result, 'deployment_plans'):
            for plan in gitops_result.deployment_plans[:2]:  # Limit to 2 deployments
                steps.append({
                    "description": f"Deploy application: {plan.application_name}",
                    "command": f"kubectl apply -f {plan.manifest_path}",
                    "risk_level": "medium"
                })
                kubectl_commands.append("kubectl apply")
                target_resources.append(plan.application_name)
        
        # Rollback preparation
        if rollback_result and hasattr(rollback_result, 'rollback_plans'):
            steps.append({
                "description": "Prepare rollback strategy",
                "command": "kubectl rollout history deployment --all-namespaces",
                "risk_level": "low"
            })
            kubectl_commands.append("kubectl rollout history")
        
        # Post-deployment monitoring
        steps.append({
            "description": "Post-deployment monitoring setup",
            "command": "kubectl get pods --all-namespaces | grep -E '(Running|Pending|Failed)'",
            "risk_level": "low"
        })
        kubectl_commands.append("kubectl get pods --all-namespaces")
        
        # Default steps if no specific analysis
        if len(steps) <= 2:  # Only pre-deployment and monitoring
            steps.insert(1, {
                "description": "Standard application deployment",
                "command": "kubectl get deployments --all-namespaces",
                "risk_level": "medium"
            })
            kubectl_commands.append("kubectl get deployments --all-namespaces")
        
        deployment_count = len(gitops_result.deployment_plans) if gitops_result else 1
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=plan_type,
            title=f"Standard Deployment Plan ({deployment_count} applications)",
            description=f"Automated deployment execution with monitoring and rollback readiness",
            target_resources=target_resources,
            affected_namespaces=[ns.name for ns in cluster_state.namespaces[:3]],
            estimated_execution_time=len(steps) * 90,  # 90s per deployment step
            steps=steps,
            kubectl_commands=kubectl_commands,
            business_context={
                "focus": "standard_deployment",
                "deployment_strategy": gitops_result.recommended_strategy.value if gitops_result else "rolling_update",
                "applications_count": deployment_count,
                "auto_rollback_enabled": self.enable_auto_rollback,
                "gitops_enabled": self.enable_gitops_sync
            },
            technical_context={
                "cluster_readiness": kom_analysis.get("deployment_readiness", {}).get("readiness_score", 0) if kom_analysis else 0,
                "resource_availability": kom_analysis.get("resource_availability", {}) if kom_analysis else {},
                "rollback_plans_available": len(rollback_result.rollback_plans) if rollback_result else 0,
                "analysis_timestamp": datetime.now().isoformat()
            },
            priority="medium"
        )
    
    async def _create_emergency_deployment_plan(
        self,
        plan_id: str,
        query: str,
        cluster_state: ClusterState,
        analyses: Dict[str, Any],
        context: Optional[Dict[str, Any]]
    ) -> K8sPlan:
        """Create emergency deployment/rollback plan."""
        steps = [
            {
                "description": "EMERGENCY: Check deployment status",
                "command": "kubectl get deployments --all-namespaces -o wide",
                "risk_level": "high"
            },
            {
                "description": "EMERGENCY: Check failed pods",
                "command": "kubectl get pods --all-namespaces --field-selector=status.phase=Failed",
                "risk_level": "high"
            },
            {
                "description": "EMERGENCY: Check rollback history",
                "command": "kubectl rollout history deployment --all-namespaces",
                "risk_level": "medium"
            },
            {
                "description": "EMERGENCY: Prepare immediate rollback",
                "command": "kubectl get replicasets --all-namespaces | grep -v ' 0 '",
                "risk_level": "medium"
            }
        ]
        
        kubectl_commands = [
            "kubectl get deployments --all-namespaces",
            "kubectl get pods --all-namespaces",
            "kubectl rollout history",
            "kubectl get replicasets --all-namespaces"
        ]
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=PlanType.EMERGENCY_RESPONSE,
            title="EMERGENCY: Deployment Response",
            description=f"Emergency deployment response to: {query}",
            target_resources=[],
            affected_namespaces=["all"],
            estimated_execution_time=180,  # 3 minutes for emergency
            steps=steps,
            kubectl_commands=kubectl_commands,
            business_context={
                "focus": "emergency_deployment_response",
                "priority": "critical",
                "query": query,
                "immediate_action_required": True,
                "auto_rollback_enabled": True
            },
            technical_context={
                "emergency_mode": True,
                "deployment_alert": True,
                "cluster_health": cluster_state.is_healthy(),
                "timestamp": datetime.now().isoformat()
            },
            priority="critical"
        )
    
    async def _create_comprehensive_deployment_plan(
        self,
        plan_id: str,
        query: str,
        cluster_state: ClusterState,
        analyses: Dict[str, Any],
        context: Optional[Dict[str, Any]]
    ) -> K8sPlan:
        """Create comprehensive deployment assessment plan."""
        steps = [
            {
                "description": "Comprehensive deployment analysis - current state",
                "command": "kubectl get all --all-namespaces | head -20",
                "risk_level": "low"
            },
            {
                "description": "Comprehensive deployment analysis - GitOps status",
                "command": "kubectl get applications -A 2>/dev/null || echo 'No ArgoCD applications found'",
                "risk_level": "low"
            },
            {
                "description": "Comprehensive deployment analysis - rollout status",
                "command": "kubectl get deployments --all-namespaces -o jsonpath='{.items[*].status}'",
                "risk_level": "low"
            },
            {
                "description": "Comprehensive deployment analysis - resource utilization",
                "command": "kubectl top pods --all-namespaces --sort-by=memory",
                "risk_level": "low"
            }
        ]
        
        kubectl_commands = [
            "kubectl get all --all-namespaces",
            "kubectl get applications -A",
            "kubectl get deployments --all-namespaces",
            "kubectl top pods --all-namespaces"
        ]
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=PlanType.DEPLOYMENT,
            title="Comprehensive Deployment Assessment",
            description="Full deployment posture assessment and GitOps sync analysis",
            target_resources=[],
            affected_namespaces=[ns.name for ns in cluster_state.namespaces[:5]],
            estimated_execution_time=240,  # 4 minutes comprehensive analysis
            steps=steps,
            kubectl_commands=kubectl_commands,
            business_context={
                "focus": "comprehensive_deployment_assessment",
                "gitops_integration": True,
                "rollback_assessment": True
            },
            technical_context={
                "cluster_namespaces": len(cluster_state.namespaces),
                "cluster_deployments": len([pod for pod in cluster_state.pods if pod.labels.get("app")]),
                "analysis_timestamp": datetime.now().isoformat()
            }
        )
    
    def _create_fallback_deployment_plan(
        self, 
        plan_id: str, 
        query: str, 
        cluster_state: ClusterState, 
        error: str
    ) -> K8sPlan:
        """Create fallback deployment plan when analysis fails."""
        steps = [
            {
                "description": "Basic deployment check - cluster status",
                "command": "kubectl get nodes",
                "risk_level": "low"
            },
            {
                "description": "Basic deployment check - deployments overview",
                "command": "kubectl get deployments --all-namespaces",
                "risk_level": "low"  
            }
        ]
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=PlanType.DEPLOYMENT,
            title=f"Fallback Deployment Plan",
            description=f"Basic deployment assessment (analysis failed: {error[:100]})",
            target_resources=[],
            affected_namespaces=["default"],
            estimated_execution_time=60,
            steps=steps,
            kubectl_commands=["kubectl get nodes", "kubectl get deployments --all-namespaces"],
            business_context={
                "focus": "fallback_deployment",
                "error": error,
                "query": query
            },
            technical_context={
                "fallback_mode": True,
                "timestamp": datetime.now().isoformat()
            }
        )
    
    def get_deployment_stats(self) -> Dict[str, Any]:
        """Get DeploymentAgent PEE manager statistics."""
        base_stats = self.get_cycle_stats()
        deployment_stats = {
            "deployments_analyzed": self.deployments_analyzed,
            "deployments_executed": self.deployments_executed,
            "rollbacks_performed": self.rollbacks_performed,
            "gitops_syncs": self.gitops_syncs,
            "deployment_successes": self.deployment_successes,
            "deployment_failures": self.deployment_failures,
            "success_rate": (
                self.deployment_successes / (self.deployment_successes + self.deployment_failures) * 100
                if (self.deployment_successes + self.deployment_failures) > 0 else 0
            ),
            "component_health": {
                "gitops_manager": "healthy",
                "rollback_manager": "healthy",
                "kom_mcp": "connected"
            },
            "configuration": {
                "auto_deployment_enabled": self.enable_auto_deployment,
                "auto_rollback_enabled": self.enable_auto_rollback,
                "gitops_sync_enabled": self.enable_gitops_sync,
                "deployment_timeout_minutes": self.deployment_timeout_minutes,
                "rollback_trigger_threshold": self.rollback_trigger_threshold,
                "preferred_strategies": [s.value for s in self.preferred_strategies]
            }
        }
        
        return {**base_stats, **deployment_stats}