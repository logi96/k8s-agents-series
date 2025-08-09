"""PEE Risk Assessor - Intelligent Safety & Risk Analysis Engine.

Extracted from 2,105-line monolith pee_cycle_manager.py for maintainability.
Handles cluster risk assessment, safety validation, and rollback feasibility analysis.

Phase 6A: Clean Architecture refactoring for intelligent agent system.
"""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from .cluster_state_models import ClusterState, NodeInfo, PodInfo, PodPhase, NodeStatus
from .evaluation_models import K8sPlan, PlanType, RiskLevel
from .pee_interfaces import PEERiskAssessor


class DefaultPEERiskAssessor(PEERiskAssessor):
    """Default implementation of PEE Risk Assessor.
    
    Provides comprehensive risk assessment including:
    - Cluster health and resource pressure analysis
    - Operational complexity and timing risk evaluation
    - Rollback feasibility validation
    - Safety threshold enforcement
    - Risk mitigation recommendations
    """
    
    def __init__(self):
        """Initialize Risk Assessor."""
        self.logger = logging.getLogger(__name__)
        
        # Risk thresholds
        self.risk_thresholds = {
            "cpu_pressure": 80.0,        # CPU utilization %
            "memory_pressure": 85.0,     # Memory utilization %
            "storage_pressure": 90.0,    # Storage utilization %
            "node_unavailable": 0.3,     # Max ratio of unavailable nodes
            "pod_failure_rate": 0.1,     # Max pod failure rate
            "max_concurrent_operations": 3
        }
        
        # Risk weights for composite scoring
        self.risk_weights = {
            "cluster_health": 0.3,
            "resource_pressure": 0.25,
            "operational_complexity": 0.2,
            "timing": 0.15,
            "recovery": 0.1
        }
        
        # Assessment statistics
        self.assessment_stats = {
            "total_assessments": 0,
            "high_risk_assessments": 0,
            "rollback_validations": 0,
            "safety_violations": 0
        }
    
    async def assess_execution_risk(
        self,
        plan: K8sPlan,
        cluster_state: ClusterState,
        emergency: bool = False
    ) -> Dict[str, Any]:
        """Assess overall execution risk for the plan."""
        assessment_start = datetime.now()
        
        try:
            self.logger.info(f"Assessing execution risk for plan: {plan.plan_id}")
            
            # Perform individual risk assessments
            cluster_risk = await self.assess_cluster_health_risk(cluster_state)
            resource_risk = await self.assess_resource_pressure_risk(cluster_state, plan)
            complexity_risk = self._assess_operational_complexity_risk(plan, cluster_state)
            timing_risk = self.assess_timing_risk(plan, cluster_state)
            recovery_risk = self._assess_recovery_risk(plan, cluster_state)
            
            # Calculate composite risk score
            composite_score = (
                cluster_risk["risk_score"] * self.risk_weights["cluster_health"] +
                resource_risk["risk_score"] * self.risk_weights["resource_pressure"] +
                complexity_risk["risk_score"] * self.risk_weights["operational_complexity"] +
                timing_risk["risk_score"] * self.risk_weights["timing"] +
                recovery_risk["risk_score"] * self.risk_weights["recovery"]
            )
            
            # Determine overall risk level
            if emergency:
                # Lower risk thresholds in emergency mode
                if composite_score < 60:
                    overall_risk_level = RiskLevel.LOW
                elif composite_score < 80:
                    overall_risk_level = RiskLevel.MEDIUM
                else:
                    overall_risk_level = RiskLevel.HIGH
            else:
                # Standard risk thresholds
                if composite_score < 40:
                    overall_risk_level = RiskLevel.LOW
                elif composite_score < 70:
                    overall_risk_level = RiskLevel.MEDIUM
                else:
                    overall_risk_level = RiskLevel.HIGH
            
            # Generate risk mitigation recommendations
            mitigation_recommendations = self._generate_risk_mitigations(
                cluster_risk, resource_risk, complexity_risk, timing_risk, recovery_risk
            )
            
            # Safety validations
            safety_violations = self._validate_safety_thresholds(
                plan, cluster_state, composite_score
            )
            
            duration_ms = (datetime.now() - assessment_start).total_seconds() * 1000
            
            # Update statistics
            self.assessment_stats["total_assessments"] += 1
            if overall_risk_level == RiskLevel.HIGH:
                self.assessment_stats["high_risk_assessments"] += 1
            if safety_violations:
                self.assessment_stats["safety_violations"] += 1
            
            assessment_result = {
                "plan_id": plan.plan_id,
                "overall_risk_score": composite_score,
                "overall_risk_level": overall_risk_level.value,
                "emergency_mode": emergency,
                "assessment_timestamp": assessment_start.isoformat(),
                "assessment_duration_ms": duration_ms,
                
                # Individual risk components
                "risk_components": {
                    "cluster_health": cluster_risk,
                    "resource_pressure": resource_risk,
                    "operational_complexity": complexity_risk,
                    "timing": timing_risk,
                    "recovery": recovery_risk
                },
                
                # Safety and recommendations
                "safety_violations": safety_violations,
                "mitigation_recommendations": mitigation_recommendations,
                "approval_required": overall_risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL],
                
                # Execution guidance
                "recommended_monitoring": self._get_monitoring_requirements(overall_risk_level),
                "execution_precautions": self._get_execution_precautions(overall_risk_level, emergency)
            }
            
            self.logger.info(
                f"Risk assessment completed in {duration_ms:.1f}ms - "
                f"Overall Risk: {overall_risk_level.value} (Score: {composite_score:.1f})"
            )
            
            return assessment_result
            
        except Exception as e:
            self.logger.error(f"Risk assessment failed: {str(e)}")
            raise Exception(f"Risk assessment failed: {str(e)}")
    
    async def assess_cluster_health_risk(self, cluster_state: ClusterState) -> Dict[str, Any]:
        """Assess cluster health-related risks."""
        risk_factors = []
        risk_score = 0.0
        
        # Node health analysis
        total_nodes = len(cluster_state.nodes)
        if total_nodes == 0:
            risk_factors.append("No nodes available in cluster")
            risk_score = 100.0
        else:
            ready_nodes = sum(1 for node in cluster_state.nodes if node.status == NodeStatus.READY)
            unavailable_ratio = (total_nodes - ready_nodes) / total_nodes
            
            if unavailable_ratio > self.risk_thresholds["node_unavailable"]:
                risk_factors.append(f"High node unavailability: {unavailable_ratio:.1%}")
                risk_score += 40.0
            elif unavailable_ratio > 0:
                risk_factors.append(f"Some nodes unavailable: {unavailable_ratio:.1%}")
                risk_score += 20.0
        
        # Pod health analysis
        total_pods = len(cluster_state.pods)
        if total_pods > 0:
            failed_pods = sum(1 for pod in cluster_state.pods if pod.phase in [PodPhase.FAILED, PodPhase.UNKNOWN])
            failure_rate = failed_pods / total_pods
            
            if failure_rate > self.risk_thresholds["pod_failure_rate"]:
                risk_factors.append(f"High pod failure rate: {failure_rate:.1%}")
                risk_score += 30.0
            elif failure_rate > 0:
                risk_factors.append(f"Some pod failures detected: {failure_rate:.1%}")
                risk_score += 15.0
        
        return {
            "risk_score": min(risk_score, 100.0),
            "risk_factors": risk_factors,
            "cluster_metrics": {
                "total_nodes": total_nodes,
                "ready_nodes": ready_nodes if total_nodes > 0 else 0,
                "total_pods": total_pods,
                "failed_pods": failed_pods if total_pods > 0 else 0
            }
        }
    
    async def assess_resource_pressure_risk(
        self,
        cluster_state: ClusterState,
        plan: K8sPlan
    ) -> Dict[str, Any]:
        """Assess resource pressure and capacity risks."""
        risk_factors = []
        risk_score = 0.0
        
        # Simulate resource utilization analysis (would use real metrics in production)
        estimated_cpu_usage = 65.0  # Would come from actual monitoring
        estimated_memory_usage = 70.0
        estimated_storage_usage = 45.0
        
        # CPU pressure check
        if estimated_cpu_usage > self.risk_thresholds["cpu_pressure"]:
            risk_factors.append(f"High CPU pressure: {estimated_cpu_usage:.1f}%")
            risk_score += 35.0
        elif estimated_cpu_usage > 70.0:
            risk_factors.append(f"Moderate CPU pressure: {estimated_cpu_usage:.1f}%")
            risk_score += 20.0
        
        # Memory pressure check
        if estimated_memory_usage > self.risk_thresholds["memory_pressure"]:
            risk_factors.append(f"High memory pressure: {estimated_memory_usage:.1f}%")
            risk_score += 40.0
        elif estimated_memory_usage > 75.0:
            risk_factors.append(f"Moderate memory pressure: {estimated_memory_usage:.1f}%")
            risk_score += 25.0
        
        # Storage pressure check
        if estimated_storage_usage > self.risk_thresholds["storage_pressure"]:
            risk_factors.append(f"High storage pressure: {estimated_storage_usage:.1f}%")
            risk_score += 25.0
        elif estimated_storage_usage > 80.0:
            risk_factors.append(f"Moderate storage pressure: {estimated_storage_usage:.1f}%")
            risk_score += 15.0
        
        return {
            "risk_score": min(risk_score, 100.0),
            "risk_factors": risk_factors,
            "resource_metrics": {
                "estimated_cpu_usage": estimated_cpu_usage,
                "estimated_memory_usage": estimated_memory_usage,
                "estimated_storage_usage": estimated_storage_usage
            }
        }
    
    async def validate_rollback_feasibility(
        self,
        plan: K8sPlan,
        cluster_state: ClusterState
    ) -> Tuple[bool, str, List[str]]:
        """Validate if rollback is feasible for the plan."""
        self.assessment_stats["rollback_validations"] += 1
        
        validation_issues = []
        rollback_feasible = True
        
        # Check if plan has rollback steps defined
        if not plan.rollback_steps:
            validation_issues.append("No rollback steps defined in plan")
            rollback_feasible = False
        
        # Check rollback step validity
        for i, step in enumerate(plan.rollback_steps):
            if not step.get("command"):
                validation_issues.append(f"Rollback step {i+1} missing command")
                rollback_feasible = False
        
        # Plan type specific rollback validation
        if plan.plan_type in [PlanType.DEPLOYMENT, PlanType.SCALING]:
            # Check if deployment exists for rollback
            if not self._verify_deployment_rollback_possibility(plan, cluster_state):
                validation_issues.append("Deployment rollback not possible - no previous revision")
                # Don't mark as infeasible - might be acceptable risk
        
        # Resource state validation
        if plan.plan_type in [PlanType.PERFORMANCE_OPTIMIZATION, PlanType.COST_OPTIMIZATION]:
            # These are typically analysis operations with minimal rollback needs
            if rollback_feasible and not validation_issues:
                validation_issues.append("Analysis operations have limited rollback requirements")
        
        # Generate overall assessment
        if rollback_feasible and len(validation_issues) == 0:
            feasibility_reason = "Rollback fully feasible with defined steps"
        elif rollback_feasible and len(validation_issues) <= 2:
            feasibility_reason = f"Rollback feasible with minor concerns: {len(validation_issues)} issues"
        else:
            feasibility_reason = f"Rollback not feasible: {len(validation_issues)} blocking issues"
            rollback_feasible = False
        
        self.logger.debug(f"Rollback feasibility for {plan.plan_id}: {rollback_feasible}")
        
        return rollback_feasible, feasibility_reason, validation_issues
    
    def assess_timing_risk(
        self,
        plan: K8sPlan,
        cluster_state: ClusterState
    ) -> Dict[str, Any]:
        """Assess timing-related risks (maintenance windows, etc.)."""
        risk_factors = []
        risk_score = 0.0
        
        current_time = datetime.now()
        current_hour = current_time.hour
        
        # Business hours risk (9 AM - 6 PM)
        if 9 <= current_hour <= 18:
            risk_factors.append("Execution during business hours")
            risk_score += 20.0
        
        # Peak hours risk (10 AM - 4 PM)
        if 10 <= current_hour <= 16:
            risk_factors.append("Execution during peak business hours")
            risk_score += 15.0
        
        # Weekend vs weekday
        weekday = current_time.weekday()
        if weekday < 5:  # Monday = 0, Friday = 4
            risk_factors.append("Weekday execution - higher risk")
            risk_score += 10.0
        
        # Estimated execution time risk
        if plan.estimated_execution_time > 30:
            risk_factors.append(f"Long execution time: {plan.estimated_execution_time} minutes")
            risk_score += 25.0
        elif plan.estimated_execution_time > 15:
            risk_factors.append(f"Moderate execution time: {plan.estimated_execution_time} minutes")
            risk_score += 15.0
        
        return {
            "risk_score": min(risk_score, 100.0),
            "risk_factors": risk_factors,
            "timing_context": {
                "current_hour": current_hour,
                "is_business_hours": 9 <= current_hour <= 18,
                "is_weekday": weekday < 5,
                "estimated_duration": plan.estimated_execution_time
            }
        }
    
    # Private helper methods
    
    def _assess_operational_complexity_risk(
        self,
        plan: K8sPlan,
        cluster_state: ClusterState
    ) -> Dict[str, Any]:
        """Assess operational complexity risks."""
        risk_factors = []
        risk_score = 0.0
        
        # Step count complexity
        step_count = len(plan.steps)
        if step_count > 10:
            risk_factors.append(f"High step count: {step_count} steps")
            risk_score += 30.0
        elif step_count > 5:
            risk_factors.append(f"Moderate step count: {step_count} steps")
            risk_score += 15.0
        
        # Multi-namespace operations
        if len(plan.affected_namespaces) > 3:
            risk_factors.append(f"Multi-namespace operation: {len(plan.affected_namespaces)} namespaces")
            risk_score += 20.0
        
        # High-risk steps
        high_risk_steps = [step for step in plan.steps if step.get("risk_level") == "high"]
        if high_risk_steps:
            risk_factors.append(f"High-risk steps present: {len(high_risk_steps)} steps")
            risk_score += 25.0
        
        return {
            "risk_score": min(risk_score, 100.0),
            "risk_factors": risk_factors,
            "complexity_metrics": {
                "step_count": step_count,
                "affected_namespaces": len(plan.affected_namespaces),
                "high_risk_steps": len(high_risk_steps)
            }
        }
    
    def _assess_recovery_risk(
        self,
        plan: K8sPlan,
        cluster_state: ClusterState
    ) -> Dict[str, Any]:
        """Assess recovery and rollback risks."""
        risk_factors = []
        risk_score = 0.0
        
        # Rollback complexity
        rollback_steps = len(plan.rollback_steps)
        if rollback_steps == 0:
            risk_factors.append("No rollback steps defined")
            risk_score += 40.0
        elif rollback_steps > 5:
            risk_factors.append(f"Complex rollback: {rollback_steps} steps")
            risk_score += 20.0
        
        # Recovery time estimation
        if plan.estimated_execution_time > 60:
            risk_factors.append("Long recovery time expected")
            risk_score += 25.0
        
        return {
            "risk_score": min(risk_score, 100.0),
            "risk_factors": risk_factors,
            "recovery_metrics": {
                "rollback_steps": rollback_steps,
                "estimated_recovery_time": plan.estimated_execution_time
            }
        }
    
    def _generate_risk_mitigations(self, *risk_assessments) -> List[str]:
        """Generate risk mitigation recommendations."""
        mitigations = []
        
        # Analyze all risk factors
        all_risk_factors = []
        for assessment in risk_assessments:
            all_risk_factors.extend(assessment.get("risk_factors", []))
        
        # Generate specific mitigations
        if any("CPU pressure" in factor for factor in all_risk_factors):
            mitigations.append("Monitor CPU utilization closely during execution")
        
        if any("memory pressure" in factor for factor in all_risk_factors):
            mitigations.append("Consider scaling cluster nodes before execution")
        
        if any("business hours" in factor for factor in all_risk_factors):
            mitigations.append("Consider rescheduling to off-peak hours")
        
        if any("rollback" in factor for factor in all_risk_factors):
            mitigations.append("Prepare manual rollback procedures")
        
        if any("High step count" in factor for factor in all_risk_factors):
            mitigations.append("Execute plan in smaller batches if possible")
        
        # Default mitigations
        mitigations.extend([
            "Enable comprehensive monitoring during execution",
            "Prepare emergency response procedures",
            "Ensure team availability for support"
        ])
        
        return mitigations[:5]  # Limit to top 5 recommendations
    
    def _validate_safety_thresholds(
        self,
        plan: K8sPlan,
        cluster_state: ClusterState,
        risk_score: float
    ) -> List[str]:
        """Validate against safety thresholds."""
        violations = []
        
        # Critical risk score threshold
        if risk_score > 90.0:
            violations.append(f"Critical risk score: {risk_score:.1f} > 90.0")
        
        # Single node cluster safety
        if len(cluster_state.nodes) <= 1 and plan.plan_type in [
            PlanType.DEPLOYMENT, PlanType.SCALING, PlanType.MAINTENANCE
        ]:
            violations.append("High-risk operation on single-node cluster")
        
        # Emergency mode bypasses some safety checks
        # (would be implemented based on business requirements)
        
        return violations
    
    def _verify_deployment_rollback_possibility(
        self,
        plan: K8sPlan,
        cluster_state: ClusterState
    ) -> bool:
        """Verify if deployment rollback is possible."""
        # Simplified check - in production would verify actual deployment history
        return plan.plan_type in [PlanType.DEPLOYMENT, PlanType.SCALING]
    
    def _get_monitoring_requirements(self, risk_level: RiskLevel) -> List[str]:
        """Get monitoring requirements based on risk level."""
        base_monitoring = ["Basic execution monitoring", "Error tracking"]
        
        if risk_level in [RiskLevel.MEDIUM, RiskLevel.HIGH]:
            base_monitoring.extend([
                "Resource utilization monitoring",
                "Performance impact assessment"
            ])
        
        if risk_level == RiskLevel.HIGH:
            base_monitoring.extend([
                "Real-time alerting",
                "Continuous health checks",
                "Rollback readiness verification"
            ])
        
        return base_monitoring
    
    def _get_execution_precautions(self, risk_level: RiskLevel, emergency: bool) -> List[str]:
        """Get execution precautions based on risk level."""
        precautions = []
        
        if risk_level == RiskLevel.LOW:
            precautions = ["Standard execution monitoring"]
        elif risk_level == RiskLevel.MEDIUM:
            precautions = [
                "Enhanced monitoring during execution",
                "Rollback plan ready",
                "Team notification"
            ]
        elif risk_level == RiskLevel.HIGH:
            if emergency:
                precautions = [
                    "Emergency execution authorized",
                    "Continuous monitoring required",
                    "Immediate rollback capability",
                    "Incident response team on standby"
                ]
            else:
                precautions = [
                    "Manual approval required",
                    "Staged execution recommended",
                    "Full rollback testing required",
                    "Extended monitoring period"
                ]
        
        return precautions
    
    def get_risk_statistics(self) -> Dict[str, Any]:
        """Get risk assessment statistics."""
        total_assessments = self.assessment_stats["total_assessments"]
        
        return {
            "total_assessments": total_assessments,
            "high_risk_rate": (
                self.assessment_stats["high_risk_assessments"] / total_assessments
                if total_assessments > 0 else 0.0
            ),
            "rollback_validations": self.assessment_stats["rollback_validations"],
            "safety_violations": self.assessment_stats["safety_violations"],
            "risk_thresholds": self.risk_thresholds.copy(),
            "assessment_stats": self.assessment_stats.copy()
        }