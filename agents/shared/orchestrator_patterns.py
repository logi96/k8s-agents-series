"""Advanced Orchestration Patterns for K8s Intelligent Operations System.

Sophisticated orchestration patterns enabling complex multi-agent collaboration,
resource coordination, and intelligent task distribution across specialized agents.

Phase 3.2: Advanced orchestration patterns with conflict resolution and consensus building.
"""

import asyncio
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple, Union

from .cluster_state_models import ClusterState
from .evaluation_models import K8sPlan, PlanType, EvaluationResult
from .k8s_models import K8sTaskType


class OrchestrationStrategy(Enum):
    """Orchestration execution strategies."""
    SINGLE_AGENT = "single_agent"
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    COLLABORATIVE = "collaborative"
    COMPETITIVE = "competitive"
    HIERARCHICAL = "hierarchical"
    RESOURCE_AWARE = "resource_aware"
    CONSENSUS_BASED = "consensus_based"


class ResourceLockType(Enum):
    """Resource lock types for coordination."""
    SHARED_READ = "shared_read"
    EXCLUSIVE_WRITE = "exclusive_write"
    ADVISORY = "advisory"
    MANDATORY = "mandatory"


class CollaborationMode(Enum):
    """Agent collaboration modes."""
    INDEPENDENT = "independent"
    COOPERATIVE = "cooperative"
    COMPETITIVE = "competitive"
    MENTOR_STUDENT = "mentor_student"
    PEER_REVIEW = "peer_review"
    CONSENSUS_BUILDING = "consensus_building"


@dataclass
class ResourceLock:
    """Resource lock for agent coordination."""
    resource_id: str
    lock_type: ResourceLockType
    owner_agent: str
    acquired_at: datetime
    expires_at: Optional[datetime] = None
    description: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentCapability:
    """Agent capability definition."""
    agent_name: str
    task_types: List[K8sTaskType]
    specializations: List[str]
    performance_metrics: Dict[str, float] = field(default_factory=dict)
    current_load: float = 0.0
    max_concurrent_tasks: int = 5
    availability_score: float = 1.0
    quality_score: float = 1.0


@dataclass
class OrchestrationTask:
    """Task for orchestration execution."""
    task_id: str
    query: str
    task_type: K8sTaskType
    priority: str = "medium"
    assigned_agents: List[str] = field(default_factory=list)
    required_capabilities: List[str] = field(default_factory=list)
    resource_requirements: List[str] = field(default_factory=list)
    collaboration_mode: CollaborationMode = CollaborationMode.INDEPENDENT
    strategy: OrchestrationStrategy = OrchestrationStrategy.SINGLE_AGENT
    context: Dict[str, Any] = field(default_factory=dict)
    
    # Execution tracking
    start_time: Optional[datetime] = None
    completion_time: Optional[datetime] = None
    status: str = "pending"
    results: List[Dict[str, Any]] = field(default_factory=list)
    
    # Collaboration data
    consensus_threshold: float = 0.7
    quality_threshold: float = 0.8
    timeout_minutes: int = 30


@dataclass
class CollaborationResult:
    """Result of collaborative agent execution."""
    task_id: str
    participating_agents: List[str]
    collaboration_mode: CollaborationMode
    individual_results: Dict[str, Any] = field(default_factory=dict)
    consensus_result: Optional[Dict[str, Any]] = None
    quality_scores: Dict[str, float] = field(default_factory=dict)
    consensus_achieved: bool = False
    consensus_score: float = 0.0
    execution_time_ms: float = 0.0
    conflict_resolution_applied: bool = False


class OrchestrationPattern(ABC):
    """Base class for orchestration patterns."""
    
    def __init__(self, name: str):
        self.name = name
        self.logger = logging.getLogger(f"orchestration.{name}")
    
    @abstractmethod
    async def execute(
        self,
        task: OrchestrationTask,
        agents: Dict[str, Any],
        cluster_state: ClusterState
    ) -> CollaborationResult:
        """Execute orchestration pattern."""
        pass
    
    @abstractmethod
    def can_handle(self, task: OrchestrationTask) -> bool:
        """Check if pattern can handle the task."""
        pass


class SingleAgentPattern(OrchestrationPattern):
    """Single agent execution pattern."""
    
    def __init__(self):
        super().__init__("SingleAgent")
    
    async def execute(
        self,
        task: OrchestrationTask,
        agents: Dict[str, Any],
        cluster_state: ClusterState
    ) -> CollaborationResult:
        """Execute task with single best-suited agent."""
        start_time = datetime.now()
        
        # Select best agent for the task
        best_agent_name = self._select_best_agent(task, agents)
        if not best_agent_name:
            raise Exception("No suitable agent found for task")
        
        best_agent = agents[best_agent_name]
        
        self.logger.info(f"Executing task {task.task_id} with single agent: {best_agent_name}")
        
        try:
            # Execute with PEE cycle
            pee_result = await best_agent.pee_cycle_manager.execute_pee_cycle(
                query=task.query,
                context=task.context,
                emergency=task.priority == "high"
            )
            
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            
            return CollaborationResult(
                task_id=task.task_id,
                participating_agents=[best_agent_name],
                collaboration_mode=CollaborationMode.INDEPENDENT,
                individual_results={best_agent_name: {
                    "success": pee_result.success,
                    "plan": pee_result.plan.to_dict() if pee_result.plan else None,
                    "execution_results": pee_result.execution_results,
                    "duration_ms": pee_result.total_duration_ms
                }},
                consensus_result={
                    "agent": best_agent_name,
                    "success": pee_result.success,
                    "plan": pee_result.plan.to_dict() if pee_result.plan else None
                },
                quality_scores={best_agent_name: 1.0 if pee_result.success else 0.0},
                consensus_achieved=True,
                consensus_score=1.0,
                execution_time_ms=execution_time
            )
            
        except Exception as e:
            self.logger.error(f"Single agent execution failed: {str(e)}")
            raise
    
    def can_handle(self, task: OrchestrationTask) -> bool:
        """Check if single agent pattern can handle task."""
        return task.strategy == OrchestrationStrategy.SINGLE_AGENT
    
    def _select_best_agent(self, task: OrchestrationTask, agents: Dict[str, Any]) -> Optional[str]:
        """Select best agent for the task."""
        best_agent = None
        best_score = 0.0
        
        for agent_name, agent in agents.items():
            if hasattr(agent, 'capabilities') and task.task_type in agent.capabilities:
                # Calculate agent suitability score
                load_factor = 1.0 - (getattr(agent, 'current_load', 0.0) / 100.0)
                quality_factor = getattr(agent, 'quality_score', 1.0)
                availability_factor = getattr(agent, 'availability_score', 1.0)
                
                score = load_factor * quality_factor * availability_factor
                
                if score > best_score:
                    best_score = score
                    best_agent = agent_name
        
        return best_agent


class SequentialPattern(OrchestrationPattern):
    """Sequential agent execution pattern with dependency management."""
    
    def __init__(self):
        super().__init__("Sequential")
    
    async def execute(
        self,
        task: OrchestrationTask,
        agents: Dict[str, Any],
        cluster_state: ClusterState
    ) -> CollaborationResult:
        """Execute task with agents in sequence."""
        start_time = datetime.now()
        
        if not task.assigned_agents:
            raise Exception("No agents assigned for sequential execution")
        
        self.logger.info(f"Executing task {task.task_id} sequentially with agents: {task.assigned_agents}")
        
        individual_results = {}
        context = task.context.copy()
        
        for agent_name in task.assigned_agents:
            if agent_name not in agents:
                continue
            
            agent = agents[agent_name]
            
            try:
                # Execute with accumulated context from previous agents
                pee_result = await agent.pee_cycle_manager.execute_pee_cycle(
                    query=task.query,
                    context=context,
                    emergency=task.priority == "high"
                )
                
                individual_results[agent_name] = {
                    "success": pee_result.success,
                    "plan": pee_result.plan.to_dict() if pee_result.plan else None,
                    "execution_results": pee_result.execution_results,
                    "duration_ms": pee_result.total_duration_ms
                }
                
                # Update context with results for next agent
                if pee_result.success and pee_result.execution_results:
                    context[f"{agent_name}_results"] = pee_result.execution_results
                    if pee_result.plan:
                        context[f"{agent_name}_plan"] = pee_result.plan.to_dict()
                
            except Exception as e:
                self.logger.error(f"Sequential execution failed at agent {agent_name}: {str(e)}")
                individual_results[agent_name] = {
                    "success": False,
                    "error": str(e),
                    "duration_ms": 0
                }
                break
        
        execution_time = (datetime.now() - start_time).total_seconds() * 1000
        
        # Determine overall success
        all_successful = all(result.get("success", False) for result in individual_results.values())
        
        return CollaborationResult(
            task_id=task.task_id,
            participating_agents=list(individual_results.keys()),
            collaboration_mode=CollaborationMode.COOPERATIVE,
            individual_results=individual_results,
            consensus_result={
                "success": all_successful,
                "sequential_chain_completed": len(individual_results) == len(task.assigned_agents),
                "accumulated_context": context
            },
            quality_scores={name: 1.0 if result.get("success") else 0.0 
                          for name, result in individual_results.items()},
            consensus_achieved=all_successful,
            consensus_score=1.0 if all_successful else 0.0,
            execution_time_ms=execution_time
        )
    
    def can_handle(self, task: OrchestrationTask) -> bool:
        """Check if sequential pattern can handle task."""
        return task.strategy == OrchestrationStrategy.SEQUENTIAL and task.assigned_agents


class ParallelPattern(OrchestrationPattern):
    """Parallel agent execution pattern with result aggregation."""
    
    def __init__(self):
        super().__init__("Parallel")
    
    async def execute(
        self,
        task: OrchestrationTask,
        agents: Dict[str, Any],
        cluster_state: ClusterState
    ) -> CollaborationResult:
        """Execute task with agents in parallel."""
        start_time = datetime.now()
        
        if not task.assigned_agents:
            raise Exception("No agents assigned for parallel execution")
        
        self.logger.info(f"Executing task {task.task_id} in parallel with agents: {task.assigned_agents}")
        
        # Create parallel tasks
        async def execute_agent(agent_name: str) -> Tuple[str, Dict[str, Any]]:
            if agent_name not in agents:
                return agent_name, {"success": False, "error": "Agent not found"}
            
            agent = agents[agent_name]
            
            try:
                pee_result = await agent.pee_cycle_manager.execute_pee_cycle(
                    query=task.query,
                    context=task.context,
                    emergency=task.priority == "high"
                )
                
                return agent_name, {
                    "success": pee_result.success,
                    "plan": pee_result.plan.to_dict() if pee_result.plan else None,
                    "execution_results": pee_result.execution_results,
                    "duration_ms": pee_result.total_duration_ms
                }
                
            except Exception as e:
                return agent_name, {
                    "success": False,
                    "error": str(e),
                    "duration_ms": 0
                }
        
        # Execute all agents in parallel
        tasks = [execute_agent(agent_name) for agent_name in task.assigned_agents]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        individual_results = {}
        for result in results:
            if isinstance(result, Exception):
                continue
            agent_name, agent_result = result
            individual_results[agent_name] = agent_result
        
        execution_time = (datetime.now() - start_time).total_seconds() * 1000
        
        # Aggregate results
        successful_results = [r for r in individual_results.values() if r.get("success")]
        all_successful = len(successful_results) == len(individual_results)
        
        return CollaborationResult(
            task_id=task.task_id,
            participating_agents=list(individual_results.keys()),
            collaboration_mode=CollaborationMode.INDEPENDENT,
            individual_results=individual_results,
            consensus_result={
                "success": all_successful,
                "successful_agents": len(successful_results),
                "total_agents": len(individual_results),
                "aggregated_plans": [r.get("plan") for r in successful_results if r.get("plan")]
            },
            quality_scores={name: 1.0 if result.get("success") else 0.0 
                          for name, result in individual_results.items()},
            consensus_achieved=all_successful,
            consensus_score=len(successful_results) / len(individual_results) if individual_results else 0.0,
            execution_time_ms=execution_time
        )
    
    def can_handle(self, task: OrchestrationTask) -> bool:
        """Check if parallel pattern can handle task."""
        return task.strategy == OrchestrationStrategy.PARALLEL and task.assigned_agents


class CollaborativePattern(OrchestrationPattern):
    """Collaborative agent execution with consensus building."""
    
    def __init__(self):
        super().__init__("Collaborative")
    
    async def execute(
        self,
        task: OrchestrationTask,
        agents: Dict[str, Any],
        cluster_state: ClusterState
    ) -> CollaborationResult:
        """Execute task with collaborative consensus building."""
        start_time = datetime.now()
        
        if not task.assigned_agents:
            raise Exception("No agents assigned for collaborative execution")
        
        self.logger.info(f"Executing task {task.task_id} collaboratively with agents: {task.assigned_agents}")
        
        # Phase 1: Independent planning
        individual_plans = {}
        for agent_name in task.assigned_agents:
            if agent_name not in agents:
                continue
            
            agent = agents[agent_name]
            
            try:
                # Get plan only (don't execute yet)
                plan = await agent.create_plan(
                    query=task.query,
                    cluster_state=cluster_state,
                    context=task.context
                )
                individual_plans[agent_name] = plan
                
            except Exception as e:
                self.logger.error(f"Planning failed for agent {agent_name}: {str(e)}")
                individual_plans[agent_name] = None
        
        # Phase 2: Consensus building
        consensus_plan, consensus_score = await self._build_consensus(
            individual_plans, task.consensus_threshold
        )
        
        # Phase 3: Collaborative execution if consensus achieved
        execution_results = {}
        consensus_achieved = consensus_score >= task.consensus_threshold
        
        if consensus_achieved and consensus_plan:
            # Execute consensus plan with all agents
            for agent_name in task.assigned_agents:
                if agent_name not in agents:
                    continue
                
                agent = agents[agent_name]
                
                try:
                    # Execute the consensus plan
                    pee_result = await agent.pee_cycle_manager.execute_pee_cycle(
                        query=task.query,
                        context={**task.context, "consensus_plan": consensus_plan.to_dict()},
                        plan_type=consensus_plan.plan_type,
                        emergency=task.priority == "high"
                    )
                    
                    execution_results[agent_name] = {
                        "success": pee_result.success,
                        "execution_results": pee_result.execution_results,
                        "duration_ms": pee_result.total_duration_ms
                    }
                    
                except Exception as e:
                    execution_results[agent_name] = {
                        "success": False,
                        "error": str(e),
                        "duration_ms": 0
                    }
        
        execution_time = (datetime.now() - start_time).total_seconds() * 1000
        
        return CollaborationResult(
            task_id=task.task_id,
            participating_agents=list(individual_plans.keys()),
            collaboration_mode=CollaborationMode.CONSENSUS_BUILDING,
            individual_results={
                agent_name: {
                    "plan": plan.to_dict() if plan else None,
                    "execution_result": execution_results.get(agent_name, {})
                }
                for agent_name, plan in individual_plans.items()
            },
            consensus_result={
                "consensus_plan": consensus_plan.to_dict() if consensus_plan else None,
                "consensus_score": consensus_score,
                "execution_successful": all(r.get("success", False) for r in execution_results.values())
            } if consensus_achieved else None,
            quality_scores={name: 1.0 if execution_results.get(name, {}).get("success") else 0.5 
                          for name in individual_plans.keys()},
            consensus_achieved=consensus_achieved,
            consensus_score=consensus_score,
            execution_time_ms=execution_time
        )
    
    def can_handle(self, task: OrchestrationTask) -> bool:
        """Check if collaborative pattern can handle task."""
        return (task.strategy == OrchestrationStrategy.COLLABORATIVE or 
                task.collaboration_mode == CollaborationMode.CONSENSUS_BUILDING)
    
    async def _build_consensus(
        self, 
        individual_plans: Dict[str, Optional[K8sPlan]], 
        threshold: float
    ) -> Tuple[Optional[K8sPlan], float]:
        """Build consensus from individual plans."""
        valid_plans = {name: plan for name, plan in individual_plans.items() if plan}
        
        if not valid_plans:
            return None, 0.0
        
        if len(valid_plans) == 1:
            return list(valid_plans.values())[0], 1.0
        
        # Simple consensus: find most similar plans
        plan_similarity_scores = {}
        plans_list = list(valid_plans.values())
        
        for i, plan_a in enumerate(plans_list):
            similarity_sum = 0.0
            for j, plan_b in enumerate(plans_list):
                if i != j:
                    similarity = self._calculate_plan_similarity(plan_a, plan_b)
                    similarity_sum += similarity
            
            plan_similarity_scores[i] = similarity_sum / (len(plans_list) - 1)
        
        # Select plan with highest average similarity
        best_plan_index = max(plan_similarity_scores.keys(), 
                            key=lambda x: plan_similarity_scores[x])
        consensus_plan = plans_list[best_plan_index]
        consensus_score = plan_similarity_scores[best_plan_index]
        
        return consensus_plan, consensus_score
    
    def _calculate_plan_similarity(self, plan_a: K8sPlan, plan_b: K8sPlan) -> float:
        """Calculate similarity between two plans."""
        # Simple similarity based on plan type, steps, and target resources
        similarity = 0.0
        
        # Plan type similarity
        if plan_a.plan_type == plan_b.plan_type:
            similarity += 0.3
        
        # Steps similarity
        if plan_a.steps and plan_b.steps:
            common_commands = set(step.get("command", "") for step in plan_a.steps) & \
                           set(step.get("command", "") for step in plan_b.steps)
            total_commands = set(step.get("command", "") for step in plan_a.steps) | \
                           set(step.get("command", "") for step in plan_b.steps)
            
            if total_commands:
                similarity += 0.4 * (len(common_commands) / len(total_commands))
        
        # Target resources similarity
        common_resources = set(plan_a.target_resources or []) & set(plan_b.target_resources or [])
        total_resources = set(plan_a.target_resources or []) | set(plan_b.target_resources or [])
        
        if total_resources:
            similarity += 0.3 * (len(common_resources) / len(total_resources))
        
        return similarity


class CompetitivePattern(OrchestrationPattern):
    """Competitive agent execution pattern with best result selection."""
    
    def __init__(self):
        super().__init__("Competitive")
    
    async def execute(
        self,
        task: OrchestrationTask,
        agents: Dict[str, Any],
        cluster_state: ClusterState
    ) -> CollaborationResult:
        """Execute task competitively and select best result."""
        start_time = datetime.now()
        
        if not task.assigned_agents:
            raise Exception("No agents assigned for competitive execution")
        
        self.logger.info(f"Executing task {task.task_id} competitively with agents: {task.assigned_agents}")
        
        # Execute all agents in parallel (competitive)
        async def execute_agent_competitively(agent_name: str) -> Tuple[str, Dict[str, Any]]:
            if agent_name not in agents:
                return agent_name, {"success": False, "error": "Agent not found", "score": 0.0}
            
            agent = agents[agent_name]
            
            try:
                pee_result = await agent.pee_cycle_manager.execute_pee_cycle(
                    query=task.query,
                    context=task.context,
                    emergency=task.priority == "high"
                )
                
                # Calculate competitive score
                score = self._calculate_competitive_score(pee_result, task.quality_threshold)
                
                return agent_name, {
                    "success": pee_result.success,
                    "plan": pee_result.plan.to_dict() if pee_result.plan else None,
                    "execution_results": pee_result.execution_results,
                    "duration_ms": pee_result.total_duration_ms,
                    "competitive_score": score
                }
                
            except Exception as e:
                return agent_name, {
                    "success": False,
                    "error": str(e),
                    "duration_ms": 0,
                    "competitive_score": 0.0
                }
        
        # Execute all agents competitively
        tasks = [execute_agent_competitively(agent_name) for agent_name in task.assigned_agents]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        individual_results = {}
        for result in results:
            if isinstance(result, Exception):
                continue
            agent_name, agent_result = result
            individual_results[agent_name] = agent_result
        
        # Select winner based on competitive scores
        winner = None
        best_score = 0.0
        
        for agent_name, result in individual_results.items():
            score = result.get("competitive_score", 0.0)
            if score > best_score:
                best_score = score
                winner = agent_name
        
        execution_time = (datetime.now() - start_time).total_seconds() * 1000
        
        return CollaborationResult(
            task_id=task.task_id,
            participating_agents=list(individual_results.keys()),
            collaboration_mode=CollaborationMode.COMPETITIVE,
            individual_results=individual_results,
            consensus_result={
                "winner": winner,
                "winning_score": best_score,
                "winning_result": individual_results.get(winner, {}) if winner else None
            } if winner else None,
            quality_scores={name: result.get("competitive_score", 0.0) 
                          for name, result in individual_results.items()},
            consensus_achieved=winner is not None and best_score >= task.quality_threshold,
            consensus_score=best_score,
            execution_time_ms=execution_time
        )
    
    def can_handle(self, task: OrchestrationTask) -> bool:
        """Check if competitive pattern can handle task."""
        return (task.strategy == OrchestrationStrategy.COMPETITIVE or 
                task.collaboration_mode == CollaborationMode.COMPETITIVE)
    
    def _calculate_competitive_score(self, pee_result, quality_threshold: float) -> float:
        """Calculate competitive score for agent result."""
        score = 0.0
        
        # Success bonus
        if pee_result.success:
            score += 0.5
        
        # Speed bonus (faster is better)
        if pee_result.total_duration_ms > 0:
            # Normalize to 0-0.3 range (faster execution gets higher score)
            speed_score = max(0.0, 0.3 - (pee_result.total_duration_ms / 30000.0))  # 30s baseline
            score += speed_score
        
        # Plan quality bonus
        if pee_result.plan:
            # More comprehensive plans get higher scores
            plan_score = min(0.2, len(pee_result.plan.steps) * 0.02)
            score += plan_score
        
        return score


class ResourceAwarePattern(OrchestrationPattern):
    """Resource-aware orchestration with conflict resolution."""
    
    def __init__(self):
        super().__init__("ResourceAware")
        self.resource_locks: Dict[str, ResourceLock] = {}
    
    async def execute(
        self,
        task: OrchestrationTask,
        agents: Dict[str, Any],
        cluster_state: ClusterState
    ) -> CollaborationResult:
        """Execute task with resource awareness and conflict resolution."""
        start_time = datetime.now()
        
        # Acquire required resource locks
        acquired_locks = []
        
        try:
            for resource in task.resource_requirements:
                lock = await self._acquire_resource_lock(
                    resource, 
                    task.assigned_agents[0] if task.assigned_agents else "system",
                    ResourceLockType.EXCLUSIVE_WRITE
                )
                acquired_locks.append(lock)
            
            # Execute with acquired locks
            if task.strategy == OrchestrationStrategy.PARALLEL:
                pattern = ParallelPattern()
            elif task.strategy == OrchestrationStrategy.SEQUENTIAL:
                pattern = SequentialPattern()
            else:
                pattern = SingleAgentPattern()
            
            result = await pattern.execute(task, agents, cluster_state)
            result.conflict_resolution_applied = len(acquired_locks) > 0
            
            return result
            
        finally:
            # Release all acquired locks
            for lock in acquired_locks:
                await self._release_resource_lock(lock.resource_id)
    
    def can_handle(self, task: OrchestrationTask) -> bool:
        """Check if resource-aware pattern can handle task."""
        return (task.strategy == OrchestrationStrategy.RESOURCE_AWARE or 
                bool(task.resource_requirements))
    
    async def _acquire_resource_lock(
        self, 
        resource_id: str, 
        agent_name: str, 
        lock_type: ResourceLockType
    ) -> ResourceLock:
        """Acquire resource lock."""
        # Check for existing locks
        if resource_id in self.resource_locks:
            existing_lock = self.resource_locks[resource_id]
            if existing_lock.expires_at and existing_lock.expires_at < datetime.now():
                # Lock expired, remove it
                del self.resource_locks[resource_id]
            else:
                # Lock still active
                if lock_type == ResourceLockType.EXCLUSIVE_WRITE:
                    raise Exception(f"Resource {resource_id} is locked by {existing_lock.owner_agent}")
        
        # Create new lock
        lock = ResourceLock(
            resource_id=resource_id,
            lock_type=lock_type,
            owner_agent=agent_name,
            acquired_at=datetime.now(),
            expires_at=datetime.now() + timedelta(minutes=30),
            description=f"Orchestration lock for {resource_id}"
        )
        
        self.resource_locks[resource_id] = lock
        return lock
    
    async def _release_resource_lock(self, resource_id: str) -> None:
        """Release resource lock."""
        if resource_id in self.resource_locks:
            del self.resource_locks[resource_id]


class OrchestrationPatternFactory:
    """Factory for creating orchestration patterns."""
    
    def __init__(self):
        self.patterns: Dict[OrchestrationStrategy, OrchestrationPattern] = {
            OrchestrationStrategy.SINGLE_AGENT: SingleAgentPattern(),
            OrchestrationStrategy.SEQUENTIAL: SequentialPattern(),
            OrchestrationStrategy.PARALLEL: ParallelPattern(),
            OrchestrationStrategy.COLLABORATIVE: CollaborativePattern(),
            OrchestrationStrategy.COMPETITIVE: CompetitivePattern(),
            OrchestrationStrategy.RESOURCE_AWARE: ResourceAwarePattern()
        }
    
    def get_pattern(self, strategy: OrchestrationStrategy) -> OrchestrationPattern:
        """Get orchestration pattern for strategy."""
        return self.patterns.get(strategy)
    
    def get_suitable_pattern(self, task: OrchestrationTask) -> Optional[OrchestrationPattern]:
        """Get suitable pattern for task."""
        for pattern in self.patterns.values():
            if pattern.can_handle(task):
                return pattern
        return None


# Public interface
__all__ = [
    "OrchestrationStrategy",
    "ResourceLockType", 
    "CollaborationMode",
    "ResourceLock",
    "AgentCapability",
    "OrchestrationTask",
    "CollaborationResult",
    "OrchestrationPattern",
    "SingleAgentPattern",
    "SequentialPattern", 
    "ParallelPattern",
    "CollaborativePattern",
    "CompetitivePattern",
    "ResourceAwarePattern",
    "OrchestrationPatternFactory"
]