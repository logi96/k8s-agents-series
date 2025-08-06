"""Integration Tests for PEE-Enabled Agents - Complete Agent Intelligence Testing.

Comprehensive integration tests for Plan-Evaluate-Execute enabled agents,
testing the complete flow from query to execution with real component interaction.
"""

import asyncio
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, Mock, patch

from agents.shared.k8s_base_agent import K8sBaseAgent
from agents.shared.pee_cycle_manager import PEECycleManager, PEEPhase
from agents.shared.mcp_state_collector import MCPStateCollector
from agents.shared.flash_llm_evaluator import FlashLLMEvaluator, LLMProvider
from agents.shared.cluster_state_models import ClusterState, NodeInfo, PodInfo, NamespaceInfo, PodPhase, NodeStatus
from agents.shared.evaluation_models import K8sPlan, PlanType, EvaluationResult, ApprovalStatus, RiskLevel
from agents.shared.k8s_models import K8sTaskType
from agents.ops_agent import OpsAgent
from agents.security_agent import SecurityAgent
from agents.deployment_agent import DeploymentAgent


class TestPEEAgentIntegration:
    """Integration tests for PEE-enabled agents."""
    
    @pytest.fixture
    def mock_cluster_state(self):
        """Create comprehensive mock cluster state."""
        return ClusterState(
            timestamp=datetime.now(),
            nodes=[
                NodeInfo(
                    name="master-node-1",
                    status=NodeStatus.READY,
                    cpu_capacity="4000m",
                    memory_capacity="8Gi",
                    labels={"node-role.kubernetes.io/control-plane": "", "zone": "us-west-1a"}
                ),
                NodeInfo(
                    name="worker-node-1",
                    status=NodeStatus.READY,
                    cpu_capacity="8000m",
                    memory_capacity="16Gi",
                    labels={"node-type": "worker", "zone": "us-west-1a"}
                ),
                NodeInfo(
                    name="worker-node-2",
                    status=NodeStatus.READY,
                    cpu_capacity="8000m", 
                    memory_capacity="16Gi",
                    labels={"node-type": "worker", "zone": "us-west-1b"}
                )
            ],
            pods=[
                PodInfo(
                    name="frontend-app-1",
                    namespace="production",
                    phase=PodPhase.RUNNING,
                    node_name="worker-node-1",
                    labels={"app": "frontend", "version": "v1.2.0", "tier": "web"}
                ),
                PodInfo(
                    name="backend-api-1",
                    namespace="production", 
                    phase=PodPhase.RUNNING,
                    node_name="worker-node-2",
                    labels={"app": "backend", "version": "v2.1.0", "tier": "api"}
                ),
                PodInfo(
                    name="database-1",
                    namespace="production",
                    phase=PodPhase.RUNNING,
                    node_name="worker-node-1",
                    labels={"app": "postgres", "version": "v13.5", "tier": "data"}
                ),
                PodInfo(
                    name="monitoring-prometheus-1",
                    namespace="monitoring",
                    phase=PodPhase.RUNNING,
                    node_name="worker-node-2",
                    labels={"app": "prometheus", "component": "monitoring"}
                )
            ],
            namespaces=[
                NamespaceInfo(name="default", labels={}),
                NamespaceInfo(name="production", labels={"env": "prod", "tier": "critical"}),
                NamespaceInfo(name="monitoring", labels={"env": "system", "tier": "monitoring"}),
                NamespaceInfo(name="kube-system", labels={"tier": "system"})
            ]
        )
    
    @pytest.fixture
    def mock_mcp_state_collector(self, mock_cluster_state):
        """Create mock MCP state collector with realistic responses."""
        collector = Mock(spec=MCPStateCollector)
        collector.collect_cluster_state = AsyncMock(return_value=mock_cluster_state)
        collector.health_check = AsyncMock(return_value={
            "status": "healthy",
            "total_clients": 6,
            "healthy_clients": 6,
            "collection_stats": {"success_rate": "100.0%"}
        })
        return collector
    
    @pytest.fixture
    def mock_flash_llm_evaluator(self):
        """Create mock Flash LLM evaluator with realistic responses."""
        evaluator = Mock(spec=FlashLLMEvaluator)
        
        # Default approval response
        evaluator.evaluate_plan = AsyncMock(return_value=EvaluationResult(
            evaluation_id="test_eval_001",
            plan_id="test_plan_001",
            approval_status=ApprovalStatus.APPROVED,
            overall_score=0.85,
            risk_level=RiskLevel.LOW,
            approval_rationale="Plan is safe and well-structured for execution.",
            safety_assessment={
                "command_safety": 0.9,
                "resource_impact": 0.8,
                "rollback_available": 0.9,
                "security_compliance": 0.85
            },
            effectiveness_assessment={
                "goal_alignment": 0.9,
                "resource_efficiency": 0.8,
                "execution_feasibility": 0.85,
                "monitoring_coverage": 0.8
            },
            business_impact_assessment={
                "service_disruption_risk": 0.1,
                "performance_impact": 0.2,
                "cost_implications": 0.15,
                "compliance_risk": 0.05
            },
            recommendations=[
                "Monitor execution progress",
                "Verify rollback procedures",
                "Check resource availability"
            ],
            warnings=[]
        ))
        
        evaluator.health_check = AsyncMock(return_value={
            "status": "healthy",
            "primary_provider_status": "healthy",
            "evaluation_stats": {"success_rate": "98.5%"}
        })
        
        return evaluator
    
    @pytest.fixture
    async def ops_agent_with_mocks(self, mock_mcp_state_collector, mock_flash_llm_evaluator):
        """Create OpsAgent with mocked dependencies."""
        agent = OpsAgent()
        
        # Mock PEE cycle components
        agent.pee_cycle_manager.state_collector = mock_mcp_state_collector
        agent.pee_cycle_manager.flash_evaluator = mock_flash_llm_evaluator
        
        return agent
    
    @pytest.fixture
    async def security_agent_with_mocks(self, mock_mcp_state_collector, mock_flash_llm_evaluator):
        """Create SecurityAgent with mocked dependencies."""
        agent = SecurityAgent()
        
        # Mock PEE cycle components
        agent.pee_cycle_manager.state_collector = mock_mcp_state_collector
        agent.pee_cycle_manager.flash_evaluator = mock_flash_llm_evaluator
        
        return agent
    
    @pytest.fixture
    async def deployment_agent_with_mocks(self, mock_mcp_state_collector, mock_flash_llm_evaluator):
        """Create DeploymentAgent with mocked dependencies."""
        agent = DeploymentAgent()
        
        # Mock PEE cycle components
        agent.pee_cycle_manager.state_collector = mock_mcp_state_collector
        agent.pee_cycle_manager.flash_evaluator = mock_flash_llm_evaluator
        
        return agent


class TestOpsAgentPEEIntegration:
    """Integration tests for OpsAgent with PEE cycle."""
    
    async def test_ops_agent_performance_analysis_pee_cycle(
        self, 
        ops_agent_with_mocks, 
        mock_cluster_state
    ):
        """Test complete PEE cycle for performance analysis."""
        # Execute PEE cycle for performance analysis
        result = await ops_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Analyze cluster performance and identify bottlenecks",
            context={"priority": "high", "focus": "cpu_memory"}
        )
        
        # Verify PEE cycle completion
        assert result.success is True
        assert result.current_phase == PEEPhase.COMPLETED
        assert result.plan is not None
        assert result.evaluation is not None
        assert len(result.execution_results) > 0
        
        # Verify plan characteristics for performance analysis
        plan = result.plan
        assert plan.plan_type in [PlanType.PERFORMANCE, PlanType.GENERAL]
        assert "performance" in plan.title.lower() or "analysis" in plan.title.lower()
        assert len(plan.steps) > 0
        assert any("cpu" in step.get("description", "").lower() or 
                  "memory" in step.get("description", "").lower() 
                  for step in plan.steps)
        
        # Verify execution results
        assert all(result.get("status") in ["success", "completed"] 
                  for result in result.execution_results if result.get("status"))
    
    async def test_ops_agent_cost_optimization_pee_cycle(
        self, 
        ops_agent_with_mocks
    ):
        """Test complete PEE cycle for cost optimization."""
        result = await ops_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Find cost optimization opportunities in the cluster",
            context={"budget_target": "reduce_20_percent", "focus": "overprovisioning"}
        )
        
        # Verify PEE cycle completion
        assert result.success is True
        assert result.current_phase == PEEPhase.COMPLETED
        
        # Verify cost optimization plan characteristics
        plan = result.plan
        assert plan is not None
        assert any(keyword in plan.title.lower() 
                  for keyword in ["cost", "optimization", "efficiency", "resource"])
        
        # Should have steps related to cost analysis
        assert any(keyword in str(plan.steps).lower() 
                  for keyword in ["cost", "usage", "resource", "optimization"])
    
    async def test_ops_agent_scaling_analysis_pee_cycle(
        self, 
        ops_agent_with_mocks
    ):
        """Test complete PEE cycle for scaling analysis."""
        result = await ops_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Analyze autoscaling policies and recommend improvements",
            context={"scaling_strategy": "reactive", "target_metrics": ["cpu", "memory"]}
        )
        
        # Verify PEE cycle completion
        assert result.success is True
        
        # Verify scaling plan characteristics
        plan = result.plan
        assert any(keyword in plan.title.lower() 
                  for keyword in ["scaling", "autoscal", "hpa", "vpa"])


class TestSecurityAgentPEEIntegration:
    """Integration tests for SecurityAgent with PEE cycle."""
    
    async def test_security_agent_vulnerability_scan_pee_cycle(
        self, 
        security_agent_with_mocks
    ):
        """Test complete PEE cycle for vulnerability scanning."""
        result = await security_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Scan cluster for security vulnerabilities and compliance issues",
            context={"scan_depth": "comprehensive", "compliance_frameworks": ["CIS", "NSA"]}
        )
        
        # Verify PEE cycle completion
        assert result.success is True
        assert result.current_phase == PEEPhase.COMPLETED
        
        # Verify security scan plan characteristics
        plan = result.plan
        assert plan.plan_type in [PlanType.SECURITY, PlanType.GENERAL]
        assert any(keyword in plan.title.lower() 
                  for keyword in ["security", "vulnerability", "scan", "compliance"])
        
        # Should have security-related steps
        assert any(keyword in str(plan.steps).lower() 
                  for keyword in ["security", "vulnerability", "compliance", "scan"])
    
    async def test_security_agent_policy_validation_pee_cycle(
        self, 
        security_agent_with_mocks
    ):
        """Test complete PEE cycle for policy validation."""
        result = await security_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Validate security policies and network policies compliance",
            context={"policy_types": ["network", "pod_security", "rbac"]}
        )
        
        # Verify PEE cycle completion
        assert result.success is True
        
        # Verify policy validation plan characteristics
        plan = result.plan
        assert any(keyword in plan.title.lower() 
                  for keyword in ["policy", "compliance", "validation", "security"])
        
        # Should include policy-related commands
        assert any("policy" in cmd.lower() or "rbac" in cmd.lower() 
                  for cmd in plan.kubectl_commands)
    
    async def test_security_agent_threat_detection_pee_cycle(
        self, 
        security_agent_with_mocks
    ):
        """Test complete PEE cycle for threat detection."""
        result = await security_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Detect potential security threats and anomalous behavior",
            context={"detection_mode": "active", "threat_types": ["privilege_escalation", "lateral_movement"]}
        )
        
        # Verify PEE cycle completion
        assert result.success is True
        
        # Verify threat detection plan characteristics
        plan = result.plan
        assert any(keyword in plan.title.lower() 
                  for keyword in ["threat", "detection", "security", "anomaly"])


class TestDeploymentAgentPEEIntegration:
    """Integration tests for DeploymentAgent with PEE cycle."""
    
    async def test_deployment_agent_gitops_deploy_pee_cycle(
        self, 
        deployment_agent_with_mocks
    ):
        """Test complete PEE cycle for GitOps deployment."""
        result = await deployment_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Deploy application using GitOps workflow with monitoring",
            context={
                "app_name": "web-frontend",
                "namespace": "production",
                "deployment_strategy": "rolling_update",
                "repo_url": "https://github.com/example/k8s-manifests"
            }
        )
        
        # Verify PEE cycle completion
        assert result.success is True
        assert result.current_phase == PEEPhase.COMPLETED
        
        # Verify GitOps deployment plan characteristics
        plan = result.plan
        assert plan.plan_type in [PlanType.DEPLOYMENT, PlanType.GENERAL]
        assert any(keyword in plan.title.lower() 
                  for keyword in ["deploy", "gitops", "application"])
        
        # Should have deployment-related steps
        assert any(keyword in str(plan.steps).lower() 
                  for keyword in ["deploy", "apply", "gitops", "sync"])
    
    async def test_deployment_agent_rollback_pee_cycle(
        self, 
        deployment_agent_with_mocks
    ):
        """Test complete PEE cycle for application rollback."""
        result = await deployment_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Rollback problematic deployment to previous stable version",
            context={
                "app_name": "backend-api",
                "namespace": "production",
                "rollback_strategy": "instant",
                "target_revision": "v2.0.5"
            }
        )
        
        # Verify PEE cycle completion
        assert result.success is True
        
        # Verify rollback plan characteristics
        plan = result.plan
        assert any(keyword in plan.title.lower() 
                  for keyword in ["rollback", "revert", "restore"])
        
        # Should have rollback-related steps
        assert any(keyword in str(plan.steps).lower() 
                  for keyword in ["rollback", "revert", "undo", "restore"])
    
    async def test_deployment_agent_log_analysis_pee_cycle(
        self, 
        deployment_agent_with_mocks
    ):
        """Test complete PEE cycle for log analysis."""
        result = await deployment_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Analyze application logs for errors and performance issues",
            context={
                "app_name": "payment-service",
                "namespace": "production",
                "time_window": "2h",
                "log_levels": ["ERROR", "WARN"]
            }
        )
        
        # Verify PEE cycle completion
        assert result.success is True
        
        # Verify log analysis plan characteristics
        plan = result.plan
        assert any(keyword in plan.title.lower() 
                  for keyword in ["log", "analysis", "troubleshoot", "debug"])


class TestMultiAgentPEEIntegration:
    """Integration tests for multiple agents working together."""
    
    async def test_ops_and_security_agent_coordination(
        self, 
        ops_agent_with_mocks, 
        security_agent_with_mocks
    ):
        """Test coordination between OpsAgent and SecurityAgent."""
        # OpsAgent analyzes performance
        ops_result = await ops_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Analyze cluster performance focusing on security implications"
        )
        
        # SecurityAgent validates findings
        security_result = await security_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Validate security compliance of performance optimization recommendations",
            context={"ops_analysis_results": ops_result.execution_results}
        )
        
        # Both should succeed
        assert ops_result.success is True
        assert security_result.success is True
        
        # Results should be related
        assert ops_result.plan is not None
        assert security_result.plan is not None
    
    async def test_security_and_deployment_agent_workflow(
        self, 
        security_agent_with_mocks, 
        deployment_agent_with_mocks
    ):
        """Test workflow between SecurityAgent and DeploymentAgent."""
        # SecurityAgent scans before deployment
        security_result = await security_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Pre-deployment security scan and validation"
        )
        
        # DeploymentAgent deploys if security passes
        deployment_result = await deployment_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Deploy application with security validation results",
            context={"security_scan_results": security_result.execution_results}
        )
        
        # Both should succeed
        assert security_result.success is True
        assert deployment_result.success is True
    
    async def test_three_agent_collaboration(
        self, 
        ops_agent_with_mocks, 
        security_agent_with_mocks, 
        deployment_agent_with_mocks
    ):
        """Test collaboration between all three agents."""
        # 1. OpsAgent analyzes cluster readiness
        ops_result = await ops_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Analyze cluster readiness for new deployment"
        )
        
        # 2. SecurityAgent validates security posture
        security_result = await security_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Validate security posture for deployment",
            context={"ops_readiness": ops_result.execution_results}
        )
        
        # 3. DeploymentAgent executes deployment
        deployment_result = await deployment_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Execute secure deployment with performance monitoring",
            context={
                "ops_analysis": ops_result.execution_results,
                "security_validation": security_result.execution_results
            }
        )
        
        # All should succeed
        assert ops_result.success is True
        assert security_result.success is True
        assert deployment_result.success is True
        
        # Each should have valid plans
        assert all(result.plan is not None for result in [ops_result, security_result, deployment_result])


class TestPEECycleFailureHandling:
    """Integration tests for PEE cycle failure handling."""
    
    async def test_plan_evaluation_rejection_handling(
        self, 
        ops_agent_with_mocks, 
        mock_flash_llm_evaluator
    ):
        """Test handling of plan evaluation rejection."""
        # Setup evaluation rejection
        mock_flash_llm_evaluator.evaluate_plan.return_value = EvaluationResult(
            evaluation_id="rejection_test",
            plan_id="rejected_plan",
            approval_status=ApprovalStatus.REJECTED,
            overall_score=0.35,
            risk_level=RiskLevel.HIGH,
            approval_rationale="Plan contains high-risk operations without adequate safeguards.",
            recommendations=[
                "Add comprehensive rollback procedures",
                "Reduce scope to minimize risk",
                "Implement staging environment testing"
            ],
            warnings=[
                "High-risk operations detected",
                "Insufficient rollback coverage"
            ]
        )
        
        # Execute PEE cycle (should fail at evaluation)
        result = await ops_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Execute high-risk cluster operations"
        )
        
        # Should fail due to evaluation rejection
        assert result.success is False
        assert result.current_phase == PEEPhase.FAILED
        assert "Evaluation failed" in result.error_message
    
    async def test_human_approval_required_handling(
        self, 
        ops_agent_with_mocks, 
        mock_flash_llm_evaluator
    ):
        """Test handling of human approval requirement."""
        # Setup human approval requirement
        mock_flash_llm_evaluator.evaluate_plan.return_value = EvaluationResult(
            evaluation_id="human_approval_test",
            plan_id="human_approval_plan",
            approval_status=ApprovalStatus.HUMAN_APPROVAL_REQUIRED,
            overall_score=0.65,
            risk_level=RiskLevel.MEDIUM,
            approval_rationale="Plan has moderate risk requiring human review.",
            recommendations=[
                "Review with operations team",
                "Consider phased rollout",
                "Ensure monitoring coverage"
            ]
        )
        
        # Execute PEE cycle (should fail at evaluation requiring human approval)
        result = await ops_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Execute operations requiring human approval"
        )
        
        # Should fail due to human approval requirement
        assert result.success is False
        assert result.current_phase == PEEPhase.FAILED
        assert "human approval" in result.error_message.lower()
    
    async def test_mcp_state_collection_failure_handling(
        self, 
        ops_agent_with_mocks, 
        mock_mcp_state_collector
    ):
        """Test handling of MCP state collection failure."""
        # Setup state collection failure
        mock_mcp_state_collector.collect_cluster_state.side_effect = Exception("MCP servers unavailable")
        
        # Execute PEE cycle (should fail at planning)
        result = await ops_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Analyze cluster state"
        )
        
        # Should fail due to state collection failure
        assert result.success is False
        assert result.current_phase == PEEPhase.FAILED
        assert "Planning failed" in result.error_message


class TestPEECyclePerformanceIntegration:
    """Integration performance tests for PEE cycles."""
    
    @pytest.mark.performance
    async def test_end_to_end_pee_cycle_performance(
        self, 
        ops_agent_with_mocks
    ):
        """Test end-to-end PEE cycle performance."""
        start_time = datetime.now()
        
        result = await ops_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Quick performance analysis"
        )
        
        end_time = datetime.now()
        total_time = (end_time - start_time).total_seconds()
        
        # Should complete within reasonable time
        assert total_time < 5.0, f"PEE cycle took {total_time}s, expected <5.0s"
        assert result.success is True
    
    @pytest.mark.performance
    async def test_concurrent_pee_cycles(
        self, 
        mock_mcp_state_collector, 
        mock_flash_llm_evaluator
    ):
        """Test concurrent PEE cycle execution across multiple agents."""
        async def create_and_execute_agent(agent_class, query):
            agent = agent_class()
            agent.pee_cycle_manager.state_collector = mock_mcp_state_collector
            agent.pee_cycle_manager.flash_evaluator = mock_flash_llm_evaluator
            
            return await agent.pee_cycle_manager.execute_pee_cycle(query)
        
        # Execute multiple agents concurrently
        start_time = datetime.now()
        
        tasks = [
            create_and_execute_agent(OpsAgent, "Analyze performance"),
            create_and_execute_agent(SecurityAgent, "Scan security"),
            create_and_execute_agent(DeploymentAgent, "Deploy application")
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        end_time = datetime.now()
        concurrent_time = (end_time - start_time).total_seconds()
        
        # All should succeed
        successful_results = [r for r in results if not isinstance(r, Exception) and r.success]
        assert len(successful_results) == 3
        
        # Concurrent execution should be efficient
        assert concurrent_time < 10.0, f"Concurrent PEE cycles took {concurrent_time}s, expected <10.0s"


class TestPEECycleStateIntegration:
    """Integration tests for PEE cycle state management."""
    
    async def test_pee_cycle_state_persistence(
        self, 
        ops_agent_with_mocks
    ):
        """Test PEE cycle state persistence and retrieval."""
        # Execute PEE cycle
        result = await ops_agent_with_mocks.pee_cycle_manager.execute_pee_cycle(
            query="Test state persistence"
        )
        
        # Verify state is recorded
        stats = ops_agent_with_mocks.pee_cycle_manager.get_cycle_stats()
        assert stats["total_cycles"] == 1
        
        if result.success:
            assert stats["successful_cycles"] == 1
        
        # Verify recent cycles
        recent = ops_agent_with_mocks.pee_cycle_manager.get_recent_cycles(limit=1)
        assert len(recent) == 1
        assert recent[0]["query"] == "Test state persistence"
    
    async def test_pee_cycle_health_monitoring(
        self, 
        ops_agent_with_mocks
    ):
        """Test PEE cycle health monitoring integration."""
        # Perform health check
        health = await ops_agent_with_mocks.pee_cycle_manager.health_check()
        
        # Should be healthy with mocked components
        assert health["status"] in ["healthy", "degraded"]
        assert health["agent_name"] == "OpsAgent"
        assert "components" in health
        assert "cycle_stats" in health


# Marker for integration tests
pytestmark = pytest.mark.integration