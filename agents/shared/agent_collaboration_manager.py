"""Agent Collaboration Manager for K8s Intelligent Operations System.

Advanced collaboration manager that coordinates multi-agent workflows,
manages resource conflicts, and optimizes agent collaboration patterns
for maximum effectiveness and efficiency.

Phase 3.2: Agent collaboration management with intelligent strategy selection.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Set, Tuple

from .cluster_state_models import ClusterState
from .evaluation_models import K8sPlan, PlanType
from .k8s_models import K8sTaskType
from .orchestrator_patterns import (
    OrchestrationStrategy,
    CollaborationMode,
    OrchestrationTask,
    CollaborationResult,
    AgentCapability,
    OrchestrationPatternFactory,
    ResourceLock
)


@dataclass
class AgentMetrics:
    """Agent performance and utilization metrics."""
    agent_name: str
    total_tasks_completed: int = 0
    successful_tasks: int = 0
    failed_tasks: int = 0
    average_execution_time_ms: float = 0.0
    current_load_percentage: float = 0.0
    quality_score: float = 1.0
    availability_score: float = 1.0
    collaboration_score: float = 1.0
    last_activity: Optional[datetime] = None
    
    # Performance trends
    success_rate_trend: List[float] = field(default_factory=list)
    execution_time_trend: List[float] = field(default_factory=list)
    load_trend: List[float] = field(default_factory=list)
    
    def get_success_rate(self) -> float:
        """Calculate current success rate."""
        if self.total_tasks_completed == 0:
            return 1.0
        return self.successful_tasks / self.total_tasks_completed
    
    def update_metrics(self, success: bool, execution_time_ms: float) -> None:
        """Update agent metrics with latest task result."""
        self.total_tasks_completed += 1
        if success:
            self.successful_tasks += 1
        else:
            self.failed_tasks += 1
        
        # Update average execution time (exponential moving average)
        alpha = 0.1
        if self.average_execution_time_ms == 0:
            self.average_execution_time_ms = execution_time_ms
        else:
            self.average_execution_time_ms = (
                alpha * execution_time_ms + 
                (1 - alpha) * self.average_execution_time_ms
            )
        
        # Update trends
        self.success_rate_trend.append(self.get_success_rate())
        self.execution_time_trend.append(execution_time_ms)
        
        # Keep only last 10 data points for trends
        if len(self.success_rate_trend) > 10:
            self.success_rate_trend = self.success_rate_trend[-10:]
        if len(self.execution_time_trend) > 10:
            self.execution_time_trend = self.execution_time_trend[-10:]
        
        self.last_activity = datetime.now()


@dataclass
class CollaborationContext:
    """Context for agent collaboration."""
    task_complexity: str = "medium"  # low, medium, high, critical
    urgency_level: str = "normal"    # low, normal, high, emergency
    resource_constraints: List[str] = field(default_factory=list)
    quality_requirements: Dict[str, float] = field(default_factory=dict)
    collaboration_preferences: Dict[str, Any] = field(default_factory=dict)
    business_context: Dict[str, Any] = field(default_factory=dict)


class AgentCollaborationManager:
    """Advanced agent collaboration manager.
    
    Manages multi-agent workflows with intelligent strategy selection,
    resource conflict resolution, and performance optimization.
    
    Key Features:
    - Intelligent orchestration strategy selection
    - Dynamic agent capability assessment  
    - Resource conflict detection and resolution
    - Performance-based agent selection and load balancing
    - Collaboration pattern optimization
    - Consensus building and quality assurance
    """
    
    def __init__(self):
        """Initialize collaboration manager."""
        self.logger = logging.getLogger("collaboration_manager")
        
        # Core components
        self.pattern_factory = OrchestrationPatternFactory()
        
        # Agent management
        self.registered_agents: Dict[str, Any] = {}
        self.agent_capabilities: Dict[str, AgentCapability] = {}
        self.agent_metrics: Dict[str, AgentMetrics] = {}
        
        # Collaboration tracking
        self.active_collaborations: Dict[str, OrchestrationTask] = {}
        self.completed_collaborations: List[CollaborationResult] = []
        self.collaboration_history_limit = 100
        
        # Resource management
        self.resource_locks: Dict[str, ResourceLock] = {}
        
        # Performance tracking
        self.total_collaborations = 0
        self.successful_collaborations = 0
        self.average_collaboration_time_ms = 0.0
        
        # Configuration
        self.max_concurrent_collaborations = 10
        self.default_consensus_threshold = 0.7
        self.default_quality_threshold = 0.8
        self.agent_selection_strategy = "performance_weighted"  # performance_weighted, round_robin, load_balanced
        
        self.logger.info("Agent Collaboration Manager initialized")
    
    async def register_agent(
        self, 
        agent_name: str, 
        agent_instance: Any,
        capabilities: List[K8sTaskType],
        specializations: Optional[List[str]] = None
    ) -> bool:
        """Register agent for collaboration.
        
        Args:
            agent_name: Unique agent identifier
            agent_instance: Agent instance with PEE cycle capabilities
            capabilities: List of task types the agent can handle
            specializations: Optional list of agent specializations
            
        Returns:
            Registration success status
        """
        try:
            self.registered_agents[agent_name] = agent_instance
            
            self.agent_capabilities[agent_name] = AgentCapability(
                agent_name=agent_name,
                task_types=capabilities,
                specializations=specializations or [],
                performance_metrics={},
                current_load=0.0,
                max_concurrent_tasks=getattr(agent_instance, 'max_concurrent_tasks', 5),
                availability_score=1.0,
                quality_score=1.0
            )
            
            self.agent_metrics[agent_name] = AgentMetrics(agent_name=agent_name)
            
            self.logger.info(f"Agent {agent_name} registered with capabilities: {capabilities}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to register agent {agent_name}: {str(e)}")
            return False
    
    async def execute_collaborative_task(
        self,
        query: str,
        task_type: K8sTaskType,
        cluster_state: ClusterState,
        context: Optional[CollaborationContext] = None,
        preferred_agents: Optional[List[str]] = None,
        strategy: Optional[OrchestrationStrategy] = None
    ) -> CollaborationResult:
        """Execute task with intelligent agent collaboration.
        
        Args:
            query: User query or task description
            task_type: Type of K8s task to execute
            cluster_state: Current cluster state
            context: Optional collaboration context
            preferred_agents: Optional list of preferred agents
            strategy: Optional orchestration strategy
            
        Returns:
            Collaboration result with execution details
        """
        collaboration_context = context or CollaborationContext()
        
        # Check concurrent collaboration limit
        if len(self.active_collaborations) >= self.max_concurrent_collaborations:
            raise Exception("Maximum concurrent collaborations reached")
        
        # Create orchestration task
        task = await self._create_orchestration_task(
            query, task_type, collaboration_context, preferred_agents, strategy
        )
        
        self.active_collaborations[task.task_id] = task
        self.total_collaborations += 1
        
        try:
            self.logger.info(f"Starting collaborative task {task.task_id}: {query[:100]}...")
            
            # Select orchestration pattern
            pattern = self._select_orchestration_pattern(task)
            if not pattern:
                raise Exception("No suitable orchestration pattern found")
            
            # Execute collaboration
            result = await pattern.execute(task, self.registered_agents, cluster_state)
            
            # Update metrics
            await self._update_collaboration_metrics(task, result)
            
            # Store result
            self.completed_collaborations.append(result)
            if len(self.completed_collaborations) > self.collaboration_history_limit:
                self.completed_collaborations = self.completed_collaborations[-self.collaboration_history_limit:]
            
            if result.consensus_achieved:
                self.successful_collaborations += 1
            
            self.logger.info(f"Collaborative task {task.task_id} completed - "
                           f"Consensus: {result.consensus_achieved}, "
                           f"Score: {result.consensus_score:.2f}, "
                           f"Agents: {len(result.participating_agents)}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Collaborative task {task.task_id} failed: {str(e)}")
            
            # Create failure result
            return CollaborationResult(
                task_id=task.task_id,
                participating_agents=task.assigned_agents,
                collaboration_mode=task.collaboration_mode,
                individual_results={},
                consensus_achieved=False,
                consensus_score=0.0,
                execution_time_ms=0.0
            )
            
        finally:
            self.active_collaborations.pop(task.task_id, None)
    
    async def _create_orchestration_task(
        self,
        query: str,
        task_type: K8sTaskType,
        context: CollaborationContext,
        preferred_agents: Optional[List[str]],
        strategy: Optional[OrchestrationStrategy]
    ) -> OrchestrationTask:
        """Create orchestration task with intelligent configuration."""
        task_id = f"collab_{int(datetime.now().timestamp() * 1000)}"
        
        # Select agents if not specified
        if preferred_agents:
            assigned_agents = [agent for agent in preferred_agents if agent in self.registered_agents]
        else:
            assigned_agents = await self._select_optimal_agents(task_type, context)
        
        # Select strategy if not specified
        if not strategy:
            strategy = await self._select_optimal_strategy(task_type, context, assigned_agents)
        
        # Determine collaboration mode
        collaboration_mode = await self._determine_collaboration_mode(strategy, context)
        
        # Extract resource requirements
        resource_requirements = await self._extract_resource_requirements(query, task_type)
        
        return OrchestrationTask(
            task_id=task_id,
            query=query,
            task_type=task_type,
            priority=self._map_urgency_to_priority(context.urgency_level),
            assigned_agents=assigned_agents,
            required_capabilities=self._extract_required_capabilities(task_type),
            resource_requirements=resource_requirements,
            collaboration_mode=collaboration_mode,
            strategy=strategy,
            context={
                "collaboration_context": context,
                "cluster_analysis_required": True,
                "quality_requirements": context.quality_requirements,
                "business_context": context.business_context
            },
            consensus_threshold=context.quality_requirements.get("consensus_threshold", self.default_consensus_threshold),
            quality_threshold=context.quality_requirements.get("quality_threshold", self.default_quality_threshold),
            timeout_minutes=self._calculate_timeout(context.task_complexity, len(assigned_agents))
        )
    
    async def _select_optimal_agents(
        self, 
        task_type: K8sTaskType, 
        context: CollaborationContext
    ) -> List[str]:
        """Select optimal agents for the task."""
        # Find capable agents
        capable_agents = []
        for agent_name, capability in self.agent_capabilities.items():
            if task_type in capability.task_types:
                capable_agents.append(agent_name)
        
        if not capable_agents:
            raise Exception(f"No agents capable of handling task type: {task_type}")
        
        # Score agents based on multiple factors
        agent_scores = {}
        for agent_name in capable_agents:
            score = await self._calculate_agent_score(agent_name, task_type, context)
            agent_scores[agent_name] = score
        
        # Select agents based on strategy and context
        if context.task_complexity in ["high", "critical"]:
            # Select top 2-3 agents for complex tasks
            sorted_agents = sorted(agent_scores.items(), key=lambda x: x[1], reverse=True)
            return [agent for agent, _ in sorted_agents[:3]]
        else:
            # Select best single agent for simple tasks
            best_agent = max(agent_scores.items(), key=lambda x: x[1])
            return [best_agent[0]]
    
    async def _calculate_agent_score(
        self, 
        agent_name: str, 
        task_type: K8sTaskType, 
        context: CollaborationContext
    ) -> float:
        """Calculate agent suitability score."""
        capability = self.agent_capabilities[agent_name]
        metrics = self.agent_metrics[agent_name]
        
        score = 0.0
        
        # Base capability score
        if task_type in capability.task_types:
            score += 0.3
        
        # Performance score
        score += 0.25 * metrics.get_success_rate()
        
        # Load balancing score (prefer less loaded agents)
        load_factor = 1.0 - (capability.current_load / 100.0)
        score += 0.2 * load_factor
        
        # Quality and availability scores
        score += 0.15 * capability.quality_score
        score += 0.1 * capability.availability_score
        
        # Specialization bonus
        if any(spec in capability.specializations for spec in context.collaboration_preferences.get("preferred_specializations", [])):
            score += 0.1
        
        # Recent activity penalty (avoid overworking agents)
        if metrics.last_activity and (datetime.now() - metrics.last_activity).seconds < 300:  # 5 minutes
            score *= 0.9
        
        return score
    
    async def _select_optimal_strategy(
        self, 
        task_type: K8sTaskType, 
        context: CollaborationContext, 
        assigned_agents: List[str]
    ) -> OrchestrationStrategy:
        """Select optimal orchestration strategy."""
        # Single agent for simple tasks
        if context.task_complexity == "low" and len(assigned_agents) == 1:
            return OrchestrationStrategy.SINGLE_AGENT
        
        # Emergency situations prefer single agent for speed
        if context.urgency_level == "emergency":
            return OrchestrationStrategy.SINGLE_AGENT
        
        # High complexity tasks benefit from collaboration
        if context.task_complexity in ["high", "critical"]:
            if len(assigned_agents) > 1:
                return OrchestrationStrategy.COLLABORATIVE
        
        # Resource-sensitive tasks need coordination
        if context.resource_constraints:
            return OrchestrationStrategy.RESOURCE_AWARE
        
        # Default strategies based on agent count
        if len(assigned_agents) == 1:
            return OrchestrationStrategy.SINGLE_AGENT
        elif len(assigned_agents) <= 3:
            return OrchestrationStrategy.PARALLEL
        else:
            return OrchestrationStrategy.COLLABORATIVE
    
    async def _determine_collaboration_mode(
        self, 
        strategy: OrchestrationStrategy, 
        context: CollaborationContext
    ) -> CollaborationMode:
        """Determine collaboration mode based on strategy and context."""
        if strategy == OrchestrationStrategy.SINGLE_AGENT:
            return CollaborationMode.INDEPENDENT
        elif strategy == OrchestrationStrategy.SEQUENTIAL:
            return CollaborationMode.COOPERATIVE
        elif strategy == OrchestrationStrategy.PARALLEL:
            return CollaborationMode.INDEPENDENT
        elif strategy == OrchestrationStrategy.COLLABORATIVE:
            return CollaborationMode.CONSENSUS_BUILDING
        elif strategy == OrchestrationStrategy.COMPETITIVE:
            return CollaborationMode.COMPETITIVE
        else:
            return CollaborationMode.COOPERATIVE
    
    async def _extract_resource_requirements(self, query: str, task_type: K8sTaskType) -> List[str]:
        """Extract resource requirements from query and task type."""
        resources = []
        
        # Simple extraction based on query content
        query_lower = query.lower()
        
        if "deploy" in query_lower or task_type == K8sTaskType.DEPLOYMENT:
            resources.append("deployment-resources")
        
        if "scale" in query_lower or "autoscal" in query_lower:
            resources.append("scaling-resources")
        
        if "rollback" in query_lower:
            resources.append("rollback-resources")
        
        if "security" in query_lower or "scan" in query_lower:
            resources.append("security-scanning")
        
        return resources
    
    def _extract_required_capabilities(self, task_type: K8sTaskType) -> List[str]:
        """Extract required capabilities for task type."""
        capability_map = {
            K8sTaskType.PERFORMANCE: ["performance_analysis", "monitoring"],
            K8sTaskType.COST_OPTIMIZATION: ["cost_analysis", "resource_optimization"],
            K8sTaskType.SCALING: ["autoscaling", "resource_management"],
            K8sTaskType.SECURITY: ["vulnerability_scanning", "compliance_checking"],
            K8sTaskType.DEPLOYMENT: ["gitops", "deployment_management"],
            K8sTaskType.ROLLBACK: ["rollback_management", "recovery"],
            K8sTaskType.LOG_ANALYSIS: ["log_analysis", "troubleshooting"],
            K8sTaskType.MONITORING: ["monitoring", "alerting"]
        }
        
        return capability_map.get(task_type, ["general"])
    
    def _map_urgency_to_priority(self, urgency_level: str) -> str:
        """Map urgency level to task priority."""
        mapping = {
            "low": "low",
            "normal": "medium",
            "high": "high",
            "emergency": "high"
        }
        return mapping.get(urgency_level, "medium")
    
    def _calculate_timeout(self, complexity: str, agent_count: int) -> int:
        """Calculate task timeout in minutes."""
        base_timeout = {
            "low": 10,
            "medium": 20,  
            "high": 30,
            "critical": 45
        }
        
        timeout = base_timeout.get(complexity, 20)
        
        # Add time for collaboration overhead
        if agent_count > 1:
            timeout += (agent_count - 1) * 5
        
        return min(timeout, 60)  # Cap at 1 hour
    
    def _select_orchestration_pattern(self, task: OrchestrationTask):
        """Select appropriate orchestration pattern for task."""
        # First try to get pattern for specific strategy
        pattern = self.pattern_factory.get_pattern(task.strategy)
        if pattern and pattern.can_handle(task):
            return pattern
        
        # Fallback to finding suitable pattern
        return self.pattern_factory.get_suitable_pattern(task)
    
    async def _update_collaboration_metrics(
        self, 
        task: OrchestrationTask, 
        result: CollaborationResult
    ) -> None:
        """Update collaboration and agent metrics."""
        # Update overall metrics
        if result.consensus_achieved:
            self.successful_collaborations += 1
        
        # Update average collaboration time
        alpha = 0.1
        if self.average_collaboration_time_ms == 0:
            self.average_collaboration_time_ms = result.execution_time_ms
        else:
            self.average_collaboration_time_ms = (
                alpha * result.execution_time_ms + 
                (1 - alpha) * self.average_collaboration_time_ms
            )
        
        # Update individual agent metrics
        for agent_name in result.participating_agents:
            if agent_name in self.agent_metrics:
                agent_result = result.individual_results.get(agent_name, {})
                success = agent_result.get("success", False)
                execution_time = agent_result.get("duration_ms", result.execution_time_ms)
                
                self.agent_metrics[agent_name].update_metrics(success, execution_time)
                
                # Update capability scores based on performance
                if agent_name in self.agent_capabilities:
                    capability = self.agent_capabilities[agent_name]
                    metrics = self.agent_metrics[agent_name]
                    
                    # Update quality score based on success rate trend
                    recent_success_rate = sum(metrics.success_rate_trend[-5:]) / min(5, len(metrics.success_rate_trend))
                    capability.quality_score = recent_success_rate
                    
                    # Update collaboration score
                    if result.consensus_achieved:
                        capability.collaboration_score = min(1.0, capability.collaboration_score + 0.05)
                    else:
                        capability.collaboration_score = max(0.5, capability.collaboration_score - 0.02)
    
    def get_agent_status(self, agent_name: Optional[str] = None) -> Dict[str, Any]:
        """Get agent status and performance metrics."""
        if agent_name:
            if agent_name not in self.agent_metrics:
                return {"error": f"Agent {agent_name} not found"}
            
            metrics = self.agent_metrics[agent_name]
            capability = self.agent_capabilities.get(agent_name)
            
            return {
                "agent_name": agent_name,
                "metrics": {
                    "total_tasks": metrics.total_tasks_completed,
                    "success_rate": f"{metrics.get_success_rate() * 100:.1f}%",
                    "average_execution_time_ms": f"{metrics.average_execution_time_ms:.1f}",
                    "current_load": f"{capability.current_load:.1f}%" if capability else "Unknown",
                    "quality_score": f"{capability.quality_score:.2f}" if capability else "Unknown",
                    "collaboration_score": f"{capability.collaboration_score:.2f}" if capability else "Unknown"
                },
                "capabilities": {
                    "task_types": [t.value for t in capability.task_types] if capability else [],
                    "specializations": capability.specializations if capability else [],
                    "max_concurrent_tasks": capability.max_concurrent_tasks if capability else "Unknown"
                },
                "last_activity": metrics.last_activity.isoformat() if metrics.last_activity else None
            }
        else:
            # Return status for all agents
            return {
                "total_agents": len(self.agent_metrics),
                "agents": {name: self.get_agent_status(name) for name in self.agent_metrics.keys()}
            }
    
    def get_collaboration_stats(self) -> Dict[str, Any]:
        """Get collaboration statistics."""
        success_rate = (
            self.successful_collaborations / self.total_collaborations 
            if self.total_collaborations > 0 else 0.0
        )
        
        # Calculate average agents per collaboration
        total_participating_agents = sum(
            len(result.participating_agents) 
            for result in self.completed_collaborations
        )
        avg_agents_per_collaboration = (
            total_participating_agents / len(self.completed_collaborations)
            if self.completed_collaborations else 0.0
        )
        
        return {
            "total_collaborations": self.total_collaborations,
            "successful_collaborations": self.successful_collaborations,
            "success_rate": f"{success_rate * 100:.1f}%",
            "average_collaboration_time_ms": f"{self.average_collaboration_time_ms:.1f}",
            "active_collaborations": len(self.active_collaborations),
            "average_agents_per_collaboration": f"{avg_agents_per_collaboration:.1f}",
            "registered_agents": len(self.registered_agents),
            "strategy_distribution": self._get_strategy_distribution(),
            "collaboration_mode_distribution": self._get_collaboration_mode_distribution()
        }
    
    def _get_strategy_distribution(self) -> Dict[str, int]:
        """Get distribution of orchestration strategies used."""
        distribution = {}
        for result in self.completed_collaborations:
            # Extract strategy from task (would need to store this in result)
            strategy = "unknown"  # Placeholder
            distribution[strategy] = distribution.get(strategy, 0) + 1
        return distribution
    
    def _get_collaboration_mode_distribution(self) -> Dict[str, int]:
        """Get distribution of collaboration modes used."""
        distribution = {}
        for result in self.completed_collaborations:
            mode = result.collaboration_mode.value
            distribution[mode] = distribution.get(mode, 0) + 1
        return distribution
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check of collaboration manager."""
        try:
            healthy_agents = 0
            for agent_name in self.registered_agents.keys():
                if agent_name in self.agent_metrics:
                    metrics = self.agent_metrics[agent_name]
                    if metrics.last_activity and (datetime.now() - metrics.last_activity).seconds < 1800:  # 30 minutes
                        healthy_agents += 1
            
            return {
                "status": "healthy",
                "component": "AgentCollaborationManager",
                "registered_agents": len(self.registered_agents),
                "healthy_agents": healthy_agents,
                "active_collaborations": len(self.active_collaborations),
                "total_collaborations": self.total_collaborations,
                "success_rate": f"{(self.successful_collaborations / self.total_collaborations * 100):.1f}%" if self.total_collaborations > 0 else "N/A",
                "patterns_available": len(self.pattern_factory.patterns),
                "ready": True
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "component": "AgentCollaborationManager",
                "error": str(e),
                "ready": False
            }


# Public interface
__all__ = [
    "AgentMetrics",
    "CollaborationContext", 
    "AgentCollaborationManager"
]