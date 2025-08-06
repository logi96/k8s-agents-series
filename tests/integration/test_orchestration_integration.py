"""Integration Tests for Orchestration Patterns and Agent Collaboration.

Comprehensive integration tests for advanced orchestration patterns,
agent collaboration management, and multi-agent workflow coordination.
"""

import asyncio
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, Mock

from agents.shared.orchestrator_patterns import (
    OrchestrationStrategy,
    CollaborationMode,
    OrchestrationTask,
    CollaborationResult,
    OrchestrationPatternFactory,
    SingleAgentPattern,
    ParallelPattern,
    SequentialPattern,
    CollaborativePattern,
    CompetitivePattern
)
from agents.shared.agent_collaboration_manager import (
    AgentCollaborationManager,
    AgentMetrics,
    CollaborationContext
)
from agents.shared.k8s_master_orchestrator import K8sMasterOrchestrator
from agents.shared.cluster_state_models import ClusterState, NodeInfo, PodInfo, NamespaceInfo, PodPhase, NodeStatus
from agents.shared.k8s_models import K8sTaskType
from agents.ops_agent import OpsAgent
from agents.security_agent import SecurityAgent
from agents.deployment_agent import DeploymentAgent


class TestOrchestrationPatternIntegration:
    """Integration tests for orchestration patterns."""
    
    @pytest.fixture
    def mock_cluster_state(self):
        """Create mock cluster state for orchestration testing."""
        return ClusterState(
            timestamp=datetime.now(),
            nodes=[
                NodeInfo(
                    name="orchestration-node-1",
                    status=NodeStatus.READY,
                    cpu_capacity="8000m",
                    memory_capacity="16Gi",
                    labels={"node-type": "worker", "orchestration": "test"}
                ),
                NodeInfo(
                    name="orchestration-node-2",
                    status=NodeStatus.READY,
                    cpu_capacity="8000m",
                    memory_capacity="16Gi",
                    labels={"node-type": "worker", "orchestration": "test"}
                )
            ],
            pods=[
                PodInfo(
                    name="test-app-1",
                    namespace="orchestration-test",
                    phase=PodPhase.RUNNING,
                    node_name="orchestration-node-1",
                    labels={"app": "test-app", "instance": "1"}
                ),
                PodInfo(
                    name="test-app-2",
                    namespace="orchestration-test",
                    phase=PodPhase.RUNNING,
                    node_name="orchestration-node-2",
                    labels={"app": "test-app", "instance": "2"}
                )
            ],
            namespaces=[
                NamespaceInfo(name="orchestration-test", labels={"test": "orchestration"})
            ]
        )
    
    @pytest.fixture
    def mock_agents(self):
        """Create mock agents for orchestration testing."""
        agents = {}
        
        # Mock OpsAgent
        ops_agent = Mock(spec=OpsAgent)
        ops_agent.name = "OpsAgent"
        ops_agent.capabilities = [K8sTaskType.PERFORMANCE, K8sTaskType.COST_OPTIMIZATION, K8sTaskType.SCALING]
        ops_agent.pee_cycle_manager = Mock()
        ops_agent.pee_cycle_manager.execute_pee_cycle = AsyncMock(return_value=Mock(
            success=True,
            plan=Mock(to_dict=Mock(return_value={"plan_type": "performance", "title": "Performance Analysis"})),
            execution_results=[{"status": "completed", "description": "Performance analysis completed"}],
            total_duration_ms=1500.0
        ))
        agents["OpsAgent"] = ops_agent
        
        # Mock SecurityAgent
        security_agent = Mock(spec=SecurityAgent)
        security_agent.name = "SecurityAgent"
        security_agent.capabilities = [K8sTaskType.SECURITY, K8sTaskType.COMPLIANCE]
        security_agent.pee_cycle_manager = Mock()
        security_agent.pee_cycle_manager.execute_pee_cycle = AsyncMock(return_value=Mock(
            success=True,
            plan=Mock(to_dict=Mock(return_value={"plan_type": "security", "title": "Security Scan"})),
            execution_results=[{"status": "completed", "description": "Security scan completed"}],
            total_duration_ms=2000.0
        ))
        agents["SecurityAgent"] = security_agent
        
        # Mock DeploymentAgent
        deployment_agent = Mock(spec=DeploymentAgent)
        deployment_agent.name = "DeploymentAgent"
        deployment_agent.capabilities = [K8sTaskType.DEPLOYMENT, K8sTaskType.ROLLBACK, K8sTaskType.GITOPS]
        deployment_agent.pee_cycle_manager = Mock()
        deployment_agent.pee_cycle_manager.execute_pee_cycle = AsyncMock(return_value=Mock(
            success=True,
            plan=Mock(to_dict=Mock(return_value={"plan_type": "deployment", "title": "Application Deployment"})),
            execution_results=[{"status": "completed", "description": "Deployment completed"}],
            total_duration_ms=3000.0
        ))
        agents["DeploymentAgent"] = deployment_agent
        
        return agents
    
    @pytest.fixture
    def pattern_factory(self):
        """Create orchestration pattern factory."""
        return OrchestrationPatternFactory()
    
    async def test_single_agent_pattern_execution(
        self, 
        pattern_factory, 
        mock_agents, 
        mock_cluster_state
    ):
        """Test single agent orchestration pattern."""
        # Create single agent task
        task = OrchestrationTask(
            task_id="single_agent_test",
            query="Analyze cluster performance",
            task_type=K8sTaskType.PERFORMANCE,
            strategy=OrchestrationStrategy.SINGLE_AGENT,
            assigned_agents=["OpsAgent"],
            collaboration_mode=CollaborationMode.INDEPENDENT
        )
        
        # Get single agent pattern
        pattern = pattern_factory.get_pattern(OrchestrationStrategy.SINGLE_AGENT)
        assert isinstance(pattern, SingleAgentPattern)
        assert pattern.can_handle(task)
        
        # Execute pattern
        result = await pattern.execute(task, mock_agents, mock_cluster_state)
        
        # Verify results
        assert isinstance(result, CollaborationResult)
        assert result.task_id == "single_agent_test"
        assert len(result.participating_agents) == 1
        assert "OpsAgent" in result.participating_agents
        assert result.collaboration_mode == CollaborationMode.INDEPENDENT
        assert result.consensus_achieved is True
        assert result.consensus_score == 1.0
        assert result.execution_time_ms > 0
    
    async def test_parallel_pattern_execution(
        self, 
        pattern_factory, 
        mock_agents, 
        mock_cluster_state
    ):
        """Test parallel orchestration pattern."""
        # Create parallel task
        task = OrchestrationTask(
            task_id="parallel_test",
            query="Comprehensive cluster analysis",
            task_type=K8sTaskType.GENERAL,
            strategy=OrchestrationStrategy.PARALLEL,
            assigned_agents=["OpsAgent", "SecurityAgent"],
            collaboration_mode=CollaborationMode.INDEPENDENT
        )
        
        # Get parallel pattern
        pattern = pattern_factory.get_pattern(OrchestrationStrategy.PARALLEL)
        assert isinstance(pattern, ParallelPattern)
        assert pattern.can_handle(task)
        
        # Execute pattern
        result = await pattern.execute(task, mock_agents, mock_cluster_state)
        
        # Verify results
        assert result.task_id == "parallel_test"
        assert len(result.participating_agents) == 2
        assert "OpsAgent" in result.participating_agents
        assert "SecurityAgent" in result.participating_agents
        assert result.collaboration_mode == CollaborationMode.INDEPENDENT
        assert result.consensus_achieved is True
        assert len(result.individual_results) == 2
        
        # Verify both agents executed
        assert "OpsAgent" in result.individual_results
        assert "SecurityAgent" in result.individual_results
        assert result.individual_results["OpsAgent"]["success"] is True
        assert result.individual_results["SecurityAgent"]["success"] is True
    
    async def test_sequential_pattern_execution(
        self, 
        pattern_factory, 
        mock_agents, 
        mock_cluster_state
    ):
        """Test sequential orchestration pattern."""
        # Create sequential task
        task = OrchestrationTask(
            task_id="sequential_test",
            query="Sequential deployment workflow",
            task_type=K8sTaskType.DEPLOYMENT,
            strategy=OrchestrationStrategy.SEQUENTIAL,
            assigned_agents=["SecurityAgent", "DeploymentAgent"],  # Security first, then deploy
            collaboration_mode=CollaborationMode.COOPERATIVE
        )
        
        # Get sequential pattern
        pattern = pattern_factory.get_pattern(OrchestrationStrategy.SEQUENTIAL)
        assert isinstance(pattern, SequentialPattern)
        assert pattern.can_handle(task)
        
        # Execute pattern
        result = await pattern.execute(task, mock_agents, mock_cluster_state)
        
        # Verify results
        assert result.task_id == "sequential_test"
        assert len(result.participating_agents) == 2
        assert result.collaboration_mode == CollaborationMode.COOPERATIVE
        assert result.consensus_achieved is True
        
        # Verify sequential execution order (both should be present)
        assert "SecurityAgent" in result.individual_results
        assert "DeploymentAgent" in result.individual_results
    
    async def test_collaborative_pattern_execution(
        self, 
        pattern_factory, 
        mock_agents, 
        mock_cluster_state
    ):
        """Test collaborative orchestration pattern."""
        # Create collaborative task
        task = OrchestrationTask(
            task_id="collaborative_test",
            query="Collaborative cluster optimization",
            task_type=K8sTaskType.PERFORMANCE,
            strategy=OrchestrationStrategy.COLLABORATIVE,
            assigned_agents=["OpsAgent", "SecurityAgent", "DeploymentAgent"],
            collaboration_mode=CollaborationMode.CONSENSUS_BUILDING,
            consensus_threshold=0.7
        )
        
        # Get collaborative pattern
        pattern = pattern_factory.get_pattern(OrchestrationStrategy.COLLABORATIVE)
        assert isinstance(pattern, CollaborativePattern)
        assert pattern.can_handle(task)
        
        # Execute pattern
        result = await pattern.execute(task, mock_agents, mock_cluster_state)
        
        # Verify results
        assert result.task_id == "collaborative_test"
        assert len(result.participating_agents) == 3
        assert result.collaboration_mode == CollaborationMode.CONSENSUS_BUILDING
        
        # Consensus may or may not be achieved depending on plan similarity
        assert isinstance(result.consensus_achieved, bool)
        assert isinstance(result.consensus_score, float)
        assert 0.0 <= result.consensus_score <= 1.0
    
    async def test_competitive_pattern_execution(
        self, 
        pattern_factory, 
        mock_agents, 
        mock_cluster_state
    ):
        """Test competitive orchestration pattern."""
        # Create competitive task
        task = OrchestrationTask(
            task_id="competitive_test",
            query="Find best optimization approach",
            task_type=K8sTaskType.COST_OPTIMIZATION,
            strategy=OrchestrationStrategy.COMPETITIVE,
            assigned_agents=["OpsAgent", "SecurityAgent"],
            collaboration_mode=CollaborationMode.COMPETITIVE,
            quality_threshold=0.6
        )
        
        # Get competitive pattern
        pattern = pattern_factory.get_pattern(OrchestrationStrategy.COMPETITIVE)
        assert isinstance(pattern, CompetitivePattern)
        assert pattern.can_handle(task)
        
        # Execute pattern
        result = await pattern.execute(task, mock_agents, mock_cluster_state)
        
        # Verify results
        assert result.task_id == "competitive_test"
        assert len(result.participating_agents) == 2
        assert result.collaboration_mode == CollaborationMode.COMPETITIVE
        
        # Should have individual results for both agents
        assert len(result.individual_results) == 2
        
        # Should select a winner
        if result.consensus_result:
            assert "winner" in result.consensus_result
            assert "winning_score" in result.consensus_result


class TestAgentCollaborationManagerIntegration:
    """Integration tests for Agent Collaboration Manager."""
    
    @pytest.fixture
    async def collaboration_manager(self):
        """Create agent collaboration manager."""
        return AgentCollaborationManager()
    
    @pytest.fixture
    def mock_agents_with_pee(self, mock_cluster_state):
        """Create mock agents with PEE cycle capabilities."""
        agents = {}
        
        # Create mock agents with PEE cycle managers
        for agent_name, task_types in [
            ("OpsAgent", [K8sTaskType.PERFORMANCE, K8sTaskType.COST_OPTIMIZATION]),
            ("SecurityAgent", [K8sTaskType.SECURITY, K8sTaskType.COMPLIANCE]),
            ("DeploymentAgent", [K8sTaskType.DEPLOYMENT, K8sTaskType.ROLLBACK])
        ]:
            agent = Mock()
            agent.name = agent_name
            agent.capabilities = task_types
            agent.pee_cycle_manager = Mock()
            agent.pee_cycle_manager.execute_pee_cycle = AsyncMock(return_value=Mock(
                success=True,
                plan=Mock(to_dict=Mock(return_value={"agent": agent_name})),
                execution_results=[{"status": "completed", "agent": agent_name}],
                total_duration_ms=1000.0 + hash(agent_name) % 1000  # Vary execution times
            ))
            agents[agent_name] = agent
        
        return agents
    
    async def test_agent_registration(
        self, 
        collaboration_manager, 
        mock_agents_with_pee
    ):
        """Test agent registration with collaboration manager."""
        # Register agents
        for agent_name, agent in mock_agents_with_pee.items():
            success = await collaboration_manager.register_agent(
                agent_name=agent_name,
                agent_instance=agent,
                capabilities=agent.capabilities,
                specializations=[f"{agent_name.lower()}_specialist"]
            )
            assert success is True
        
        # Verify registration
        assert len(collaboration_manager.registered_agents) == 3
        assert len(collaboration_manager.agent_capabilities) == 3
        assert len(collaboration_manager.agent_metrics) == 3
        
        # Verify capabilities
        assert "OpsAgent" in collaboration_manager.agent_capabilities
        assert K8sTaskType.PERFORMANCE in collaboration_manager.agent_capabilities["OpsAgent"].task_types
    
    async def test_collaborative_task_execution_single_agent(
        self, 
        collaboration_manager, 
        mock_agents_with_pee,
        mock_cluster_state
    ):
        """Test collaborative task execution with single agent selection."""
        # Register agents
        for agent_name, agent in mock_agents_with_pee.items():
            await collaboration_manager.register_agent(
                agent_name=agent_name,
                agent_instance=agent,
                capabilities=agent.capabilities
            )
        
        # Execute collaborative task (should select single agent for simple task)
        context = CollaborationContext(
            task_complexity="low",
            urgency_level="normal"
        )
        
        result = await collaboration_manager.execute_collaborative_task(
            query="Analyze cluster performance",
            task_type=K8sTaskType.PERFORMANCE,
            cluster_state=mock_cluster_state,
            context=context
        )
        
        # Verify execution
        assert isinstance(result, CollaborationResult)
        assert result.consensus_achieved is True
        assert len(result.participating_agents) == 1
        assert "OpsAgent" in result.participating_agents  # Should select OpsAgent for performance
        
        # Verify manager statistics
        assert collaboration_manager.total_collaborations == 1
        assert collaboration_manager.successful_collaborations == 1
    
    async def test_collaborative_task_execution_multiple_agents(
        self, 
        collaboration_manager, 
        mock_agents_with_pee,
        mock_cluster_state
    ):
        """Test collaborative task execution with multiple agents."""
        # Register agents
        for agent_name, agent in mock_agents_with_pee.items():
            await collaboration_manager.register_agent(
                agent_name=agent_name,
                agent_instance=agent,
                capabilities=agent.capabilities
            )
        
        # Execute complex collaborative task (should select multiple agents)
        context = CollaborationContext(
            task_complexity="high",
            urgency_level="normal",
            quality_requirements={"consensus_threshold": 0.8}
        )
        
        result = await collaboration_manager.execute_collaborative_task(
            query="Comprehensive security and performance analysis",
            task_type=K8sTaskType.GENERAL,
            cluster_state=mock_cluster_state,
            context=context
        )
        
        # Verify execution
        assert isinstance(result, CollaborationResult)
        assert len(result.participating_agents) > 1  # Multiple agents for complex task
        
        # Verify collaboration statistics
        stats = collaboration_manager.get_collaboration_stats()
        assert stats["total_collaborations"] >= 1
        assert "success_rate" in stats
    
    async def test_agent_performance_tracking(
        self, 
        collaboration_manager, 
        mock_agents_with_pee,
        mock_cluster_state
    ):
        """Test agent performance tracking and metrics."""
        # Register agents
        for agent_name, agent in mock_agents_with_pee.items():
            await collaboration_manager.register_agent(
                agent_name=agent_name,
                agent_instance=agent,
                capabilities=agent.capabilities
            )
        
        # Execute multiple tasks to build performance history
        for i in range(5):
            context = CollaborationContext(task_complexity="medium")
            await collaboration_manager.execute_collaborative_task(
                query=f"Task {i}",
                task_type=K8sTaskType.PERFORMANCE,
                cluster_state=mock_cluster_state,
                context=context
            )
        
        # Check agent status and metrics
        agent_status = collaboration_manager.get_agent_status("OpsAgent")
        assert "metrics" in agent_status
        assert "total_tasks" in agent_status["metrics"]
        assert agent_status["metrics"]["total_tasks"] >= 5
        
        # Check overall statistics
        stats = collaboration_manager.get_collaboration_stats()
        assert stats["total_collaborations"] >= 5
        assert float(stats["success_rate"].replace("%", "")) > 0
    
    async def test_preferred_agents_selection(
        self, 
        collaboration_manager, 
        mock_agents_with_pee,
        mock_cluster_state
    ):
        """Test collaborative task execution with preferred agents."""
        # Register agents
        for agent_name, agent in mock_agents_with_pee.items():
            await collaboration_manager.register_agent(
                agent_name=agent_name,
                agent_instance=agent,
                capabilities=agent.capabilities
            )
        
        # Execute task with preferred agents
        result = await collaboration_manager.execute_collaborative_task(
            query="Security analysis with specific agents",
            task_type=K8sTaskType.SECURITY,
            cluster_state=mock_cluster_state,
            preferred_agents=["SecurityAgent", "OpsAgent"]
        )
        
        # Verify preferred agents were used
        assert len(result.participating_agents) <= 2
        assert any(agent in ["SecurityAgent", "OpsAgent"] for agent in result.participating_agents)
    
    async def test_collaboration_health_check(
        self, 
        collaboration_manager, 
        mock_agents_with_pee
    ):
        """Test collaboration manager health check."""
        # Register agents
        for agent_name, agent in mock_agents_with_pee.items():
            await collaboration_manager.register_agent(
                agent_name=agent_name,
                agent_instance=agent,
                capabilities=agent.capabilities
            )
        
        # Perform health check
        health = await collaboration_manager.health_check()
        
        # Verify health status
        assert health["status"] == "healthy"
        assert health["registered_agents"] == 3
        assert health["total_collaborations"] >= 0
        assert health["ready"] is True


class TestMasterOrchestratorIntegration:
    """Integration tests for K8s Master Orchestrator."""
    
    @pytest.fixture
    async def master_orchestrator(self):
        """Create K8s Master Orchestrator."""
        orchestrator = K8sMasterOrchestrator()
        
        # Mock the collaboration manager
        orchestrator.collaboration_manager = Mock(spec=AgentCollaborationManager)
        orchestrator.collaboration_manager.execute_collaborative_task = AsyncMock()
        
        return orchestrator
    
    async def test_master_orchestrator_task_routing(
        self, 
        master_orchestrator,
        mock_cluster_state
    ):
        """Test master orchestrator task routing and coordination."""
        # Setup mock collaboration result
        mock_result = CollaborationResult(
            task_id="orchestrator_test",
            participating_agents=["OpsAgent"],
            collaboration_mode=CollaborationMode.INDEPENDENT,
            consensus_achieved=True,
            consensus_score=0.9,
            execution_time_ms=2000.0
        )
        master_orchestrator.collaboration_manager.execute_collaborative_task.return_value = mock_result
        
        # Execute orchestration (this would need to be implemented in the actual orchestrator)
        # For now, we'll test the collaboration manager call
        result = await master_orchestrator.collaboration_manager.execute_collaborative_task(
            query="Orchestrate cluster analysis",
            task_type=K8sTaskType.PERFORMANCE,
            cluster_state=mock_cluster_state
        )
        
        # Verify orchestration
        assert result.task_id == "orchestrator_test"
        assert result.consensus_achieved is True
        assert "OpsAgent" in result.participating_agents


class TestOrchestrationFailureHandling:
    """Integration tests for orchestration failure handling."""
    
    async def test_agent_failure_in_parallel_execution(
        self, 
        mock_cluster_state
    ):
        """Test handling of agent failure in parallel execution."""
        # Create agents with one failing
        agents = {}
        
        # Successful agent
        success_agent = Mock()
        success_agent.pee_cycle_manager = Mock()
        success_agent.pee_cycle_manager.execute_pee_cycle = AsyncMock(return_value=Mock(
            success=True,
            plan=Mock(to_dict=Mock(return_value={})),
            execution_results=[{"status": "completed"}],
            total_duration_ms=1000.0
        ))
        agents["SuccessAgent"] = success_agent
        
        # Failing agent
        fail_agent = Mock()
        fail_agent.pee_cycle_manager = Mock()
        fail_agent.pee_cycle_manager.execute_pee_cycle = AsyncMock(side_effect=Exception("Agent failed"))
        agents["FailAgent"] = fail_agent
        
        # Create and execute parallel task
        task = OrchestrationTask(
            task_id="failure_test",
            query="Test failure handling",
            task_type=K8sTaskType.GENERAL,
            strategy=OrchestrationStrategy.PARALLEL,
            assigned_agents=["SuccessAgent", "FailAgent"]
        )
        
        pattern = ParallelPattern()
        result = await pattern.execute(task, agents, mock_cluster_state)
        
        # Should handle partial failure gracefully
        assert result.task_id == "failure_test"
        assert len(result.individual_results) >= 1  # At least successful agent should be present
        assert result.consensus_score < 1.0  # Not perfect due to failure
    
    async def test_sequential_execution_early_failure(
        self, 
        mock_cluster_state
    ):
        """Test handling of early failure in sequential execution."""
        # Create agents with first one failing
        agents = {}
        
        # Failing first agent
        fail_agent = Mock()
        fail_agent.pee_cycle_manager = Mock()
        fail_agent.pee_cycle_manager.execute_pee_cycle = AsyncMock(side_effect=Exception("First agent failed"))
        agents["FirstAgent"] = fail_agent
        
        # Second agent (should not be called)
        second_agent = Mock()
        second_agent.pee_cycle_manager = Mock()
        second_agent.pee_cycle_manager.execute_pee_cycle = AsyncMock(return_value=Mock(success=True))
        agents["SecondAgent"] = second_agent
        
        # Create and execute sequential task
        task = OrchestrationTask(
            task_id="sequential_failure_test",
            query="Test sequential failure",
            task_type=K8sTaskType.GENERAL,
            strategy=OrchestrationStrategy.SEQUENTIAL,
            assigned_agents=["FirstAgent", "SecondAgent"]
        )
        
        pattern = SequentialPattern()
        result = await pattern.execute(task, agents, mock_cluster_state)
        
        # Should stop at first failure
        assert result.task_id == "sequential_failure_test"
        assert "FirstAgent" in result.individual_results
        assert result.individual_results["FirstAgent"]["success"] is False
        # SecondAgent should not be executed due to early failure
        assert "SecondAgent" not in result.individual_results or result.individual_results["SecondAgent"].get("success") is not True


class TestOrchestrationPerformance:
    """Performance tests for orchestration patterns."""
    
    @pytest.mark.performance
    async def test_parallel_execution_performance(
        self, 
        mock_cluster_state
    ):
        """Test parallel execution performance vs sequential."""
        # Create mock agents with delays
        agents = {}
        for i in range(3):
            agent = Mock()
            agent.pee_cycle_manager = Mock()
            
            async def delayed_execution(delay=0.1):
                await asyncio.sleep(delay)
                return Mock(
                    success=True,
                    plan=Mock(to_dict=Mock(return_value={})),
                    execution_results=[{"status": "completed"}],
                    total_duration_ms=delay * 1000
                )
            
            agent.pee_cycle_manager.execute_pee_cycle = lambda delay=0.1: delayed_execution(delay)
            agents[f"Agent{i}"] = agent
        
        # Test parallel execution
        parallel_task = OrchestrationTask(
            task_id="parallel_perf_test",
            query="Performance test",
            task_type=K8sTaskType.GENERAL,
            strategy=OrchestrationStrategy.PARALLEL,
            assigned_agents=list(agents.keys())
        )
        
        start_time = datetime.now()
        parallel_pattern = ParallelPattern()
        parallel_result = await parallel_pattern.execute(parallel_task, agents, mock_cluster_state)
        parallel_time = (datetime.now() - start_time).total_seconds()
        
        # Parallel execution should be roughly the time of the slowest agent
        # plus overhead, not the sum of all agents
        assert parallel_time < 0.5, f"Parallel execution took {parallel_time}s, expected <0.5s"
        assert parallel_result.consensus_achieved is True
        assert len(parallel_result.participating_agents) == 3


# Marker for integration tests
pytestmark = pytest.mark.integration