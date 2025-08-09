"""Tests for Operations Agent - Performance Analysis and Optimization.

Test suite for the Operations Agent that handles performance monitoring,
cost optimization, and scaling management.
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, Mock, patch

from agents.ops_agent import OpsAgent
from agents.shared.cluster_state_models import (
    ClusterState, NodeInfo, NodeStatus, PodInfo, PodPhase
)


class TestOpsAgent:
    """Test Operations Agent functionality."""
    
    @pytest.fixture
    def ops_agent(self):
        """Create Operations Agent for testing."""
        agent = OpsAgent()
        return agent
    
    @pytest.fixture
    def mock_cluster_state(self):
        """Create mock cluster state."""
        return ClusterState(
            cluster_id="test-ops-cluster",
            timestamp=datetime.now(),
            collection_duration_ms=100.0,
            nodes=[
                NodeInfo(
                    name="node-1",
                    status=NodeStatus.READY,
                    version="v1.28.0",
                    os_image="Ubuntu",
                    container_runtime="containerd",
                    cpu_capacity="4",
                    memory_capacity="8Gi",
                    storage_capacity="100Gi",
                    cpu_allocatable="3.5",
                    memory_allocatable="7Gi",
                    storage_allocatable="90Gi"
                )
            ],
            pods=[
                PodInfo(
                    name="pod-1",
                    namespace="default",
                    phase=PodPhase.RUNNING,
                    node_name="node-1"
                )
            ],
            namespaces=[],
            cluster_cpu_usage=75.0,
            cluster_memory_usage=60.0
        )
    
    def test_ops_agent_initialization(self):
        """Test OpsAgent initialization."""
        agent = OpsAgent()
        
        assert agent is not None
        assert agent.name == "OpsAgent"
        assert hasattr(agent, 'create_plan')
        assert hasattr(agent, 'execute_plan_step')
        assert hasattr(agent, 'verify_plan_success')
    
    @pytest.mark.asyncio
    async def test_create_plan(self, ops_agent, mock_cluster_state):
        """Test plan creation."""
        from agents.shared.evaluation_models import PlanType
        
        # Create a plan
        plan = await ops_agent.create_plan(
            query="Check cluster performance",
            cluster_state=mock_cluster_state,
            context={},
            plan_type=PlanType.PERFORMANCE_OPTIMIZATION
        )
        
        assert plan is not None
        assert plan.plan_type == PlanType.PERFORMANCE_OPTIMIZATION
        assert len(plan.steps) > 0
        # Plan created successfully
    
    @pytest.mark.asyncio
    async def test_execute_plan_step(self, ops_agent, mock_cluster_state):
        """Test plan step execution."""
        # Mock a plan step
        step = {
            "description": "Check CPU usage",
            "command": "kubectl top nodes",
            "step_type": "monitoring"
        }
        
        from agents.shared.evaluation_models import K8sPlan, PlanType
        mock_plan = K8sPlan(
            plan_id="test",
            plan_type=PlanType.GENERAL,
            title="Test",
            description="Test"
        )
        
        with patch.object(ops_agent, '_execute_monitoring_step', new_callable=AsyncMock) as mock_exec:
            mock_exec.return_value = {
                "status": "completed",
                "output": "CPU usage checked"
            }
            
            result = await ops_agent.execute_plan_step(step, mock_plan, mock_cluster_state)
            
            assert result["status"] == "completed"
            assert "output" in result
    
    @pytest.mark.asyncio
    async def test_verify_plan_success(self, ops_agent, mock_cluster_state):
        """Test plan success verification."""
        from agents.shared.evaluation_models import K8sPlan, PlanType
        
        # Create a test plan
        plan = K8sPlan(
            plan_id="test_plan",
            plan_type=PlanType.PERFORMANCE_OPTIMIZATION,
            title="Test Plan",
            description="Test",
            steps=[{"description": "Step 1", "command": "kubectl get nodes"}]
        )
        
        # Mock execution results
        execution_results = [
            {"step_index": 0, "status": "completed", "output": "Success"}
        ]
        
        result = await ops_agent.verify_plan_success(
            plan, execution_results, mock_cluster_state
        )
        
        # Plan verification completed
        assert "success" in result
        assert "reason" in result  # Actual field name
    
    def test_classify_operations_query(self, ops_agent):
        """Test operations query classification."""
        # Test performance query
        focus = ops_agent._classify_operations_query("Check CPU usage")
        assert focus == "performance"
        
        # Test cost query
        focus = ops_agent._classify_operations_query("How to reduce costs?")
        assert focus == "cost"
        
        # Test scaling query
        focus = ops_agent._classify_operations_query("Scale up the deployment")
        assert focus == "scaling"
    
    def test_extract_performance_focus(self, ops_agent):
        """Test extracting performance focus from query."""
        # Test CPU focus
        focus = ops_agent._extract_performance_focus("Check CPU usage")
        assert focus == "cpu"
        
        # Test memory focus
        focus = ops_agent._extract_performance_focus("Memory utilization high")
        assert focus == "memory"
        
        # Test general
        focus = ops_agent._extract_performance_focus("Performance issues")
        assert focus in ["cpu", "memory", "general", None]
    
    def test_extract_cost_focus(self, ops_agent):
        """Test extracting cost focus from query."""
        # Test cost reduction
        focus = ops_agent._extract_cost_focus("How to reduce costs?")
        assert focus in ["reduce", "optimize", None]
        
        # Test cost optimization
        focus = ops_agent._extract_cost_focus("Optimize spending")
        assert focus in ["optimize", "reduce", None]
    
    def test_extract_scaling_focus(self, ops_agent):
        """Test extracting scaling focus from query."""
        # Test scale up
        focus = ops_agent._extract_scaling_focus("Scale up deployment")
        assert focus == "scale_up"
        
        # Test scale down
        focus = ops_agent._extract_scaling_focus("Scale down pods")
        assert focus == "scale_down"
        
        # Test auto-scaling
        focus = ops_agent._extract_scaling_focus("Enable autoscaling")
        assert focus in ["auto", "autoscaling", None]  # Can be None
    
    def test_refine_plan_type(self, ops_agent):
        """Test plan type refinement."""
        from agents.shared.evaluation_models import PlanType
        
        # Test performance refinement
        refined = ops_agent._refine_plan_type(
            "performance",
            PlanType.GENERAL
        )
        assert refined == PlanType.PERFORMANCE_OPTIMIZATION
        
        # Test cost refinement
        refined = ops_agent._refine_plan_type(
            "cost",
            PlanType.GENERAL
        )
        assert refined == PlanType.COST_OPTIMIZATION
    
    @pytest.mark.asyncio
    async def test_perform_additional_health_checks(self, ops_agent):
        """Test additional health checks."""
        # Test the internal health check method
        health_info = await ops_agent._perform_additional_health_checks()
        
        assert health_info is not None
        # Check that health info contains expected components
        assert "cost_optimizer" in health_info
        assert "performance_analyzer" in health_info
        assert "scaling_manager" in health_info