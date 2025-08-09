"""Tests for K8s Master Orchestrator - Central Query Processing System.

Test suite for the Master Orchestrator that analyzes queries, 
routes to appropriate agents, and coordinates multi-agent responses.

ENHANCED: Real instance testing instead of mocks for actual code coverage.
"""

import pytest
import asyncio
from datetime import datetime
from unittest.mock import AsyncMock, Mock, patch
from typing import Any, Dict, List, Optional

from agents.master.k8s_orchestrator import K8sMasterOrchestrator
from agents.shared.k8s_query_classifier import K8sQueryClassifier, K8sQueryAnalysis
from agents.shared.cluster_state_models import ClusterState, NodeInfo, NodeStatus
from agents.shared.k8s_models import K8sTaskType, K8sContext
from agents.shared.k8s_base_agent import K8sBaseAgent
from agents.shared.evaluation_models import K8sPlan, PlanType
from agents.shared.orchestrator_patterns import (
    CollaborationResult, CollaborationMode, OrchestrationTask, OrchestrationStrategy
)


class MockK8sAgent(K8sBaseAgent):
    """Mock K8s Agent for testing with required abstract methods implemented."""
    
    def __init__(self, name: str, capabilities: list = None):
        super().__init__(name, capabilities or [K8sTaskType.OPERATIONS])
        self.emergency_capable = True
        self.specializations = ["test_spec"]
        
    async def process(self, request, context=None, execute=False):
        """Mock process method."""
        return {
            "success": True,
            "summary": f"{self.name} completed successfully",
            "recommendations": [f"Recommendation from {self.name}"],
            "actions": [{"description": f"Action from {self.name}", "command": "test-command"}],
            "k8s_metrics": [],
            "resources_affected": [f"test-resource-{self.name}"]
        }
    
    async def health_check(self):
        """Mock health check."""
        return "healthy"

    async def create_plan(
        self,
        query: str,
        cluster_state: ClusterState,
        context: Optional[Dict[str, Any]] = None,
        plan_type: Optional[PlanType] = None
    ) -> K8sPlan:
        """Mock implementation of create_plan abstract method."""
        # Create a basic mock plan for testing using the correct K8sPlan structure
        steps = [
            {
                "step_id": "mock_step_1",
                "description": f"Mock step for {self.name}",
                "command": f"mock-command-{self.name}",
                "expected_result": "Mock expected result",
                "dependencies": [],
                "timeout_seconds": 30,
                "rollback_command": f"rollback-{self.name}",
                "risk_level": "low"
            }
        ]
        
        return K8sPlan(
            plan_id=f"mock_plan_{self.name}",
            title=f"Mock Plan for {query[:30]}...",
            description=f"Mock plan created by {self.name}",
            plan_type=plan_type or PlanType.GENERAL,
            steps=steps,
            target_resources=[f"mock-resource-{self.name}"],
            estimated_execution_time=60,
            kubectl_commands=[f"kubectl get {self.name}"],
            rollback_steps=steps,  # Simple rollback plan
            priority="medium",
            environment="test"
        )

    async def execute_plan_step(
        self,
        step: Dict[str, Any],
        plan: K8sPlan,
        cluster_state: ClusterState
    ) -> Dict[str, Any]:
        """Mock implementation of execute_plan_step abstract method."""
        # Mock step execution result
        return {
            "step_id": step.get("step_id", "unknown"),
            "status": "success",
            "result": f"Mock execution result from {self.name}",
            "duration_ms": 100,
            "resources_modified": [f"mock-resource-{self.name}"],
            "next_steps": [],
            "warnings": [],
            "logs": [f"Mock execution log from {self.name}"]
        }


class TestK8sMasterOrchestrator:
    """Test K8s Master Orchestrator functionality with REAL instances."""
    
    @pytest.fixture
    def orchestrator(self):
        """Create REAL K8s Master Orchestrator for testing."""
        # Create real orchestrator instance - no mocks!
        orchestrator = K8sMasterOrchestrator()
        
        # Register mock agents to enable actual orchestration
        ops_agent = MockK8sAgent("OpsAgent", [K8sTaskType.OPERATIONS])
        security_agent = MockK8sAgent("SecurityAgent", [K8sTaskType.SECURITY])
        deployment_agent = MockK8sAgent("DeploymentAgent", [K8sTaskType.DEPLOYMENT])
        
        orchestrator.register_k8s_agent(ops_agent, ["monitoring", "scaling"], priority_weight=1.2)
        orchestrator.register_k8s_agent(security_agent, ["security_scan"], priority_weight=1.0)
        orchestrator.register_k8s_agent(deployment_agent, ["deployment"], priority_weight=0.8)
        
        return orchestrator
    
    def test_orchestrator_initialization(self):
        """Test REAL orchestrator initialization."""
        # Create real instance and test actual attributes
        orchestrator = K8sMasterOrchestrator()
        
        # Test real attributes exist
        assert orchestrator is not None
        assert hasattr(orchestrator, 'process_k8s_query')
        assert hasattr(orchestrator, '_enhanced_query_analysis')
        assert hasattr(orchestrator, '_create_orchestration_plan')
        assert hasattr(orchestrator, 'k8s_agents')
        assert hasattr(orchestrator, 'task_routing')
        assert hasattr(orchestrator, 'pattern_factory')
        
        # Test initial state
        assert orchestrator.k8s_queries_processed == 0
        assert orchestrator.mixed_queries_count == 0
        assert len(orchestrator.k8s_agents) == 0
        assert orchestrator.task_counter == 0
    
    def test_agent_registration(self, orchestrator):
        """Test REAL agent registration functionality."""
        # Test that agents are actually registered
        assert len(orchestrator.k8s_agents) == 3
        assert "OpsAgent" in orchestrator.k8s_agents
        assert "SecurityAgent" in orchestrator.k8s_agents
        assert "DeploymentAgent" in orchestrator.k8s_agents
        
        # Test task routing is set up
        assert K8sTaskType.OPERATIONS in orchestrator.task_routing
        assert K8sTaskType.SECURITY in orchestrator.task_routing
        assert K8sTaskType.DEPLOYMENT in orchestrator.task_routing
        
        # Test agent capabilities
        assert "OpsAgent" in orchestrator.agent_capabilities
        assert orchestrator.agent_capabilities["OpsAgent"].task_types == [K8sTaskType.OPERATIONS]
        
        # Test priority weights
        assert orchestrator.agent_priority_weights["OpsAgent"] == 1.2
        assert orchestrator.agent_priority_weights["SecurityAgent"] == 1.0
        assert orchestrator.agent_priority_weights["DeploymentAgent"] == 0.8
    
    @pytest.mark.asyncio
    async def test_enhanced_query_analysis_real(self, orchestrator):
        """Test REAL enhanced query analysis method."""
        # Test simple query
        analysis = await orchestrator._enhanced_query_analysis(
            "Check cluster performance", 
            {"namespace": "default"}, 
            emergency=False
        )
        
        assert isinstance(analysis, K8sQueryAnalysis)
        assert analysis.primary_task in [K8sTaskType.OPERATIONS, K8sTaskType.MIXED]
        assert isinstance(analysis.confidence_score, float)
        assert analysis.complexity in ["simple", "moderate", "complex"]
        assert isinstance(analysis.mixed_query, bool)
        
        # Test emergency query
        emergency_analysis = await orchestrator._enhanced_query_analysis(
            "URGENT: Cluster is down", 
            {"namespace": "production"}, 
            emergency=True
        )
        
        assert emergency_analysis.complexity == "complex"
        
    def test_orchestration_strategy_determination_real(self, orchestrator):
        """Test REAL orchestration strategy determination."""
        # Create real K8sQueryAnalysis
        analysis = K8sQueryAnalysis(
            primary_task=K8sTaskType.OPERATIONS,
            secondary_tasks=[],
            confidence_score=0.9,
            extracted_context=K8sContext(),
            mixed_query=False,
            complexity="simple"
        )
        
        # Test actual method
        strategy = orchestrator._determine_orchestration_strategy(analysis, emergency=False)
        
        assert strategy is not None
        assert hasattr(strategy, 'value')  # Should be an OrchestrationStrategy enum
        
        # Test emergency strategy
        emergency_strategy = orchestrator._determine_orchestration_strategy(analysis, emergency=True)
        assert emergency_strategy is not None
    
    def test_collaboration_mode_determination_real(self, orchestrator):
        """Test REAL collaboration mode determination."""
        # Single task analysis
        single_analysis = K8sQueryAnalysis(
            primary_task=K8sTaskType.OPERATIONS,
            secondary_tasks=[],
            confidence_score=0.9,
            extracted_context=K8sContext(),
            mixed_query=False,
            complexity="simple"
        )
        
        # Test actual method
        mode = orchestrator._determine_collaboration_mode(single_analysis, num_agents=1)
        assert mode is not None
        assert hasattr(mode, 'value')  # Should be CollaborationMode enum
        
        # Multi-task analysis
        multi_analysis = K8sQueryAnalysis(
            primary_task=K8sTaskType.OPERATIONS,
            secondary_tasks=[K8sTaskType.SECURITY],
            confidence_score=0.8,
            extracted_context=K8sContext(),
            mixed_query=True,
            complexity="complex"
        )
        
        multi_mode = orchestrator._determine_collaboration_mode(multi_analysis, num_agents=2)
        assert multi_mode is not None
    
    @pytest.mark.asyncio
    async def test_intelligent_agent_selection_real(self, orchestrator):
        """Test REAL intelligent agent selection."""
        analysis = K8sQueryAnalysis(
            primary_task=K8sTaskType.OPERATIONS,
            secondary_tasks=[K8sTaskType.SECURITY],
            confidence_score=0.8,
            extracted_context=K8sContext(),
            mixed_query=True,
            complexity="moderate"
        )
        
        # Test actual method
        selected_agents = await orchestrator._intelligent_agent_selection(
            analysis, 
            emergency=False,
            strategy=OrchestrationStrategy.PARALLEL
        )
        
        assert isinstance(selected_agents, list)
        assert len(selected_agents) > 0
        # Should select agents for both operations and security
        assert any("Ops" in agent or "Security" in agent for agent in selected_agents)
    
    @pytest.mark.asyncio
    async def test_select_best_agent_with_intelligence_real(self, orchestrator):
        """Test REAL intelligent agent selection algorithm."""
        candidate_agents = ["OpsAgent", "SecurityAgent"]
        
        # Test actual method
        best_agent = await orchestrator._select_best_agent_with_intelligence(
            candidate_agents, 
            K8sTaskType.OPERATIONS, 
            emergency=False
        )
        
        assert best_agent is not None
        assert best_agent in candidate_agents
        
        # OpsAgent should be selected for OPERATIONS task due to higher priority weight
        assert best_agent == "OpsAgent"
    
    def test_extract_required_capabilities_real(self, orchestrator):
        """Test REAL capabilities extraction."""
        analysis = K8sQueryAnalysis(
            primary_task=K8sTaskType.OPERATIONS,
            secondary_tasks=[K8sTaskType.SECURITY],
            confidence_score=0.9,
            extracted_context=K8sContext(namespace="default"),
            mixed_query=True,
            complexity="moderate"
        )
        
        # Test actual method
        capabilities = orchestrator._extract_required_capabilities(analysis)
        
        assert isinstance(capabilities, list)
        assert len(capabilities) > 0
        # Should include capabilities for both operations and security
        assert any("monitoring" in cap or "performance" in cap for cap in capabilities)
        assert any("security" in cap or "vulnerability" in cap for cap in capabilities)
    
    def test_extract_resource_requirements_real(self, orchestrator):
        """Test REAL resource requirements extraction."""
        analysis = K8sQueryAnalysis(
            primary_task=K8sTaskType.DEPLOYMENT,
            secondary_tasks=[],
            confidence_score=0.9,
            extracted_context=K8sContext(namespace="production"),
            mixed_query=False,
            complexity="moderate"
        )
        
        context = {"namespace": "production", "deployment": "test-app"}
        
        # Test actual method
        requirements = orchestrator._extract_resource_requirements(analysis, context)
        
        assert isinstance(requirements, list)
        # Should include namespace and deployment from context
        assert any("namespace:production" in req for req in requirements)
        assert any("deployment:test-app" in req for req in requirements)
    
    @pytest.mark.asyncio
    async def test_create_orchestration_plan_real(self, orchestrator):
        """Test REAL orchestration plan creation."""
        analysis = K8sQueryAnalysis(
            primary_task=K8sTaskType.OPERATIONS,
            secondary_tasks=[],
            confidence_score=0.9,
            extracted_context=K8sContext(namespace="default"),
            mixed_query=False,
            complexity="simple"
        )
        
        # Test actual method
        plan = await orchestrator._create_orchestration_plan(
            task_id="test_task_1",
            query="Check cluster performance",
            analysis=analysis,
            context={"namespace": "default"},
            emergency=False
        )
        
        assert plan is not None
        assert plan.task_id == "test_task_1"
        assert plan.query == "Check cluster performance"
        assert plan.task_type == K8sTaskType.OPERATIONS
        assert len(plan.assigned_agents) > 0
        assert "OpsAgent" in plan.assigned_agents  # Should select OpsAgent for operations
        assert isinstance(plan.required_capabilities, list)
        assert isinstance(plan.resource_requirements, list)
        
        # Check that task is tracked
        assert "test_task_1" in orchestrator.active_tasks
    
    def test_get_enhanced_k8s_orchestrator_stats_real(self, orchestrator):
        """Test REAL orchestrator statistics."""
        # Test actual method
        stats = orchestrator.get_enhanced_k8s_orchestrator_stats()
        
        assert stats is not None
        assert isinstance(stats, dict)
        
        # Test enhanced K8s specific stats
        assert "k8s_queries_processed" in stats
        assert "mixed_queries_count" in stats
        assert "complex_queries_count" in stats
        assert "registered_k8s_agents" in stats
        assert "active_tasks_count" in stats
        assert "k8s_task_coverage" in stats
        assert "agent_performance_stats" in stats
        assert "agent_health_scores" in stats
        assert "agent_load_distribution" in stats
        
        # Test values
        assert stats["k8s_queries_processed"] == 0  # No queries processed yet
        assert stats["registered_k8s_agents"] == 3  # We registered 3 agents
        assert stats["active_tasks_count"] == 0  # No active tasks initially
        assert len(stats["k8s_task_coverage"]) > 0  # Should have task coverage info
    
    @pytest.mark.asyncio
    async def test_health_check_real(self, orchestrator):
        """Test REAL health check functionality."""
        # Test actual method
        health = await orchestrator.health_check()
        
        assert health is not None
        assert isinstance(health, dict)
        assert "orchestrator_status" in health
        assert "agents_status" in health
        assert "patterns_status" in health
        assert "issues" in health
        assert "recommendations" in health
        
        # Should be healthy initially
        assert health["orchestrator_status"] in ["healthy", "degraded", "unhealthy"]
        
        # Should check all registered agents
        assert len(health["agents_status"]) == 3
        assert "OpsAgent" in health["agents_status"]
        assert "SecurityAgent" in health["agents_status"]
        assert "DeploymentAgent" in health["agents_status"]
    
    @pytest.mark.asyncio
    async def test_update_performance_metrics_real(self, orchestrator):
        """Test REAL performance metrics update."""
        agent_names = ["OpsAgent", "SecurityAgent"]
        processing_time = 1.5
        success = True
        
        # Test actual method
        await orchestrator._update_performance_metrics(
            agent_names, processing_time, success
        )
        
        # Check that metrics were updated
        for agent_name in agent_names:
            stats = orchestrator.agent_performance_stats[agent_name]
            assert "success_rate" in stats
            assert "avg_response_time" in stats
            assert "quality_score" in stats
            
            # Values should be reasonable
            assert 0.0 <= stats["success_rate"] <= 1.0
            assert stats["avg_response_time"] >= 0.0
            assert 0.0 <= stats["quality_score"] <= 1.0
    
    @pytest.mark.asyncio
    async def test_enhanced_response_synthesis_real(self, orchestrator):
        """Test REAL response synthesis."""
        # Create real orchestration plan
        analysis = K8sQueryAnalysis(
            primary_task=K8sTaskType.OPERATIONS,
            secondary_tasks=[],
            confidence_score=0.9,
            extracted_context=K8sContext(),
            mixed_query=False,
            complexity="simple"
        )
        
        plan = OrchestrationTask(
            task_id="test_synthesis",
            query="Test query",
            task_type=K8sTaskType.OPERATIONS,
            priority="medium",
            assigned_agents=["OpsAgent"],
            required_capabilities=["monitoring"],
            resource_requirements=[],
            collaboration_mode=CollaborationMode.INDEPENDENT,
            strategy=OrchestrationStrategy.SINGLE_AGENT,
            context={},
            consensus_threshold=0.8,
            quality_threshold=0.8,
            timeout_minutes=30
        )
        
        # Create mock execution result
        execution_result = CollaborationResult(
            task_id="test_synthesis",
            participating_agents=["OpsAgent"],
            collaboration_mode=CollaborationMode.INDEPENDENT,
            individual_results={
                "OpsAgent": {
                    "success": True,
                    "summary": "Operations completed successfully",
                    "recommendations": ["Scale up pods"],
                    "actions": [{"description": "Scale deployment", "command": "kubectl scale"}],
                    "k8s_metrics": [],
                    "resources_affected": ["deployment/test-app"]
                }
            },
            consensus_achieved=True,
            consensus_score=0.9,
            execution_time_ms=150.0
        )
        
        # Test actual method
        synthesized = await orchestrator._enhanced_response_synthesis(
            analysis, execution_result, plan
        )
        
        assert synthesized is not None
        assert isinstance(synthesized, dict)
        assert "status" in synthesized
        assert "summary" in synthesized
        assert "recommendations" in synthesized
        assert "actions" in synthesized
        assert "orchestration_details" in synthesized
        
        # Test specific content
        assert synthesized["status"] == "success"
        assert len(synthesized["summary"]) > 0
        assert len(synthesized["recommendations"]) > 0
        assert len(synthesized["actions"]) > 0
        
        # Test orchestration details
        orch_details = synthesized["orchestration_details"]
        # FIX: Expect lowercase values as returned by enum.value
        assert orch_details["strategy"] == "single_agent"
        assert orch_details["collaboration_mode"] == "independent"
        assert orch_details["consensus_achieved"] is True
        assert orch_details["consensus_score"] == 0.9
    
    def test_build_enhanced_k8s_response_real(self, orchestrator):
        """Test REAL enhanced K8s response building."""
        # Create test data
        analysis = K8sQueryAnalysis(
            primary_task=K8sTaskType.OPERATIONS,
            secondary_tasks=[K8sTaskType.SECURITY],
            confidence_score=0.8,
            extracted_context=K8sContext(namespace="test"),
            mixed_query=True,
            complexity="moderate"
        )
        
        plan = OrchestrationTask(
            task_id="test_response",
            query="Test complex query",
            task_type=K8sTaskType.OPERATIONS,
            priority="high",
            assigned_agents=["OpsAgent", "SecurityAgent"],
            required_capabilities=["monitoring", "security"],
            resource_requirements=["namespace:test"],
            collaboration_mode=CollaborationMode.COOPERATIVE,
            strategy=OrchestrationStrategy.PARALLEL,
            context={"namespace": "test"},
            consensus_threshold=0.7,
            quality_threshold=0.8,
            timeout_minutes=30
        )
        
        execution_result = CollaborationResult(
            task_id="test_response",
            participating_agents=["OpsAgent", "SecurityAgent"],
            collaboration_mode=CollaborationMode.COOPERATIVE,
            individual_results={
                "OpsAgent": {"success": True, "summary": "Ops analysis complete"},
                "SecurityAgent": {"success": True, "summary": "Security scan complete"}
            },
            consensus_achieved=True,
            consensus_score=0.85,
            execution_time_ms=250.0,
            quality_scores={"OpsAgent": 0.9, "SecurityAgent": 0.8}
        )
        
        synthesized = {
            "status": "success",
            "summary": ["Test summary"],
            "recommendations": ["Test recommendation"],
            "actions": [{"description": "Test action"}],
            "k8s_metrics": [],
            "resources_affected": ["test-resource"],
            "orchestration_details": {
                "strategy": "PARALLEL",
                "collaboration_mode": "COOPERATIVE",
                "participating_agents": ["OpsAgent", "SecurityAgent"],
                "consensus_achieved": True,
                "consensus_score": 0.85,
                "execution_time_ms": 250.0
            }
        }
        
        # Test actual method
        response = orchestrator._build_enhanced_k8s_response(
            task_id="test_response",
            query="Test complex query",
            analysis=analysis,
            orchestration_plan=plan,
            execution_result=execution_result,
            synthesized_response=synthesized,
            processing_time=0.3
        )
        
        assert response is not None
        assert isinstance(response, dict)
        
        # Test required fields
        assert response["status"] == "success"
        assert response["task_id"] == "test_response"
        assert response["query"] == "Test complex query"
        assert "k8s_analysis" in response
        assert "orchestration" in response
        assert "response" in response
        assert "execution_summary" in response
        assert "processing_time" in response
        assert "timestamp" in response
        
        # Test k8s_analysis structure
        k8s_analysis = response["k8s_analysis"]
        # FIX: Expect lowercase values as returned by enum.value
        assert k8s_analysis["primary_task"] == "operations"
        assert "security" in k8s_analysis["secondary_tasks"]
        assert k8s_analysis["confidence_score"] == 0.8
        assert k8s_analysis["mixed_query"] is True
        
        # Test execution_summary
        exec_summary = response["execution_summary"]
        assert exec_summary["consensus_achieved"] is True
        assert exec_summary["consensus_score"] == 0.85
        assert "OpsAgent" in exec_summary["participating_agents"]
        assert "SecurityAgent" in exec_summary["participating_agents"]
    
    @pytest.mark.asyncio 
    async def test_process_k8s_query_integration_real(self, orchestrator):
        """Test REAL full process_k8s_query integration - this is the big one!"""
        # Mock the pattern execution to avoid complex dependencies
        with patch('agents.shared.orchestrator_patterns.OrchestrationPatternFactory.get_suitable_pattern') as mock_pattern:
            # Create a simple mock pattern
            mock_pattern_instance = AsyncMock()
            mock_pattern_instance.name = "SingleAgent"
            mock_pattern_instance.execute = AsyncMock(return_value=CollaborationResult(
                task_id="integration_test",
                participating_agents=["OpsAgent"],
                collaboration_mode=CollaborationMode.INDEPENDENT,
                individual_results={
                    "OpsAgent": {
                        "success": True,
                        "summary": "Integration test completed",
                        "recommendations": ["Test recommendation"],
                        "actions": [{"description": "Test action", "command": "test-cmd"}],
                        "k8s_metrics": [],
                        "resources_affected": ["test-resource"]
                    }
                },
                consensus_achieved=True,
                consensus_score=0.9,
                execution_time_ms=100.0
            ))
            mock_pattern.return_value = mock_pattern_instance
            
            # Test the FULL process_k8s_query method
            result = await orchestrator.process_k8s_query(
                query="Check cluster performance and security",
                context={"namespace": "default"},
                execute=False,
                auto_approve=False,
                emergency=False
            )
            
            # Verify the real orchestrator processed the query
            assert orchestrator.k8s_queries_processed == 1
            assert orchestrator.task_counter == 1
            
            # Test response structure
            assert result is not None
            assert isinstance(result, dict)
            assert result["status"] in ["success", "partial", "error"]
            assert "task_id" in result
            assert "query" in result
            assert "k8s_analysis" in result
            assert "orchestration" in result
            assert "processing_time" in result
            
            # Test that actual analysis was performed
            k8s_analysis = result["k8s_analysis"]
            assert "primary_task" in k8s_analysis
            assert "confidence_score" in k8s_analysis
            assert "complexity" in k8s_analysis
            
            # Verify the mock was called (pattern execution)
            mock_pattern_instance.execute.assert_called_once()
            
            # Test that task was cleaned up
            assert len(orchestrator.active_tasks) == 0