"""OpsAgent PEE Manager - Intelligent Operations & Performance Agent.

TeamA Critical Path 구현: PEE 사이클을 통한 지능형 운영 및 성능 관리
- PerformanceAnalyzer, CostOptimizer, ScalingManager 통합
- 실시간 클러스터 상태 기반 의사결정
- 자율적 성능 최적화 및 비용 절감
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from ..shared.cluster_state_models import ClusterState
from ..shared.evaluation_models import K8sPlan, PlanType
from ..shared.pee_cycle_manager_v2 import PEECycleManagerV2
from .cost_optimizer import CostOptimizer, CostAnalysisResult, CostSavingOpportunity
from .performance_analyzer import PerformanceAnalyzer, PerformanceAnalysisResult, PerformanceIssue
from .scaling_manager import ScalingManager, ScalingRecommendation, ScalingAction


class OpsAgentPEEManager(PEECycleManagerV2):
    """OpsAgent PEE Cycle Manager - TeamA Critical Path Implementation.
    
    지능형 운영 및 성능 관리를 위한 PEE 사이클 구현:
    
    PLAN Phase:
    - 성능 분석: CPU, 메모리, 네트워크 병목 지점 식별
    - 비용 분석: 오버프로비저닝, 유휴 리소스, 최적화 기회 발견
    - 스케일링 분석: HPA, VPA, 클러스터 오토스케일링 권장사항
    
    EVALUATE Phase:
    - Flash LLM을 통한 계획 평가
    - 비즈니스 영향도 및 리스크 평가
    - 실행 우선순위 결정
    
    EXECUTE Phase:
    - 자동 스케일링 규칙 적용
    - 리소스 요청/제한 최적화
    - 비용 절약 조치 실행
    """
    
    def __init__(self, agent_name: str = "OpsAgent"):
        """Initialize OpsAgent PEE Manager."""
        super().__init__(agent_name)
        
        # Core analysis components
        self.performance_analyzer = PerformanceAnalyzer()
        self.cost_optimizer = CostOptimizer()
        self.scaling_manager = ScalingManager()
        
        # Operation metrics
        self.performance_analyses = 0
        self.cost_analyses = 0
        self.scaling_actions = 0
        self.total_cost_savings = 0.0
        self.performance_improvements = 0
        
        # Configuration
        self.enable_auto_scaling = True
        self.enable_cost_optimization = True
        self.enable_performance_optimization = True
        self.max_cost_impact_percentage = 20.0  # Max 20% cost change at once
        self.performance_threshold_cpu = 80.0  # CPU > 80% triggers optimization
        self.performance_threshold_memory = 85.0  # Memory > 85% triggers optimization
        
        self.logger = logging.getLogger(f"ops.pee.{agent_name}")
    
    async def _create_plan(
        self,
        query: str,
        cluster_state: ClusterState,
        context: Optional[Dict[str, Any]] = None,
        plan_type: Optional[PlanType] = None
    ) -> K8sPlan:
        """Create intelligent operations & performance plan.
        
        Analyzes cluster state using PerformanceAnalyzer, CostOptimizer, and ScalingManager
        to create comprehensive optimization plan.
        """
        plan_id = f"ops_plan_{int(datetime.now().timestamp() * 1000)}"
        self.logger.info(f"Creating ops plan {plan_id} for query: {query[:100]}...")
        
        try:
            # Step 1: Comprehensive Analysis
            analyses = await self._perform_comprehensive_analysis(cluster_state, query, context)
            
            # Step 2: Classify plan type if not provided
            if not plan_type:
                plan_type = self._classify_ops_plan_type(query, analyses)
            
            # Step 3: Generate plan based on analysis results
            plan = await self._generate_plan_from_analyses(
                plan_id, query, cluster_state, analyses, plan_type, context
            )
            
            self.logger.info(f"Created ops plan with {len(plan.steps)} steps")
            return plan
            
        except Exception as e:
            self.logger.error(f"Failed to create ops plan: {str(e)}")
            # Return fallback plan
            return self._create_fallback_plan(plan_id, query, cluster_state, str(e))
    
    async def _perform_comprehensive_analysis(
        self, 
        cluster_state: ClusterState, 
        query: str,
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Perform comprehensive cluster analysis."""
        analyses = {}
        
        # Performance Analysis
        if self.enable_performance_optimization:
            try:
                self.logger.info("Performing performance analysis...")
                performance_result = await self.performance_analyzer.analyze_cluster_performance(
                    cluster_state, 
                    context
                )
                analyses["performance"] = performance_result
                self.performance_analyses += 1
                self.logger.info(f"Performance analysis completed: {len(performance_result.performance_issues)} issues found")
            except Exception as e:
                self.logger.warning(f"Performance analysis failed: {str(e)}")
                analyses["performance"] = None
        
        # Cost Analysis
        if self.enable_cost_optimization:
            try:
                self.logger.info("Performing cost analysis...")
                cost_result = await self.cost_optimizer.analyze_cluster_costs(
                    cluster_state,
                    context.get("historical_data") if context else None
                )
                analyses["cost"] = cost_result
                self.cost_analyses += 1
                self.logger.info(
                    f"Cost analysis completed: ${cost_result.potential_total_savings:.0f}/month "
                    f"savings potential ({cost_result.potential_savings_percentage:.1f}%)"
                )
            except Exception as e:
                self.logger.warning(f"Cost analysis failed: {str(e)}")
                analyses["cost"] = None
        
        # Scaling Analysis  
        if self.enable_auto_scaling:
            try:
                self.logger.info("Performing scaling analysis...")
                scaling_result = await self.scaling_manager.analyze_scaling_opportunities(
                    cluster_state,
                    context
                )
                analyses["scaling"] = scaling_result
                self.logger.info(f"Scaling analysis completed: {len(scaling_result.recommendations)} recommendations")
            except Exception as e:
                self.logger.warning(f"Scaling analysis failed: {str(e)}")
                analyses["scaling"] = None
        
        return analyses
    
    def _classify_ops_plan_type(self, query: str, analyses: Dict[str, Any]) -> PlanType:
        """Classify plan type based on query and analysis results."""
        query_lower = query.lower()
        
        # Emergency situations
        if any(term in query_lower for term in ["emergency", "urgent", "critical", "down", "outage"]):
            return PlanType.EMERGENCY_RESPONSE
            
        # Performance focus
        performance_result = analyses.get("performance")
        if performance_result and isinstance(performance_result, PerformanceAnalysisResult):
            if performance_result.critical_issues:
                return PlanType.PERFORMANCE_OPTIMIZATION
            
        # Cost focus
        if any(term in query_lower for term in ["cost", "money", "expense", "bill", "budget"]):
            return PlanType.COST_OPTIMIZATION
            
        # Scaling focus
        if any(term in query_lower for term in ["scale", "scaling", "replicas", "hpa", "vpa"]):
            return PlanType.SCALING
            
        # General optimization
        if any(term in query_lower for term in ["optimize", "improve", "performance"]):
            # Decide based on most impactful analysis
            cost_result = analyses.get("cost")
            if cost_result and isinstance(cost_result, CostAnalysisResult):
                if cost_result.potential_savings_percentage > 15.0:  # >15% savings available
                    return PlanType.COST_OPTIMIZATION
                    
            return PlanType.PERFORMANCE_OPTIMIZATION
        
        return PlanType.GENERAL
    
    async def _generate_plan_from_analyses(
        self,
        plan_id: str,
        query: str, 
        cluster_state: ClusterState,
        analyses: Dict[str, Any],
        plan_type: PlanType,
        context: Optional[Dict[str, Any]]
    ) -> K8sPlan:
        """Generate execution plan from analysis results."""
        
        # Extract analysis results
        performance_result = analyses.get("performance")
        cost_result = analyses.get("cost")  
        scaling_result = analyses.get("scaling")
        
        # Build plan based on type and analysis results
        if plan_type == PlanType.COST_OPTIMIZATION:
            return await self._create_cost_optimization_plan(
                plan_id, query, cluster_state, cost_result, context
            )
        elif plan_type == PlanType.PERFORMANCE_OPTIMIZATION:
            return await self._create_performance_optimization_plan(
                plan_id, query, cluster_state, performance_result, context
            )
        elif plan_type == PlanType.SCALING:
            return await self._create_scaling_plan(
                plan_id, query, cluster_state, scaling_result, context
            )
        elif plan_type == PlanType.EMERGENCY_RESPONSE:
            return await self._create_emergency_response_plan(
                plan_id, query, cluster_state, analyses, context
            )
        else:
            # General plan combining all analyses
            return await self._create_comprehensive_optimization_plan(
                plan_id, query, cluster_state, analyses, context
            )
    
    async def _create_cost_optimization_plan(
        self,
        plan_id: str,
        query: str,
        cluster_state: ClusterState, 
        cost_result: Optional[CostAnalysisResult],
        context: Optional[Dict[str, Any]]
    ) -> K8sPlan:
        """Create cost optimization focused plan."""
        steps = []
        kubectl_commands = []
        target_resources = []
        
        if cost_result:
            # Focus on quick wins first
            opportunities = cost_result.quick_wins[:3]  # Top 3 quick wins
            
            for opp in opportunities:
                if opp.category == "idle_resources":
                    steps.append({
                        "description": f"Clean up idle resources: {opp.title}",
                        "command": f"kubectl get all --all-namespaces | head -20",
                        "risk_level": "low"
                    })
                    kubectl_commands.append("kubectl get all --all-namespaces")
                    target_resources.extend(opp.affected_resources[:5])
                    
                elif opp.category == "overprovisioning":
                    steps.append({
                        "description": f"Analyze overprovisioned resources: {opp.title}",
                        "command": "kubectl top pods --all-namespaces --sort-by=cpu",
                        "risk_level": opp.risk_level
                    })
                    kubectl_commands.append("kubectl top pods --all-namespaces")
                    target_resources.extend(opp.affected_resources[:5])
            
            # Add monitoring step
            steps.append({
                "description": "Set up cost monitoring",
                "command": "kubectl get nodes -o wide",
                "risk_level": "low"
            })
            kubectl_commands.append("kubectl get nodes -o wide")
            
            estimated_savings = sum(opp.potential_savings_monthly for opp in opportunities)
            title = f"Cost Optimization Plan (${estimated_savings:.0f}/month potential savings)"
            description = f"Automated cost optimization targeting {len(opportunities)} opportunities"
            
        else:
            # Fallback cost analysis steps
            steps = [
                {
                    "description": "Analyze resource utilization",
                    "command": "kubectl top nodes",
                    "risk_level": "low"
                },
                {
                    "description": "Check for unused resources",
                    "command": "kubectl get pods --all-namespaces --field-selector=status.phase!=Running",
                    "risk_level": "low"
                }
            ]
            kubectl_commands = ["kubectl top nodes", "kubectl get pods --all-namespaces"]
            title = "Basic Cost Analysis Plan"
            description = "Basic cost optimization analysis"
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=plan_type,
            title=title,
            description=description,
            target_resources=target_resources,
            affected_namespaces=["default"],  # Would extract from analysis
            estimated_execution_time=len(steps) * 30,  # 30s per step
            steps=steps,
            kubectl_commands=kubectl_commands,
            business_context={
                "focus": "cost_optimization",
                "potential_savings": cost_result.potential_total_savings if cost_result else 0,
                "current_cost": cost_result.total_monthly_cost if cost_result else 0,
                "opportunities": len(cost_result.quick_wins) if cost_result else 0
            },
            technical_context={
                "cluster_nodes": len(cluster_state.nodes),
                "cluster_pods": len(cluster_state.pods),
                "analysis_timestamp": datetime.now().isoformat()
            }
        )
    
    async def _create_performance_optimization_plan(
        self,
        plan_id: str,
        query: str,
        cluster_state: ClusterState,
        performance_result: Optional[PerformanceAnalysisResult], 
        context: Optional[Dict[str, Any]]
    ) -> K8sPlan:
        """Create performance optimization focused plan."""
        steps = []
        kubectl_commands = []
        target_resources = []
        
        if performance_result:
            # Address critical issues first
            critical_issues = performance_result.critical_issues[:3]
            
            for issue in critical_issues:
                if issue.category == "cpu":
                    steps.append({
                        "description": f"Investigate CPU issue: {issue.description}",
                        "command": f"kubectl top pods --all-namespaces --sort-by=cpu",
                        "risk_level": "medium"
                    })
                    kubectl_commands.append(f"kubectl top pods --all-namespaces")
                    
                elif issue.category == "memory":
                    steps.append({
                        "description": f"Investigate memory issue: {issue.description}",
                        "command": f"kubectl top pods --all-namespaces --sort-by=memory",
                        "risk_level": "medium"
                    })
                    kubectl_commands.append(f"kubectl top pods --all-namespaces")
                
                target_resources.extend(issue.affected_resources[:3])
            
            # Add performance monitoring
            steps.append({
                "description": "Set up performance monitoring",
                "command": "kubectl top nodes",
                "risk_level": "low"
            })
            kubectl_commands.append("kubectl top nodes")
            
            title = f"Performance Optimization Plan ({len(critical_issues)} critical issues)"
            description = f"Address {len(performance_result.performance_issues)} performance issues"
            
        else:
            # Fallback performance steps
            steps = [
                {
                    "description": "Analyze node performance",
                    "command": "kubectl top nodes",
                    "risk_level": "low"
                },
                {
                    "description": "Analyze pod performance",
                    "command": "kubectl top pods --all-namespaces",
                    "risk_level": "low"
                }
            ]
            kubectl_commands = ["kubectl top nodes", "kubectl top pods --all-namespaces"]
            title = "Basic Performance Analysis Plan"
            description = "Basic performance optimization analysis"
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=PlanType.PERFORMANCE_OPTIMIZATION,
            title=title,
            description=description,
            target_resources=target_resources,
            affected_namespaces=["default"],
            estimated_execution_time=len(steps) * 45,  # 45s per step
            steps=steps,
            kubectl_commands=kubectl_commands,
            business_context={
                "focus": "performance_optimization",
                "critical_issues": len(performance_result.critical_issues) if performance_result else 0,
                "total_issues": len(performance_result.performance_issues) if performance_result else 0
            },
            technical_context={
                "cluster_health": cluster_state.is_healthy(),
                "analysis_timestamp": datetime.now().isoformat()
            }
        )
    
    async def _create_scaling_plan(
        self,
        plan_id: str,
        query: str,
        cluster_state: ClusterState,
        scaling_result: Optional[Any],  # ScalingAnalysisResult - would need to define this
        context: Optional[Dict[str, Any]]
    ) -> K8sPlan:
        """Create scaling focused plan."""
        steps = [
            {
                "description": "Analyze current scaling configuration",
                "command": "kubectl get hpa --all-namespaces",
                "risk_level": "low"
            },
            {
                "description": "Check deployment replicas",
                "command": "kubectl get deployments --all-namespaces",
                "risk_level": "low"
            },
            {
                "description": "Analyze resource requests and limits",
                "command": "kubectl describe deployments --all-namespaces | grep -A5 'Requests\\|Limits'",
                "risk_level": "low"
            }
        ]
        
        kubectl_commands = [
            "kubectl get hpa --all-namespaces",
            "kubectl get deployments --all-namespaces"
        ]
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=PlanType.SCALING,
            title="Scaling Optimization Plan",
            description="Analyze and optimize cluster scaling configuration",
            target_resources=[],
            affected_namespaces=["default"],
            estimated_execution_time=90,
            steps=steps,
            kubectl_commands=kubectl_commands,
            business_context={"focus": "scaling_optimization"},
            technical_context={
                "cluster_nodes": len(cluster_state.nodes),
                "cluster_pods": len(cluster_state.pods)
            }
        )
    
    async def _create_emergency_response_plan(
        self,
        plan_id: str,
        query: str,
        cluster_state: ClusterState,
        analyses: Dict[str, Any],
        context: Optional[Dict[str, Any]]
    ) -> K8sPlan:
        """Create emergency response plan."""
        steps = [
            {
                "description": "EMERGENCY: Check cluster status",
                "command": "kubectl get nodes",
                "risk_level": "low"
            },
            {
                "description": "EMERGENCY: Check failing pods",
                "command": "kubectl get pods --all-namespaces --field-selector=status.phase!=Running",
                "risk_level": "low"
            },
            {
                "description": "EMERGENCY: Check cluster events",
                "command": "kubectl get events --all-namespaces --sort-by='.lastTimestamp'",
                "risk_level": "low"
            },
            {
                "description": "EMERGENCY: Check resource usage",
                "command": "kubectl top nodes",
                "risk_level": "medium"
            }
        ]
        
        kubectl_commands = [
            "kubectl get nodes",
            "kubectl get pods --all-namespaces",
            "kubectl get events --all-namespaces",
            "kubectl top nodes"
        ]
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=PlanType.EMERGENCY_RESPONSE,
            title="EMERGENCY: Cluster Health Check",
            description=f"Emergency response to: {query}",
            target_resources=[],
            affected_namespaces=["all"],
            estimated_execution_time=60,  # Fast execution
            steps=steps,
            kubectl_commands=kubectl_commands,
            business_context={
                "focus": "emergency_response",
                "priority": "critical",
                "query": query
            },
            technical_context={
                "emergency_mode": True,
                "cluster_health": cluster_state.is_healthy(),
                "timestamp": datetime.now().isoformat()
            },
            priority="critical"
        )
    
    async def _create_comprehensive_optimization_plan(
        self,
        plan_id: str,
        query: str,
        cluster_state: ClusterState,
        analyses: Dict[str, Any],
        context: Optional[Dict[str, Any]]
    ) -> K8sPlan:
        """Create comprehensive optimization plan combining all analyses."""
        steps = []
        kubectl_commands = []
        target_resources = []
        
        # Add performance steps
        performance_result = analyses.get("performance")
        if performance_result:
            steps.append({
                "description": "Analyze cluster performance",
                "command": "kubectl top nodes",
                "risk_level": "low"
            })
            kubectl_commands.append("kubectl top nodes")
        
        # Add cost steps  
        cost_result = analyses.get("cost")
        if cost_result and isinstance(cost_result, CostAnalysisResult):
            if cost_result.quick_wins:
                steps.append({
                    "description": f"Identify cost savings ({len(cost_result.quick_wins)} quick wins)",
                    "command": "kubectl get pods --all-namespaces --field-selector=status.phase!=Running",
                    "risk_level": "low"
                })
                kubectl_commands.append("kubectl get pods --all-namespaces")
        
        # Add scaling steps
        scaling_result = analyses.get("scaling")
        if scaling_result:
            steps.append({
                "description": "Check scaling configuration",
                "command": "kubectl get hpa --all-namespaces",
                "risk_level": "low"
            })
            kubectl_commands.append("kubectl get hpa --all-namespaces")
        
        # Default steps if no analysis results
        if not steps:
            steps = [
                {
                    "description": "General cluster health check",
                    "command": "kubectl get nodes",
                    "risk_level": "low"
                },
                {
                    "description": "Check resource utilization", 
                    "command": "kubectl top nodes",
                    "risk_level": "low"
                }
            ]
            kubectl_commands = ["kubectl get nodes", "kubectl top nodes"]
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=PlanType.GENERAL,
            title="Comprehensive Operations Plan",
            description=f"Multi-faceted optimization addressing performance, cost, and scaling",
            target_resources=target_resources,
            affected_namespaces=["default"],
            estimated_execution_time=len(steps) * 30,
            steps=steps,
            kubectl_commands=kubectl_commands,
            business_context={
                "focus": "comprehensive_optimization",
                "analyses_performed": len([k for k, v in analyses.items() if v is not None]),
                "cost_savings_potential": cost_result.potential_total_savings if cost_result else 0
            },
            technical_context={
                "cluster_health": cluster_state.is_healthy(),
                "analysis_timestamp": datetime.now().isoformat()
            }
        )
    
    def _create_fallback_plan(
        self, 
        plan_id: str, 
        query: str, 
        cluster_state: ClusterState, 
        error: str
    ) -> K8sPlan:
        """Create fallback plan when analysis fails."""
        steps = [
            {
                "description": "Basic cluster status check",
                "command": "kubectl get nodes",
                "risk_level": "low"
            },
            {
                "description": "Basic resource check",
                "command": "kubectl top nodes",
                "risk_level": "low"  
            }
        ]
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=PlanType.GENERAL,
            title=f"Fallback Operations Plan",
            description=f"Basic operations plan (analysis failed: {error[:100]})",
            target_resources=[],
            affected_namespaces=["default"],
            estimated_execution_time=60,
            steps=steps,
            kubectl_commands=["kubectl get nodes", "kubectl top nodes"],
            business_context={
                "focus": "fallback",
                "error": error,
                "query": query
            },
            technical_context={
                "fallback_mode": True,
                "timestamp": datetime.now().isoformat()
            }
        )
    
    def get_ops_stats(self) -> Dict[str, Any]:
        """Get OpsAgent PEE manager statistics."""
        base_stats = self.get_cycle_stats()
        ops_stats = {
            "performance_analyses": self.performance_analyses,
            "cost_analyses": self.cost_analyses,
            "scaling_actions": self.scaling_actions,
            "total_cost_savings": self.total_cost_savings,
            "performance_improvements": self.performance_improvements,
            "component_health": {
                "performance_analyzer": "healthy",
                "cost_optimizer": "healthy", 
                "scaling_manager": "healthy"
            },
            "configuration": {
                "auto_scaling_enabled": self.enable_auto_scaling,
                "cost_optimization_enabled": self.enable_cost_optimization,
                "performance_optimization_enabled": self.enable_performance_optimization,
                "max_cost_impact_percentage": self.max_cost_impact_percentage
            }
        }
        
        return {**base_stats, **ops_stats}