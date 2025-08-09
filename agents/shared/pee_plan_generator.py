"""PEE Plan Generator - Intelligent Plan Creation Engine.

Extracted from 2,105-line monolith pee_cycle_manager.py for maintainability.
Handles intelligent plan generation with enhanced steps and query analysis.

Phase 6A: Clean Architecture refactoring for intelligent agent system.
"""

import logging
import re
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from .cluster_state_models import ClusterState, NodeInfo, PodInfo, PodPhase
from .evaluation_models import K8sPlan, PlanType
from .pee_interfaces import PEEPlanGenerator


class DefaultPEEPlanGenerator(PEEPlanGenerator):
    """Default implementation of PEE Plan Generator.
    
    Responsible for:
    - Intelligent query analysis and intent classification  
    - Plan generation with detailed execution steps
    - Resource and namespace identification
    - Execution time estimation
    - Business context enrichment
    """
    
    def __init__(self):
        """Initialize Plan Generator."""
        self.logger = logging.getLogger(__name__)
        
        # Plan generation statistics
        self.plan_stats = {
            "total_plans_created": 0,
            "plans_by_type": {plan_type: 0 for plan_type in PlanType},
            "avg_steps_per_plan": 0.0,
            "avg_execution_time": 0.0
        }
        
        # Query intent patterns
        self.intent_patterns = {
            PlanType.PERFORMANCE_OPTIMIZATION: [
                r"\b(performance|slow|optimize|cpu|memory|latency)\b",
                r"\b(response time|throughput|bottleneck)\b"
            ],
            PlanType.SECURITY_REMEDIATION: [
                r"\b(security|vulnerability|scan|rbac|policy|cve)\b",
                r"\b(compliance|audit|access|permission)\b"
            ],
            PlanType.DEPLOYMENT: [
                r"\b(deploy|rollout|release|version|rollback)\b",
                r"\b(application|service|update|upgrade)\b"
            ],
            PlanType.SCALING: [
                r"\b(scale|scaling|hpa|replicas|autoscal)\b",
                r"\b(load|capacity|demand|usage)\b"
            ],
            PlanType.COST_OPTIMIZATION: [
                r"\b(cost|expense|bill|waste|optimize|efficiency)\b",
                r"\b(resource utilization|right.?siz)\b"
            ],
            PlanType.EMERGENCY_RESPONSE: [
                r"\b(emergency|urgent|critical|down|outage|incident)\b",
                r"\b(p0|p1|sev1|critical|disaster)\b"
            ],
            PlanType.MAINTENANCE: [
                r"\b(fix|repair|maintenance|update|patch|cleanup)\b",
                r"\b(troubleshoot|diagnose|investigate)\b"
            ]
        }
    
    async def create_plan(
        self, 
        query: str,
        cluster_state: ClusterState,
        context: Optional[Dict[str, Any]] = None,
        plan_type: Optional[PlanType] = None,
        emergency: bool = False
    ) -> K8sPlan:
        """Generate executable plan for the given query and cluster state."""
        plan_start = datetime.now()
        
        try:
            # Analyze query intent if plan type not provided
            if not plan_type:
                plan_type, intent_context = self.analyze_query_intent(query)
                if context:
                    context.update(intent_context)
                else:
                    context = intent_context
            
            self.logger.info(f"Creating {plan_type.value} plan for query: {query[:100]}...")
            
            # Generate enhanced steps
            steps = await self.generate_enhanced_steps(
                query=query,
                plan_type=plan_type,
                cluster_state=cluster_state,
                emergency=emergency
            )
            
            # Calculate execution time
            execution_time = self.calculate_execution_time(steps)
            
            # Extract kubectl commands
            kubectl_commands = self._extract_kubectl_commands(steps)
            
            # Generate rollback steps
            rollback_steps = self._generate_rollback_steps(steps, plan_type)
            
            # Identify target resources and namespaces
            target_resources = self._identify_target_resources(query, cluster_state)
            affected_namespaces = self._identify_affected_namespaces(query, cluster_state)
            
            # Create plan
            plan_id = f"plan_{plan_type.value}_{int(datetime.now().timestamp() * 1000)}"
            
            plan = K8sPlan(
                plan_id=plan_id,
                plan_type=plan_type,
                title=self._generate_plan_title(query, plan_type),
                description=self._generate_plan_description(query, plan_type, emergency),
                target_resources=target_resources,
                affected_namespaces=affected_namespaces,
                estimated_execution_time=execution_time,
                steps=steps,
                kubectl_commands=kubectl_commands,
                rollback_steps=rollback_steps,
                business_context=self._enrich_business_context(query, context, emergency),
                technical_context=self._create_technical_context(cluster_state, plan_type),
                priority=self._determine_priority(query, plan_type, emergency)
            )
            
            # Update statistics
            self._update_plan_stats(plan_type, len(steps), execution_time)
            
            duration_ms = (datetime.now() - plan_start).total_seconds() * 1000
            self.logger.info(
                f"Plan created successfully in {duration_ms:.1f}ms - "
                f"ID: {plan_id}, Steps: {len(steps)}, Est. Time: {execution_time}min"
            )
            
            return plan
            
        except Exception as e:
            self.logger.error(f"Plan creation failed: {str(e)}")
            raise Exception(f"Failed to create plan: {str(e)}")
    
    async def generate_enhanced_steps(
        self,
        query: str,
        plan_type: PlanType,
        cluster_state: ClusterState,
        emergency: bool = False
    ) -> List[Dict[str, Any]]:
        """Generate detailed execution steps for the plan."""
        try:
            if plan_type == PlanType.PERFORMANCE_OPTIMIZATION:
                return self._generate_performance_steps(query, cluster_state, emergency)
            elif plan_type == PlanType.SECURITY_REMEDIATION:
                return self._generate_security_steps(query, cluster_state, emergency)
            elif plan_type == PlanType.DEPLOYMENT:
                return self._generate_deployment_steps(query, cluster_state, emergency)
            elif plan_type == PlanType.SCALING:
                return self._generate_scaling_steps(query, cluster_state, emergency)
            elif plan_type == PlanType.COST_OPTIMIZATION:
                return self._generate_cost_optimization_steps(query, cluster_state, emergency)
            elif plan_type == PlanType.EMERGENCY_RESPONSE:
                return self._generate_emergency_response_steps(query, cluster_state)
            elif plan_type == PlanType.MAINTENANCE:
                return self._generate_maintenance_steps(query, cluster_state, emergency)
            else:
                return self._generate_general_analysis_steps(query, cluster_state)
        
        except Exception as e:
            self.logger.error(f"Enhanced step generation failed: {str(e)}")
            # Fallback to basic steps
            return self._generate_fallback_steps(query, plan_type)
    
    def analyze_query_intent(self, query: str) -> Tuple[PlanType, Dict[str, Any]]:
        """Analyze query to determine intent and extract parameters."""
        query_lower = query.lower()
        intent_scores = {}
        context = {"query_analysis": {}}
        
        # Score each plan type based on pattern matching
        for plan_type, patterns in self.intent_patterns.items():
            score = 0
            matches = []
            
            for pattern in patterns:
                pattern_matches = re.findall(pattern, query_lower)
                if pattern_matches:
                    score += len(pattern_matches) * 10
                    matches.extend(pattern_matches)
            
            if score > 0:
                intent_scores[plan_type] = score
                context["query_analysis"][plan_type.value] = {
                    "score": score,
                    "matches": matches
                }
        
        # Determine primary intent
        if intent_scores:
            primary_intent = max(intent_scores.keys(), key=lambda k: intent_scores[k])
            context["confidence"] = intent_scores[primary_intent] / 100.0
        else:
            # Default to general operations
            primary_intent = PlanType.GENERAL
            context["confidence"] = 0.3
        
        # Extract specific parameters
        context.update(self._extract_query_parameters(query, primary_intent))
        
        self.logger.debug(f"Query intent analysis: {primary_intent.value} (confidence: {context['confidence']:.2f})")
        
        return primary_intent, context
    
    def calculate_execution_time(self, steps: List[Dict[str, Any]]) -> int:
        """Calculate estimated execution time for plan steps."""
        total_time = 0
        
        for step in steps:
            # Base time estimation by step type
            if step.get("risk_level") == "high":
                base_time = 5  # High risk steps take longer
            elif step.get("risk_level") == "medium":
                base_time = 3
            else:
                base_time = 1
            
            # Adjust based on step description
            description = step.get("description", "").lower()
            if any(keyword in description for keyword in ["analyze", "scan", "check"]):
                base_time *= 2  # Analysis steps take longer
            elif any(keyword in description for keyword in ["restart", "scale", "deploy"]):
                base_time *= 1.5  # Action steps take moderate time
            
            total_time += base_time
        
        # Add buffer time (20%)
        total_time = int(total_time * 1.2)
        
        return max(total_time, 1)  # Minimum 1 minute
    
    # Plan type specific step generators
    
    def _generate_performance_steps(
        self, 
        query: str, 
        cluster_state: ClusterState, 
        emergency: bool
    ) -> List[Dict[str, Any]]:
        """Generate performance optimization steps."""
        steps = [
            {
                "description": "Analyze current resource utilization",
                "command": "kubectl top nodes && kubectl top pods --all-namespaces",
                "risk_level": "low",
                "estimated_duration": 30
            },
            {
                "description": "Identify resource-intensive workloads",
                "command": "kubectl get pods --all-namespaces -o custom-columns=NAMESPACE:.metadata.namespace,NAME:.metadata.name,CPU:.spec.containers[*].resources.requests.cpu,MEMORY:.spec.containers[*].resources.requests.memory",
                "risk_level": "low",
                "estimated_duration": 45
            }
        ]
        
        # Add performance-specific analysis based on cluster state
        if cluster_state.pods:
            running_pods = [p for p in cluster_state.pods if p.phase == PodPhase.RUNNING]
            if len(running_pods) > 50:
                steps.append({
                    "description": "Analyze pod distribution across nodes for load balancing",
                    "command": "kubectl get pods --all-namespaces -o wide | awk '{print $8}' | sort | uniq -c",
                    "risk_level": "low",
                    "estimated_duration": 30
                })
        
        if emergency:
            steps.insert(0, {
                "description": "EMERGENCY: Quick resource pressure check",
                "command": "kubectl describe nodes | grep -E '(Pressure|Allocatable|Allocated)'",
                "risk_level": "low",
                "estimated_duration": 15
            })
        
        return steps
    
    def _generate_security_steps(
        self, 
        query: str, 
        cluster_state: ClusterState, 
        emergency: bool
    ) -> List[Dict[str, Any]]:
        """Generate security remediation steps."""
        steps = [
            {
                "description": "Perform comprehensive security scan",
                "command": "kubescape scan framework nsa --format json",
                "risk_level": "low",
                "estimated_duration": 120
            },
            {
                "description": "Check RBAC permissions and service accounts",
                "command": "kubectl get clusterrolebindings,rolebindings --all-namespaces",
                "risk_level": "low",
                "estimated_duration": 30
            },
            {
                "description": "Scan for vulnerable container images",
                "command": "kubectl get pods --all-namespaces -o jsonpath='{range .items[*]}{.spec.containers[*].image}{\"\\n\"}{end}' | sort -u",
                "risk_level": "low",
                "estimated_duration": 60
            }
        ]
        
        if emergency:
            steps.insert(0, {
                "description": "EMERGENCY: Quick security posture assessment",
                "command": "kubectl get pods --all-namespaces -o jsonpath='{range .items[*]}{.metadata.namespace}{\" \"}{.metadata.name}{\" \"}{.spec.securityContext}{\"\\n\"}{end}'",
                "risk_level": "low",
                "estimated_duration": 20
            })
        
        return steps
    
    def _generate_deployment_steps(
        self, 
        query: str, 
        cluster_state: ClusterState, 
        emergency: bool
    ) -> List[Dict[str, Any]]:
        """Generate deployment-related steps."""
        steps = [
            {
                "description": "Check current deployment status",
                "command": "kubectl get deployments --all-namespaces",
                "risk_level": "low",
                "estimated_duration": 30
            },
            {
                "description": "Verify deployment rollout history",
                "command": "kubectl rollout history deployment --all-namespaces",
                "risk_level": "low",
                "estimated_duration": 45
            }
        ]
        
        if "rollback" in query.lower():
            steps.append({
                "description": "Prepare rollback validation",
                "command": "kubectl rollout history deployment -n default",
                "risk_level": "medium",
                "estimated_duration": 30
            })
        
        return steps
    
    def _generate_scaling_steps(
        self, 
        query: str, 
        cluster_state: ClusterState, 
        emergency: bool
    ) -> List[Dict[str, Any]]:
        """Generate scaling-related steps."""
        steps = [
            {
                "description": "Analyze current scaling configuration",
                "command": "kubectl get hpa --all-namespaces",
                "risk_level": "low",
                "estimated_duration": 30
            },
            {
                "description": "Check resource utilization for scaling decisions",
                "command": "kubectl top pods --all-namespaces --sort-by=cpu",
                "risk_level": "low",
                "estimated_duration": 45
            }
        ]
        
        return steps
    
    def _generate_cost_optimization_steps(
        self, 
        query: str, 
        cluster_state: ClusterState, 
        emergency: bool
    ) -> List[Dict[str, Any]]:
        """Generate cost optimization steps."""
        steps = [
            {
                "description": "Analyze resource requests vs actual usage",
                "command": "kubectl describe nodes | grep -A 5 'Allocated resources'",
                "risk_level": "low",
                "estimated_duration": 60
            },
            {
                "description": "Identify unused or underutilized resources",
                "command": "kubectl get pods --all-namespaces --field-selector=status.phase=Succeeded,status.phase=Failed",
                "risk_level": "low",
                "estimated_duration": 45
            }
        ]
        
        return steps
    
    def _generate_emergency_response_steps(
        self, 
        query: str, 
        cluster_state: ClusterState
    ) -> List[Dict[str, Any]]:
        """Generate emergency response steps."""
        steps = [
            {
                "description": "EMERGENCY: Immediate cluster health assessment",
                "command": "kubectl get nodes && kubectl get pods --all-namespaces | grep -v Running",
                "risk_level": "low",
                "estimated_duration": 20
            },
            {
                "description": "EMERGENCY: Check critical system pods",
                "command": "kubectl get pods -n kube-system",
                "risk_level": "low", 
                "estimated_duration": 15
            },
            {
                "description": "EMERGENCY: Identify failing workloads",
                "command": "kubectl get events --all-namespaces --sort-by='.lastTimestamp' | tail -20",
                "risk_level": "low",
                "estimated_duration": 30
            }
        ]
        
        return steps
    
    def _generate_maintenance_steps(
        self, 
        query: str, 
        cluster_state: ClusterState, 
        emergency: bool
    ) -> List[Dict[str, Any]]:
        """Generate maintenance steps."""
        steps = [
            {
                "description": "Collect diagnostic information",
                "command": "kubectl cluster-info && kubectl version",
                "risk_level": "low",
                "estimated_duration": 30
            },
            {
                "description": "Check system health and events",
                "command": "kubectl get events --all-namespaces --sort-by='.lastTimestamp' | tail -50",
                "risk_level": "low",
                "estimated_duration": 45
            }
        ]
        
        return steps
    
    def _generate_general_analysis_steps(
        self, 
        query: str, 
        cluster_state: ClusterState
    ) -> List[Dict[str, Any]]:
        """Generate general analysis steps."""
        steps = [
            {
                "description": "General cluster overview",
                "command": "kubectl get all --all-namespaces",
                "risk_level": "low",
                "estimated_duration": 60
            },
            {
                "description": "Resource utilization summary",
                "command": "kubectl top nodes && kubectl top pods --all-namespaces",
                "risk_level": "low",
                "estimated_duration": 45
            }
        ]
        
        return steps
    
    def _generate_fallback_steps(self, query: str, plan_type: PlanType) -> List[Dict[str, Any]]:
        """Generate fallback steps when specific generation fails."""
        return [
            {
                "description": f"Basic {plan_type.value} analysis",
                "command": "kubectl get all --all-namespaces",
                "risk_level": "low",
                "estimated_duration": 60
            }
        ]
    
    # Helper methods
    
    def _extract_kubectl_commands(self, steps: List[Dict[str, Any]]) -> List[str]:
        """Extract kubectl commands from steps."""
        return [step.get("command", "") for step in steps if step.get("command")]
    
    def _generate_rollback_steps(self, steps: List[Dict[str, Any]], plan_type: PlanType) -> List[Dict[str, Any]]:
        """Generate rollback steps for the plan."""
        if plan_type in [PlanType.DEPLOYMENT, PlanType.SCALING]:
            return [
                {
                    "description": "Rollback to previous state if needed",
                    "command": "kubectl rollout undo deployment --to-revision=1",
                    "risk_level": "medium"
                }
            ]
        else:
            return [
                {
                    "description": "No rollback required - read-only operations",
                    "command": "echo 'No rollback needed for analysis operations'",
                    "risk_level": "low"
                }
            ]
    
    def _identify_target_resources(self, query: str, cluster_state: ClusterState) -> List[str]:
        """Identify target resources from query and cluster state."""
        resources = []
        
        # Extract resource names from query
        query_lower = query.lower()
        
        # Check for specific resource types mentioned
        if "pod" in query_lower:
            resources.extend([f"pod/{pod.name}" for pod in cluster_state.pods[:5]])
        if "node" in query_lower:
            resources.extend([f"node/{node.name}" for node in cluster_state.nodes[:3]])
        if "deployment" in query_lower:
            resources.append("deployment/all")
        
        # Default to cluster-level if no specific resources found
        if not resources:
            resources = ["cluster"]
        
        return resources[:10]  # Limit to top 10
    
    def _identify_affected_namespaces(self, query: str, cluster_state: ClusterState) -> List[str]:
        """Identify affected namespaces from query and cluster state."""
        # Extract namespace from query
        namespace_match = re.search(r'\bnamespace[:\s]+(\w+)', query.lower())
        if namespace_match:
            return [namespace_match.group(1)]
        
        # Default to active namespaces
        active_namespaces = []
        for ns in cluster_state.namespaces:
            if ns.status == "Active":
                active_namespaces.append(ns.name)
        
        return active_namespaces[:5] if active_namespaces else ["default"]
    
    def _enrich_business_context(
        self, 
        query: str, 
        context: Optional[Dict[str, Any]], 
        emergency: bool
    ) -> Dict[str, Any]:
        """Enrich business context for the plan."""
        business_context = context.copy() if context else {}
        
        business_context.update({
            "query_summary": query[:200],
            "emergency_mode": emergency,
            "created_at": datetime.now().isoformat(),
            "risk_tolerance": "low" if not emergency else "high"
        })
        
        return business_context
    
    def _create_technical_context(self, cluster_state: ClusterState, plan_type: PlanType) -> Dict[str, Any]:
        """Create technical context from cluster state."""
        return {
            "cluster_id": cluster_state.cluster_id,
            "node_count": len(cluster_state.nodes),
            "pod_count": len(cluster_state.pods),
            "namespace_count": len(cluster_state.namespaces),
            "plan_type": plan_type.value,
            "collection_timestamp": cluster_state.timestamp.isoformat()
        }
    
    def _determine_priority(self, query: str, plan_type: PlanType, emergency: bool) -> str:
        """Determine plan priority based on query and type."""
        if emergency or plan_type == PlanType.EMERGENCY_RESPONSE:
            return "critical"
        elif plan_type in [PlanType.SECURITY_REMEDIATION, PlanType.PERFORMANCE_OPTIMIZATION]:
            return "high"
        elif plan_type in [PlanType.DEPLOYMENT, PlanType.SCALING]:
            return "medium"
        else:
            return "low"
    
    def _generate_plan_title(self, query: str, plan_type: PlanType) -> str:
        """Generate descriptive plan title."""
        base_titles = {
            PlanType.PERFORMANCE_OPTIMIZATION: "Performance Analysis & Optimization",
            PlanType.SECURITY_REMEDIATION: "Security Assessment & Remediation", 
            PlanType.DEPLOYMENT: "Deployment Management",
            PlanType.SCALING: "Scaling Analysis & Adjustment",
            PlanType.COST_OPTIMIZATION: "Cost Analysis & Optimization",
            PlanType.EMERGENCY_RESPONSE: "Emergency Response Plan",
            PlanType.MAINTENANCE: "Maintenance & Troubleshooting",
            PlanType.GENERAL: "General Cluster Analysis"
        }
        
        base_title = base_titles.get(plan_type, "K8s Operations Plan")
        
        # Add query-specific context
        if len(query) > 10:
            return f"{base_title}: {query[:50]}..."
        
        return base_title
    
    def _generate_plan_description(self, query: str, plan_type: PlanType, emergency: bool) -> str:
        """Generate detailed plan description."""
        emergency_prefix = "EMERGENCY PLAN: " if emergency else ""
        
        return f"{emergency_prefix}Automated {plan_type.value} plan generated for query: '{query[:100]}...' " \
               f"Generated at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    
    def _extract_query_parameters(self, query: str, plan_type: PlanType) -> Dict[str, Any]:
        """Extract specific parameters from query based on plan type."""
        params = {}
        
        # Extract namespace
        namespace_match = re.search(r'\bnamespace[:\s]+(\w+)', query.lower())
        if namespace_match:
            params["target_namespace"] = namespace_match.group(1)
        
        # Extract numeric values (like replica counts, percentages)
        numbers = re.findall(r'\b(\d+)\b', query)
        if numbers:
            params["extracted_numbers"] = [int(n) for n in numbers]
        
        # Extract resource names
        resource_matches = re.findall(r'\b(\w+[-_]\w+)\b', query)
        if resource_matches:
            params["potential_resource_names"] = resource_matches[:5]
        
        return params
    
    def _update_plan_stats(self, plan_type: PlanType, step_count: int, execution_time: int) -> None:
        """Update plan generation statistics."""
        self.plan_stats["total_plans_created"] += 1
        self.plan_stats["plans_by_type"][plan_type] += 1
        
        # Update moving averages
        total_plans = self.plan_stats["total_plans_created"]
        
        current_avg_steps = self.plan_stats["avg_steps_per_plan"]
        self.plan_stats["avg_steps_per_plan"] = (
            (current_avg_steps * (total_plans - 1) + step_count) / total_plans
        )
        
        current_avg_time = self.plan_stats["avg_execution_time"]
        self.plan_stats["avg_execution_time"] = (
            (current_avg_time * (total_plans - 1) + execution_time) / total_plans
        )
    
    def get_plan_statistics(self) -> Dict[str, Any]:
        """Get plan generation statistics."""
        return self.plan_stats.copy()