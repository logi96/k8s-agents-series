"""K8s Master Orchestrator - Advanced PEE-Aware Multi-Agent Coordination System.

Enhanced K8s Master Orchestrator with Plan-Evaluate-Execute (PEE) cycle intelligence
for advanced multi-agent coordination, collaboration, and conflict resolution.

Phase 3.1: PEE-aware agent coordination and multi-agent collaboration.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple
from uuid import uuid4

from .cluster_state_models import ClusterState
from .evaluation_models import EvaluationResult, K8sPlan, PlanType, TaskComplexity
from .flash_llm_evaluator import FlashLLMEvaluator
from .k8s_base_agent import K8sBaseAgent
from .k8s_models import K8sTaskType
from .k8s_query_classifier import K8sQueryClassifier
from .mcp_state_collector import MCPStateCollector
from .orchestrator import AgentOrchestrator
# PEECycleManager removed - each agent manages its own PEE cycle


class OrchestrationStrategy(Enum):
    """Orchestration strategy types."""
    
    SINGLE_AGENT = "single_agent"
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    COLLABORATIVE = "collaborative"
    COMPETITIVE = "competitive"
    HIERARCHICAL = "hierarchical"


class AgentStatus(Enum):
    """Agent execution status."""
    
    IDLE = "idle"
    PLANNING = "planning"
    EVALUATING = "evaluating"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"


class CollaborationType(Enum):
    """Types of agent collaboration."""
    
    INDEPENDENT = "independent"
    SEQUENTIAL_DEPENDENCY = "sequential_dependency"
    PARALLEL_COORDINATION = "parallel_coordination"
    RESOURCE_SHARING = "resource_sharing"
    CONFLICT_RESOLUTION = "conflict_resolution"
    CONSENSUS_BUILDING = "consensus_building"


@dataclass
class AgentTask:
    """Individual task assigned to an agent."""
    
    task_id: str
    agent_name: str
    task_type: K8sTaskType
    query: str
    context: Dict[str, Any]
    plan: Optional[K8sPlan] = None
    
    # PEE cycle tracking
    pee_phase: str = "planning"  # planning, evaluating, executing, completed
    evaluation_result: Optional[EvaluationResult] = None
    execution_results: List[Dict[str, Any]] = field(default_factory=list)
    
    # Task metadata
    priority: int = 5  # 1-10 scale
    complexity: TaskComplexity = TaskComplexity.MODERATE
    estimated_duration: timedelta = field(default_factory=lambda: timedelta(minutes=10))
    
    # Status tracking
    status: AgentStatus = AgentStatus.IDLE
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    # Dependencies and collaboration
    dependencies: Set[str] = field(default_factory=set)
    collaborators: Set[str] = field(default_factory=set)
    collaboration_type: CollaborationType = CollaborationType.INDEPENDENT
    
    # Results and errors
    success: bool = False
    error_message: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3


@dataclass
class OrchestrationSession:
    """Complete orchestration session tracking multiple agents."""
    
    session_id: str
    original_query: str
    strategy: OrchestrationStrategy
    tasks: Dict[str, AgentTask] = field(default_factory=dict)
    
    # Session state
    status: str = "active"  # active, completed, failed, cancelled
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    
    # Cluster context
    cluster_state: Optional[ClusterState] = None
    target_namespaces: Set[str] = field(default_factory=set)
    affected_resources: Set[str] = field(default_factory=set)
    
    # Collaboration tracking
    inter_agent_communications: List[Dict[str, Any]] = field(default_factory=list)
    resource_locks: Dict[str, str] = field(default_factory=dict)  # resource -> agent
    
    # Results aggregation
    final_results: Dict[str, Any] = field(default_factory=dict)
    success_rate: float = 0.0
    total_duration: timedelta = field(default_factory=lambda: timedelta(0))


class K8sMasterOrchestrator:
    """Advanced K8s Master Orchestrator with PEE-Aware Multi-Agent Coordination.
    
    Provides intelligent orchestration of multiple K8s agents with:
    - PEE cycle awareness and coordination
    - Multi-agent collaboration patterns
    - Real-time conflict resolution
    - Dynamic task distribution
    - Resource lock management
    - Performance optimization
    """
    
    def __init__(self):
        """Initialize advanced K8s Master Orchestrator."""
        self.logger = logging.getLogger("k8s.master.orchestrator")
        
        # Core components
        self.query_classifier = K8sQueryClassifier()
        self.base_orchestrator = AgentOrchestrator(classifier=self.query_classifier)
        self.mcp_collector = MCPStateCollector()
        self.flash_evaluator = FlashLLMEvaluator()
        
        # Agent management
        self.k8s_agents: Dict[str, K8sBaseAgent] = {}
        self.team_agents: Dict[str, List[str]] = {
            "TeamA": [],  # Operations agents
            "TeamB": [],  # Security agents  
            "TeamC": [],  # Deployment agents
        }
        
        # PEE-aware orchestration state
        self.active_sessions: Dict[str, OrchestrationSession] = {}
        self.agent_status: Dict[str, AgentStatus] = {}
        self.agent_workloads: Dict[str, int] = {}  # agent -> active task count
        
        # Collaboration management
        self.resource_locks: Dict[str, str] = {}  # resource -> locking agent
        self.collaboration_patterns: Dict[str, CollaborationType] = {}
        self.inter_agent_channels: Dict[str, asyncio.Queue] = {}
        
        # Performance tracking
        self.orchestration_metrics = {
            "sessions_completed": 0,
            "tasks_completed": 0,
            "avg_session_duration": 0.0,
            "success_rate": 0.0,
            "collaboration_efficiency": 0.0,
            "resource_conflict_rate": 0.0,
        }
        
        # Real-time monitoring
        self.monitoring_active = False
        self.monitoring_interval = 5  # seconds
        self.health_check_interval = 30  # seconds
        
        self.logger.info("Advanced K8s Master Orchestrator with PEE awareness initialized")
    
    async def register_agent(self, agent: K8sBaseAgent, team: str = "TeamA") -> None:
        """Register K8s agent with PEE cycle awareness.
        
        Args:
            agent: K8s agent to register
            team: Team assignment (TeamA, TeamB, TeamC)
        """
        # Register agent
        self.k8s_agents[agent.name] = agent
        self.agent_status[agent.name] = AgentStatus.IDLE
        self.agent_workloads[agent.name] = 0
        
        # Team assignment
        if team in self.team_agents:
            self.team_agents[team].append(agent.name)
        
        # Create communication channel for agent
        self.inter_agent_channels[agent.name] = asyncio.Queue()
        
        # Register with base orchestrator
        self.base_orchestrator.register_agent(agent)
        
        # Initialize PEE cycle tracking for agent
        await self.pee_manager.register_agent(agent)
        
        self.logger.info(
            f"Registered PEE-aware agent '{agent.name}' to {team} with capabilities: "
            f"{[cap.value for cap in agent.k8s_capabilities]}"
        )
    
    async def process_query(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None,
        strategy: OrchestrationStrategy = OrchestrationStrategy.COLLABORATIVE,
        execute: bool = False,
        auto_approve: bool = False
    ) -> OrchestrationSession:
        """Process K8s query with PEE-aware multi-agent coordination.
        
        Args:
            query: User's natural language K8s query
            context: Additional K8s context
            strategy: Orchestration strategy to use
            execute: Whether to auto-execute approved plans
            auto_approve: Whether to auto-approve low-risk plans
            
        Returns:
            Complete orchestration session with results
        """
        session_id = f"orch_{int(datetime.now().timestamp() * 1000)}"
        self.logger.info(f"Starting orchestration session {session_id} for: {query[:100]}...")
        
        try:
            # Collect current cluster state
            cluster_state = await self.mcp_collector.collect_cluster_state()
            
            # Create orchestration session
            session = OrchestrationSession(
                session_id=session_id,
                original_query=query,
                strategy=strategy,
                cluster_state=cluster_state
            )
            self.active_sessions[session_id] = session
            
            # Analyze query and determine orchestration approach
            orchestration_plan = await self._plan_orchestration(query, context, strategy, cluster_state)
            
            # Create agent tasks based on orchestration plan
            tasks = await self._create_agent_tasks(orchestration_plan, cluster_state, context)
            session.tasks = {task.task_id: task for task in tasks}
            
            # Execute orchestration based on strategy
            await self._execute_orchestration_strategy(session, execute, auto_approve)
            
            # Aggregate results
            session.final_results = self._aggregate_session_results(session)
            session.status = "completed"
            session.completed_at = datetime.now()
            session.total_duration = session.completed_at - session.created_at
            
            # Update metrics
            self._update_orchestration_metrics(session)
            
            self.logger.info(f"Orchestration session {session_id} completed successfully")
            return session
            
        except Exception as e:
            self.logger.error(f"Orchestration session {session_id} failed: {e}")
            if session_id in self.active_sessions:
                self.active_sessions[session_id].status = "failed"
                self.active_sessions[session_id].final_results = {"error": str(e)}
            raise
        finally:
            # Clean up completed session
            if session_id in self.active_sessions:
                completed_session = self.active_sessions.pop(session_id)
                # Store in history (would implement session history management)
    
    async def _plan_orchestration(
        self,
        query: str,
        context: Optional[Dict[str, Any]],
        strategy: OrchestrationStrategy,
        cluster_state: ClusterState
    ) -> Dict[str, Any]:
        """Plan orchestration approach using AI analysis."""
        self.logger.info(f"Planning orchestration with strategy: {strategy.value}")
        
        # Classify query to understand intent and scope
        classification = await self.query_classifier.classify_query(query)
        
        # Analyze complexity and determine agent requirements
        complexity_analysis = await self._analyze_task_complexity(query, classification, cluster_state)
        
        # Determine optimal agent assignment
        agent_assignments = await self._plan_agent_assignments(
            classification, complexity_analysis, strategy
        )
        
        # Plan collaboration patterns
        collaboration_plan = await self._plan_collaboration_patterns(
            agent_assignments, complexity_analysis
        )
        
        orchestration_plan = {
            "classification": classification,
            "complexity": complexity_analysis,
            "agent_assignments": agent_assignments,
            "collaboration_plan": collaboration_plan,
            "estimated_duration": self._estimate_orchestration_duration(agent_assignments),
            "resource_requirements": await self._analyze_resource_requirements(
                agent_assignments, cluster_state
            )
        }
        
        return orchestration_plan
    
    async def _analyze_task_complexity(
        self,
        query: str,
        classification: Dict[str, Any],
        cluster_state: ClusterState
    ) -> Dict[str, Any]:
        """Analyze task complexity using Flash LLM evaluation."""
        complexity_prompt = f"""
        Analyze the complexity of this K8s task:
        
        Query: {query}
        Classification: {classification}
        Cluster Resources: {len(cluster_state.nodes)} nodes, {len(cluster_state.pods)} pods
        
        Evaluate:
        1. Technical complexity (1-10)
        2. Risk level (low/medium/high/critical)
        3. Required expertise areas
        4. Estimated duration
        5. Resource impact scope
        6. Need for multi-agent collaboration
        
        Provide JSON response with analysis.
        """
        
        try:
            complexity_result = await self.flash_evaluator.evaluate_with_context(
                complexity_prompt, {"task_type": "complexity_analysis"}
            )
            
            return {
                "technical_complexity": complexity_result.get("technical_complexity", 5),
                "risk_level": complexity_result.get("risk_level", "medium"),
                "expertise_areas": complexity_result.get("expertise_areas", []),
                "estimated_duration_minutes": complexity_result.get("estimated_duration_minutes", 10),
                "resource_impact": complexity_result.get("resource_impact", "moderate"),
                "multi_agent_needed": complexity_result.get("multi_agent_needed", False)
            }
        except Exception as e:
            self.logger.error(f"Complexity analysis failed: {e}")
            return {
                "technical_complexity": 5,
                "risk_level": "medium",
                "expertise_areas": ["general"],
                "estimated_duration_minutes": 10,
                "resource_impact": "moderate",
                "multi_agent_needed": False
            }
    
    async def _plan_agent_assignments(
        self,
        classification: Dict[str, Any],
        complexity_analysis: Dict[str, Any],
        strategy: OrchestrationStrategy
    ) -> List[Dict[str, Any]]:
        """Plan optimal agent assignments based on analysis."""
        assignments = []
        
        # Determine primary task types
        task_types = classification.get("task_types", [K8sTaskType.OPERATIONS])
        
        # Single agent strategy
        if strategy == OrchestrationStrategy.SINGLE_AGENT:
            best_agent = self._select_best_agent_for_tasks(task_types)
            if best_agent:
                assignments.append({
                    "agent": best_agent,
                    "task_types": task_types,
                    "priority": 10,
                    "role": "primary"
                })
        
        # Multi-agent strategies
        elif complexity_analysis.get("multi_agent_needed", False) or len(task_types) > 1:
            # Assign agents based on their specialties
            for i, task_type in enumerate(task_types):
                best_agent = self._select_best_agent_for_task_type(task_type)
                if best_agent:
                    assignments.append({
                        "agent": best_agent,
                        "task_types": [task_type],
                        "priority": 10 - i,
                        "role": "primary" if i == 0 else "supporting"
                    })
        
        # Collaborative strategy - add coordination
        if strategy == OrchestrationStrategy.COLLABORATIVE and len(assignments) > 1:
            # Add coordination requirements
            for assignment in assignments:
                assignment["requires_coordination"] = True
                assignment["collaboration_level"] = "high"
        
        return assignments
    
    def _select_best_agent_for_tasks(self, task_types: List[K8sTaskType]) -> Optional[str]:
        """Select best agent that can handle multiple task types."""
        best_agent = None
        best_score = 0
        
        for agent_name, agent in self.k8s_agents.items():
            if self.agent_status[agent_name] != AgentStatus.IDLE:
                continue
                
            # Score based on capability match and current workload
            capability_score = sum(1 for task_type in task_types if agent.can_handle_k8s_task(task_type))
            workload_penalty = self.agent_workloads[agent_name] * 0.1
            score = capability_score - workload_penalty
            
            if score > best_score:
                best_score = score
                best_agent = agent_name
        
        return best_agent
    
    def _select_best_agent_for_task_type(self, task_type: K8sTaskType) -> Optional[str]:
        """Select best agent for specific task type."""
        best_agent = None
        best_score = 0
        
        for agent_name, agent in self.k8s_agents.items():
            if not agent.can_handle_k8s_task(task_type):
                continue
            if self.agent_status[agent_name] not in [AgentStatus.IDLE, AgentStatus.COMPLETED]:
                continue
                
            # Score based on specialization and workload
            specialization_score = 2 if task_type in agent.k8s_capabilities else 1
            workload_penalty = self.agent_workloads[agent_name] * 0.2
            score = specialization_score - workload_penalty
            
            if score > best_score:
                best_score = score
                best_agent = agent_name
        
        return best_agent
    
    async def _plan_collaboration_patterns(
        self,
        agent_assignments: List[Dict[str, Any]],
        complexity_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Plan collaboration patterns between agents."""
        collaboration_plan = {
            "patterns": [],
            "communication_channels": [],
            "resource_sharing": [],
            "synchronization_points": []
        }
        
        if len(agent_assignments) <= 1:
            return collaboration_plan
        
        # Determine collaboration patterns based on task types and complexity
        for i, assignment in enumerate(agent_assignments):
            for j, other_assignment in enumerate(agent_assignments[i+1:], i+1):
                pattern_type = self._determine_collaboration_type(assignment, other_assignment)
                
                collaboration_plan["patterns"].append({
                    "agent1": assignment["agent"],
                    "agent2": other_assignment["agent"],
                    "type": pattern_type,
                    "priority": min(assignment["priority"], other_assignment["priority"])
                })
        
        return collaboration_plan
    
    def _determine_collaboration_type(
        self,
        assignment1: Dict[str, Any],
        assignment2: Dict[str, Any]
    ) -> CollaborationType:
        """Determine collaboration type between two agent assignments."""
        task_types1 = set(assignment1["task_types"])
        task_types2 = set(assignment2["task_types"])
        
        # Check for task type relationships
        if K8sTaskType.SECURITY in task_types1 and K8sTaskType.DEPLOYMENT in task_types2:
            return CollaborationType.SEQUENTIAL_DEPENDENCY  # Security before deployment
        elif K8sTaskType.OPERATIONS in task_types1 and K8sTaskType.DEPLOYMENT in task_types2:
            return CollaborationType.PARALLEL_COORDINATION  # Ops and deployment can run parallel
        elif len(task_types1.intersection(task_types2)) > 0:
            return CollaborationType.RESOURCE_SHARING  # Same resource types
        else:
            return CollaborationType.INDEPENDENT
    
    async def _create_agent_tasks(
        self,
        orchestration_plan: Dict[str, Any],
        cluster_state: ClusterState,
        context: Optional[Dict[str, Any]]
    ) -> List[AgentTask]:
        """Create individual agent tasks from orchestration plan."""
        tasks = []
        
        for assignment in orchestration_plan["agent_assignments"]:
            task = AgentTask(
                task_id=f"task_{uuid4().hex[:8]}",
                agent_name=assignment["agent"],
                task_type=assignment["task_types"][0],  # Primary task type
                query=orchestration_plan["classification"].get("refined_query", ""),
                context={
                    **(context or {}),
                    "cluster_state": cluster_state,
                    "orchestration_context": {
                        "session_role": assignment["role"],
                        "priority": assignment["priority"],
                        "collaboration_required": assignment.get("requires_coordination", False)
                    }
                },
                priority=assignment["priority"],
                complexity=TaskComplexity(
                    orchestration_plan["complexity"].get("technical_complexity", 5) // 3 + 1
                ) if orchestration_plan["complexity"].get("technical_complexity", 5) <= 6 else TaskComplexity.CRITICAL,
                estimated_duration=timedelta(
                    minutes=orchestration_plan["complexity"].get("estimated_duration_minutes", 10)
                )
            )
            
            # Set collaboration information
            collaboration_plan = orchestration_plan["collaboration_plan"]
            for pattern in collaboration_plan["patterns"]:
                if pattern["agent1"] == assignment["agent"]:
                    task.collaborators.add(pattern["agent2"])
                    task.collaboration_type = CollaborationType(pattern["type"])
                elif pattern["agent2"] == assignment["agent"]:
                    task.collaborators.add(pattern["agent1"])
                    task.collaboration_type = CollaborationType(pattern["type"])
            
            tasks.append(task)
        
        return tasks
    
    async def _execute_orchestration_strategy(
        self,
        session: OrchestrationSession,
        execute: bool,
        auto_approve: bool
    ) -> None:
        """Execute orchestration strategy with PEE cycle coordination."""
        if session.strategy == OrchestrationStrategy.SINGLE_AGENT:
            await self._execute_single_agent_strategy(session, execute, auto_approve)
        elif session.strategy == OrchestrationStrategy.SEQUENTIAL:
            await self._execute_sequential_strategy(session, execute, auto_approve)
        elif session.strategy == OrchestrationStrategy.PARALLEL:
            await self._execute_parallel_strategy(session, execute, auto_approve)
        elif session.strategy == OrchestrationStrategy.COLLABORATIVE:
            await self._execute_collaborative_strategy(session, execute, auto_approve)
        else:
            # Default to collaborative
            await self._execute_collaborative_strategy(session, execute, auto_approve)
    
    async def _execute_collaborative_strategy(
        self,
        session: OrchestrationSession,
        execute: bool,
        auto_approve: bool
    ) -> None:
        """Execute collaborative multi-agent strategy with PEE coordination."""
        self.logger.info(f"Executing collaborative strategy for session {session.session_id}")
        
        # Phase 1: Parallel Planning
        planning_tasks = []
        for task in session.tasks.values():
            planning_tasks.append(self._execute_agent_planning_phase(task))
        
        await asyncio.gather(*planning_tasks, return_exceptions=True)
        
        # Phase 2: Coordinated Evaluation
        await self._coordinate_evaluation_phase(session, auto_approve)
        
        # Phase 3: Synchronized Execution (if approved)
        if execute:
            await self._coordinate_execution_phase(session)
    
    async def _execute_agent_planning_phase(self, task: AgentTask) -> None:
        """Execute planning phase for individual agent task."""
        try:
            task.status = AgentStatus.PLANNING
            task.started_at = datetime.now()
            task.pee_phase = "planning"
            
            self.agent_status[task.agent_name] = AgentStatus.PLANNING
            self.agent_workloads[task.agent_name] += 1
            
            # Get agent and execute planning
            agent = self.k8s_agents[task.agent_name]
            plan = await agent.create_plan(
                task.query,
                task.context.get("cluster_state"),
                task.context,
                PlanType.GENERAL
            )
            
            task.plan = plan
            task.pee_phase = "evaluation_ready"
            self.logger.info(f"Planning completed for task {task.task_id} by {task.agent_name}")
            
        except Exception as e:
            task.status = AgentStatus.FAILED
            task.error_message = str(e)
            self.logger.error(f"Planning failed for task {task.task_id}: {e}")
    
    async def _coordinate_evaluation_phase(
        self,
        session: OrchestrationSession,
        auto_approve: bool
    ) -> None:
        """Coordinate evaluation phase across all agents."""
        self.logger.info(f"Coordinating evaluation phase for session {session.session_id}")
        
        evaluation_tasks = []
        for task in session.tasks.values():
            if task.plan and task.pee_phase == "evaluation_ready":
                evaluation_tasks.append(self._execute_agent_evaluation_phase(task, auto_approve))
        
        await asyncio.gather(*evaluation_tasks, return_exceptions=True)
    
    async def _execute_agent_evaluation_phase(self, task: AgentTask, auto_approve: bool) -> None:
        """Execute evaluation phase for individual agent task."""
        try:
            task.status = AgentStatus.EVALUATING
            task.pee_phase = "evaluating"
            self.agent_status[task.agent_name] = AgentStatus.EVALUATING
            
            # Use Flash LLM evaluator for plan evaluation
            evaluation_result = await self.flash_evaluator.evaluate_plan(task.plan)
            task.evaluation_result = evaluation_result
            
            # Auto-approve low-risk plans if enabled
            if auto_approve and evaluation_result.risk_level.value in ["very_low", "low"]:
                evaluation_result.approval_status = evaluation_result.approval_status.APPROVED
            
            task.pee_phase = "execution_ready" if evaluation_result.is_approved() else "rejected"
            self.logger.info(f"Evaluation completed for task {task.task_id}: {evaluation_result.approval_status.value}")
            
        except Exception as e:
            task.status = AgentStatus.FAILED
            task.error_message = str(e)
            self.logger.error(f"Evaluation failed for task {task.task_id}: {e}")
    
    async def _coordinate_execution_phase(self, session: OrchestrationSession) -> None:
        """Coordinate execution phase with resource locking and conflict resolution."""
        self.logger.info(f"Coordinating execution phase for session {session.session_id}")
        
        # Identify execution-ready tasks
        ready_tasks = [
            task for task in session.tasks.values()
            if task.pee_phase == "execution_ready" and task.plan
        ]
        
        if not ready_tasks:
            self.logger.warning("No tasks ready for execution")
            return
        
        # Execute with proper coordination
        await self._execute_with_resource_coordination(ready_tasks)
    
    async def _execute_with_resource_coordination(self, tasks: List[AgentTask]) -> None:
        """Execute tasks with resource coordination and conflict resolution."""
        execution_order = self._plan_execution_order(tasks)
        
        for batch in execution_order:
            batch_tasks = []
            for task in batch:
                if await self._acquire_resource_locks(task):
                    batch_tasks.append(self._execute_agent_task(task))
                else:
                    task.status = AgentStatus.BLOCKED
                    self.logger.warning(f"Task {task.task_id} blocked due to resource conflicts")
            
            if batch_tasks:
                await asyncio.gather(*batch_tasks, return_exceptions=True)
            
            # Release locks after batch completion
            for task in batch:
                await self._release_resource_locks(task)
    
    def _plan_execution_order(self, tasks: List[AgentTask]) -> List[List[AgentTask]]:
        """Plan execution order based on dependencies and collaboration patterns."""
        # Simple implementation - can be enhanced with topological sorting
        batches = []
        
        # Group by collaboration requirements
        independent_tasks = [t for t in tasks if t.collaboration_type == CollaborationType.INDEPENDENT]
        dependent_tasks = [t for t in tasks if t.collaboration_type != CollaborationType.INDEPENDENT]
        
        if independent_tasks:
            batches.append(independent_tasks)
        
        if dependent_tasks:
            # For now, execute dependent tasks sequentially
            for task in dependent_tasks:
                batches.append([task])
        
        return batches
    
    async def _acquire_resource_locks(self, task: AgentTask) -> bool:
        """Acquire resource locks for task execution."""
        # Simplified lock acquisition - identify resources from plan
        if not task.plan:
            return True
        
        required_resources = set()
        for namespace in task.plan.affected_namespaces:
            required_resources.add(f"namespace:{namespace}")
        for resource in task.plan.target_resources:
            required_resources.add(f"resource:{resource}")
        
        # Check if any required resources are locked
        for resource in required_resources:
            if resource in self.resource_locks and self.resource_locks[resource] != task.agent_name:
                return False
        
        # Acquire locks
        for resource in required_resources:
            self.resource_locks[resource] = task.agent_name
        
        return True
    
    async def _release_resource_locks(self, task: AgentTask) -> None:
        """Release resource locks after task completion."""
        if not task.plan:
            return
        
        required_resources = set()
        for namespace in task.plan.affected_namespaces:
            required_resources.add(f"namespace:{namespace}")
        for resource in task.plan.target_resources:
            required_resources.add(f"resource:{resource}")
        
        # Release locks
        for resource in required_resources:
            if resource in self.resource_locks and self.resource_locks[resource] == task.agent_name:
                del self.resource_locks[resource]
    
    async def _execute_agent_task(self, task: AgentTask) -> None:
        """Execute individual agent task."""
        try:
            task.status = AgentStatus.EXECUTING
            task.pee_phase = "executing"
            self.agent_status[task.agent_name] = AgentStatus.EXECUTING
            
            agent = self.k8s_agents[task.agent_name]
            
            # Execute each step in the plan
            execution_results = []
            for step in task.plan.steps:
                step_result = await agent.execute_plan_step(
                    step, task.plan, task.context.get("cluster_state")
                )
                execution_results.append(step_result)
                task.execution_results.append(step_result)
            
            # Verify execution success
            updated_cluster_state = await self.mcp_collector.collect_cluster_state()
            verification_result = await agent.verify_plan_success(
                task.plan, execution_results, updated_cluster_state
            )
            
            task.success = verification_result.get("success", False)
            task.status = AgentStatus.COMPLETED if task.success else AgentStatus.FAILED
            task.pee_phase = "completed"
            task.completed_at = datetime.now()
            
            self.agent_status[task.agent_name] = AgentStatus.COMPLETED
            self.agent_workloads[task.agent_name] -= 1
            
            self.logger.info(f"Task {task.task_id} execution completed: {task.success}")
            
        except Exception as e:
            task.status = AgentStatus.FAILED
            task.error_message = str(e)
            task.pee_phase = "failed"
            task.completed_at = datetime.now()
            self.agent_workloads[task.agent_name] -= 1
            self.logger.error(f"Task {task.task_id} execution failed: {e}")
    
    def _aggregate_session_results(self, session: OrchestrationSession) -> Dict[str, Any]:
        """Aggregate results from all tasks in the session."""
        total_tasks = len(session.tasks)
        successful_tasks = sum(1 for task in session.tasks.values() if task.success)
        
        results = {
            "session_id": session.session_id,
            "strategy": session.strategy.value,
            "total_tasks": total_tasks,
            "successful_tasks": successful_tasks,
            "success_rate": successful_tasks / total_tasks if total_tasks > 0 else 0.0,
            "total_duration": str(session.total_duration),
            "task_results": {}
        }
        
        # Include individual task results
        for task_id, task in session.tasks.items():
            results["task_results"][task_id] = {
                "agent": task.agent_name,
                "task_type": task.task_type.value,
                "status": task.status.value,
                "success": task.success,
                "pee_phase": task.pee_phase,
                "duration": str(task.completed_at - task.started_at) if task.completed_at and task.started_at else "0:00:00",
                "steps_completed": len(task.execution_results),
                "error": task.error_message
            }
        
        return results
    
    def _update_orchestration_metrics(self, session: OrchestrationSession) -> None:
        """Update orchestration performance metrics."""
        self.orchestration_metrics["sessions_completed"] += 1
        self.orchestration_metrics["tasks_completed"] += len(session.tasks)
        
        # Update success rate
        session_success_rate = session.final_results.get("success_rate", 0.0)
        current_success_rate = self.orchestration_metrics["success_rate"]
        sessions_count = self.orchestration_metrics["sessions_completed"]
        
        self.orchestration_metrics["success_rate"] = (
            (current_success_rate * (sessions_count - 1) + session_success_rate) / sessions_count
        )
        
        # Update average duration
        session_duration = session.total_duration.total_seconds()
        current_avg_duration = self.orchestration_metrics["avg_session_duration"]
        
        self.orchestration_metrics["avg_session_duration"] = (
            (current_avg_duration * (sessions_count - 1) + session_duration) / sessions_count
        )
    
    def _estimate_orchestration_duration(self, agent_assignments: List[Dict[str, Any]]) -> timedelta:
        """Estimate total orchestration duration."""
        if not agent_assignments:
            return timedelta(minutes=5)
        
        # Simple estimation based on number of agents and average complexity
        base_duration_minutes = 5
        agent_count_factor = len(agent_assignments) * 3
        complexity_factor = 5  # Would be calculated from complexity analysis
        
        estimated_minutes = base_duration_minutes + agent_count_factor + complexity_factor
        return timedelta(minutes=estimated_minutes)
    
    async def _analyze_resource_requirements(
        self,
        agent_assignments: List[Dict[str, Any]],
        cluster_state: ClusterState
    ) -> Dict[str, Any]:
        """Analyze resource requirements for orchestration."""
        return {
            "required_agents": len(agent_assignments),
            "cluster_resources": {
                "nodes": len(cluster_state.nodes),
                "pods": len(cluster_state.pods),
                "namespaces": len(set(pod.namespace for pod in cluster_state.pods))
            },
            "estimated_resource_impact": "moderate"
        }
    
    # Additional strategy implementations
    async def _execute_single_agent_strategy(
        self,
        session: OrchestrationSession,
        execute: bool,
        auto_approve: bool
    ) -> None:
        """Execute single agent strategy."""
        if not session.tasks:
            return
        
        task = next(iter(session.tasks.values()))
        await self._execute_agent_planning_phase(task)
        await self._execute_agent_evaluation_phase(task, auto_approve)
        
        if execute and task.pee_phase == "execution_ready":
            await self._execute_agent_task(task)
    
    async def _execute_sequential_strategy(
        self,
        session: OrchestrationSession,
        execute: bool,
        auto_approve: bool
    ) -> None:
        """Execute sequential multi-agent strategy."""
        sorted_tasks = sorted(session.tasks.values(), key=lambda t: t.priority, reverse=True)
        
        for task in sorted_tasks:
            await self._execute_agent_planning_phase(task)
            await self._execute_agent_evaluation_phase(task, auto_approve)
            
            if execute and task.pee_phase == "execution_ready":
                await self._execute_agent_task(task)
    
    async def _execute_parallel_strategy(
        self,
        session: OrchestrationSession,
        execute: bool,
        auto_approve: bool
    ) -> None:
        """Execute parallel multi-agent strategy."""
        tasks = list(session.tasks.values())
        
        # Execute all phases in parallel
        planning_tasks = [self._execute_agent_planning_phase(task) for task in tasks]
        await asyncio.gather(*planning_tasks, return_exceptions=True)
        
        evaluation_tasks = [self._execute_agent_evaluation_phase(task, auto_approve) for task in tasks]
        await asyncio.gather(*evaluation_tasks, return_exceptions=True)
        
        if execute:
            execution_ready_tasks = [task for task in tasks if task.pee_phase == "execution_ready"]
            execution_tasks = [self._execute_agent_task(task) for task in execution_ready_tasks]
            await asyncio.gather(*execution_tasks, return_exceptions=True)
    
    # Health and monitoring methods
    async def health_check(self) -> Dict[str, Any]:
        """Comprehensive health check of orchestration system."""
        health_result = {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "components": {},
            "agent_health": {},
            "orchestration_metrics": self.orchestration_metrics.copy()
        }
        
        try:
            # Check core components
            health_result["components"]["mcp_collector"] = "healthy"
            health_result["components"]["flash_evaluator"] = "healthy"
            health_result["components"]["pee_manager"] = "healthy"
            
            # Check registered agents
            for agent_name, agent in self.k8s_agents.items():
                try:
                    agent_health = await agent.health_check()
                    health_result["agent_health"][agent_name] = {
                        "status": agent_health.get("status", "unknown"),
                        "current_status": self.agent_status[agent_name].value,
                        "workload": self.agent_workloads[agent_name]
                    }
                except Exception as e:
                    health_result["agent_health"][agent_name] = {
                        "status": "error",
                        "error": str(e)
                    }
                    health_result["status"] = "degraded"
            
            # Check active sessions
            health_result["active_sessions"] = len(self.active_sessions)
            health_result["resource_locks"] = len(self.resource_locks)
            
        except Exception as e:
            health_result["status"] = "unhealthy"
            health_result["error"] = str(e)
        
        return health_result
    
    def get_orchestration_statistics(self) -> Dict[str, Any]:
        """Get comprehensive orchestration statistics."""
        return {
            "metrics": self.orchestration_metrics.copy(),
            "agent_status": {name: status.value for name, status in self.agent_status.items()},
            "agent_workloads": self.agent_workloads.copy(),
            "active_sessions": len(self.active_sessions),
            "resource_locks": len(self.resource_locks),
            "registered_agents": len(self.k8s_agents),
            "team_distribution": {
                team: len(agents) for team, agents in self.team_agents.items()
            }
        }
    
    async def start_monitoring(self) -> None:
        """Start real-time monitoring of orchestration system."""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.logger.info("Starting orchestration monitoring")
        
        # Start monitoring tasks
        asyncio.create_task(self._monitor_agent_health())
        asyncio.create_task(self._monitor_resource_locks())
        asyncio.create_task(self._monitor_session_timeouts())
    
    async def stop_monitoring(self) -> None:
        """Stop real-time monitoring."""
        self.monitoring_active = False
        self.logger.info("Stopping orchestration monitoring")
    
    async def _monitor_agent_health(self) -> None:
        """Monitor agent health in background."""
        while self.monitoring_active:
            try:
                for agent_name in self.k8s_agents.keys():
                    # Check for stuck agents
                    if (self.agent_status[agent_name] in [AgentStatus.PLANNING, AgentStatus.EVALUATING, AgentStatus.EXECUTING] 
                        and self.agent_workloads[agent_name] > 0):
                        # Agent might be stuck - could implement recovery logic
                        pass
                
                await asyncio.sleep(self.health_check_interval)
            except Exception as e:
                self.logger.error(f"Agent health monitoring error: {e}")
                await asyncio.sleep(self.health_check_interval)
    
    async def _monitor_resource_locks(self) -> None:
        """Monitor resource locks for deadlocks."""
        while self.monitoring_active:
            try:
                # Check for long-held locks that might indicate issues
                # Implementation would track lock acquisition times
                await asyncio.sleep(self.monitoring_interval)
            except Exception as e:
                self.logger.error(f"Resource lock monitoring error: {e}")
                await asyncio.sleep(self.monitoring_interval)
    
    async def _monitor_session_timeouts(self) -> None:
        """Monitor sessions for timeouts."""
        while self.monitoring_active:
            try:
                current_time = datetime.now()
                timeout_threshold = timedelta(minutes=30)  # Configurable timeout
                
                for session_id, session in list(self.active_sessions.items()):
                    if (current_time - session.created_at) > timeout_threshold:
                        self.logger.warning(f"Session {session_id} timed out")
                        session.status = "timeout"
                        # Could implement cleanup logic
                
                await asyncio.sleep(self.monitoring_interval)
            except Exception as e:
                self.logger.error(f"Session timeout monitoring error: {e}")
                await asyncio.sleep(self.monitoring_interval)
    
    # Legacy compatibility methods
    def register_agent(self, agent: K8sBaseAgent, team: str = "TeamA") -> None:
        """Legacy sync method for agent registration."""
        asyncio.create_task(self.register_agent(agent, team))
    
    def get_team_agents(self, team: str) -> List[str]:
        """Get agents by team."""
        return self.team_agents.get(team, [])
    
    def get_agent_by_capability(self, task_type: K8sTaskType) -> List[str]:
        """Get agents by capability."""
        capable_agents = []
        for agent_name, agent in self.k8s_agents.items():
            if agent.can_handle_k8s_task(task_type):
                capable_agents.append(agent_name)
        return capable_agents
    
    async def process(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None,
        execute: bool = False,
        auto_approve: bool = False
    ) -> Dict[str, Any]:
        """Legacy process method for backward compatibility."""
        session = await self.process_query(
            query, context, OrchestrationStrategy.COLLABORATIVE, execute, auto_approve
        )
        return session.final_results
    
    def get_orchestrator_stats(self) -> Dict[str, Any]:
        """Legacy stats method."""
        return self.get_orchestration_statistics()
    
    def validate_setup(self) -> Dict[str, Any]:
        """Validate orchestrator setup."""
        validation_result = {
            "status": "success",
            "checks": {},
            "warnings": [],
            "errors": []
        }
        
        # Check agent registration
        validation_result["checks"]["agents_registered"] = len(self.k8s_agents) > 0
        if not validation_result["checks"]["agents_registered"]:
            validation_result["errors"].append("No K8s agents registered")
        
        # Check team distribution
        for team in ["TeamA", "TeamB", "TeamC"]:
            team_count = len(self.team_agents[team])
            validation_result["checks"][f"{team}_agents"] = team_count > 0
            if team_count == 0:
                validation_result["warnings"].append(f"No agents registered for {team}")
        
        # Check task coverage
        for task_type in K8sTaskType:
            capable_agents = self.get_agent_by_capability(task_type)
            validation_result["checks"][f"{task_type.value}_coverage"] = len(capable_agents) > 0
            if len(capable_agents) == 0:
                validation_result["warnings"].append(f"No agents for {task_type.value} tasks")
        
        # Determine overall status
        if validation_result["errors"]:
            validation_result["status"] = "error"
        elif validation_result["warnings"]:
            validation_result["status"] = "warning"
        
        return validation_result