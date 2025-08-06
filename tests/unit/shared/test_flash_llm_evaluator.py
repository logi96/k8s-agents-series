"""Tests for Flash LLM Evaluator - Intelligent Plan Safety and Effectiveness Evaluation.

Comprehensive test suite for the Flash LLM evaluator that provides rapid,
intelligent evaluation of K8s plans for safety, effectiveness, and business impact.
"""

import asyncio
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, Mock, patch
from typing import Dict, Any

from agents.shared.flash_llm_evaluator import (
    FlashLLMEvaluator,
    LLMProvider,
    EvaluationCriteria,
    get_flash_evaluator
)
from agents.shared.evaluation_models import (
    K8sPlan,
    PlanType,
    EvaluationResult,
    ApprovalStatus,
    RiskLevel,
    TaskComplexity,
    EvaluationCriteria
)
from agents.shared.cluster_state_models import ClusterState, NodeInfo, PodInfo, NamespaceInfo, PodPhase, NodeStatus


class TestFlashLLMEvaluator:
    """Test Flash LLM evaluator functionality."""
    
    @pytest.fixture
    def mock_llm_client(self):
        """Create mock LLM client for testing."""
        client = Mock()
        client.generate_response = AsyncMock()
        client.health_check = AsyncMock(return_value={"status": "healthy"})
        return client
    
    @pytest.fixture
    def sample_evaluation_response(self):
        """Sample LLM evaluation response."""
        return {
            "evaluation_result": {
                "approval_status": "APPROVED",
                "overall_score": 0.85,
                "risk_level": "LOW",
                "approval_rationale": "Plan is safe and well-structured with appropriate resource targeting.",
                "safety_assessment": {
                    "command_safety": 0.9,
                    "resource_impact": 0.8,
                    "rollback_available": 0.95,
                    "security_compliance": 0.85
                },
                "effectiveness_assessment": {
                    "goal_alignment": 0.9,
                    "resource_efficiency": 0.8,
                    "execution_feasibility": 0.85,
                    "monitoring_coverage": 0.75
                },
                "business_impact_assessment": {
                    "service_disruption_risk": 0.1,
                    "performance_impact": 0.2,
                    "cost_implications": 0.15,
                    "compliance_risk": 0.05
                },
                "recommendations": [
                    "Monitor execution progress closely",
                    "Verify resource availability before execution",
                    "Set up rollback triggers for failure scenarios"
                ],
                "warnings": [
                    "High resource usage detected on target nodes"
                ]
            }
        }
    
    @pytest.fixture
    def sample_k8s_plan(self):
        """Sample K8s plan for testing."""
        return K8sPlan(
            plan_id="test_plan_001",
            plan_type=PlanType.PERFORMANCE,
            title="Performance Optimization Plan",
            description="Optimize cluster performance by analyzing resource usage and scaling policies",
            target_resources=["deployment/frontend", "deployment/backend"],
            affected_namespaces=["production"],
            estimated_execution_time=300,
            steps=[
                {
                    "description": "Analyze current resource usage",
                    "command": "kubectl top pods --namespace=production",
                    "risk_level": "low"
                },
                {
                    "description": "Check horizontal pod autoscaler status",
                    "command": "kubectl get hpa --namespace=production",
                    "risk_level": "low"
                },
                {
                    "description": "Optimize HPA settings",
                    "command": "kubectl patch hpa frontend-hpa --patch='{\"spec\":{\"targetCPUUtilizationPercentage\":70}}'",
                    "risk_level": "medium"
                }
            ],
            kubectl_commands=[
                "kubectl top pods --namespace=production",
                "kubectl get hpa --namespace=production",
                "kubectl patch hpa frontend-hpa --patch='{\"spec\":{\"targetCPUUtilizationPercentage\":70}}'"
            ],
            rollback_steps=[
                {
                    "description": "Restore original HPA settings",
                    "command": "kubectl patch hpa frontend-hpa --patch='{\"spec\":{\"targetCPUUtilizationPercentage\":80}}'",
                    "risk_level": "low"
                }
            ],
            business_context={
                "objective": "performance_optimization",
                "priority": "medium",
                "service_impact": "minimal"
            },
            technical_context={
                "cluster_health": True,
                "resource_availability": "sufficient",
                "current_load": "moderate"
            },
            priority="medium"
        )
    
    @pytest.fixture
    def sample_cluster_state(self):
        """Sample cluster state for testing."""
        return ClusterState(
            timestamp=datetime.now(),
            nodes=[
                NodeInfo(
                    name="prod-node-1",
                    status=NodeStatus.READY,
                    cpu_capacity="8000m",
                    memory_capacity="16Gi",
                    labels={"node-type": "production", "zone": "us-west-1a"}
                ),
                NodeInfo(
                    name="prod-node-2",
                    status=NodeStatus.READY,
                    cpu_capacity="8000m",
                    memory_capacity="16Gi",
                    labels={"node-type": "production", "zone": "us-west-1b"}
                )
            ],
            pods=[
                PodInfo(
                    name="frontend-pod-1",
                    namespace="production",
                    phase=PodPhase.RUNNING,
                    node_name="prod-node-1",
                    labels={"app": "frontend", "version": "v1.2.0"}
                ),
                PodInfo(
                    name="backend-pod-1",
                    namespace="production",
                    phase=PodPhase.RUNNING,
                    node_name="prod-node-2",
                    labels={"app": "backend", "version": "v2.1.0"}
                )
            ],
            namespaces=[
                NamespaceInfo(name="production", labels={"env": "prod", "tier": "critical"})
            ]
        )
    
    @pytest.fixture
    async def flash_evaluator(self, mock_llm_client):
        """Create Flash LLM evaluator with mocked LLM client."""
        evaluator = FlashLLMEvaluator()
        
        # Inject mock LLM clients
        evaluator.llm_clients[LLMProvider.CLAUDE_HAIKU] = mock_llm_client
        evaluator.llm_clients[LLMProvider.GPT_4O_MINI] = mock_llm_client
        
        return evaluator
    
    async def test_flash_evaluator_initialization(self):
        """Test Flash LLM evaluator initialization."""
        evaluator = FlashLLMEvaluator()
        
        assert evaluator.primary_provider == LLMProvider.CLAUDE_HAIKU
        assert evaluator.fallback_provider == LLMProvider.GPT_4O_MINI
        assert evaluator.evaluation_timeout_seconds == 30.0
        assert evaluator.safety_threshold == 0.7
        assert evaluator.effectiveness_threshold == 0.6
        assert evaluator.emergency_auto_approve_threshold == 0.8
        assert len(evaluator.llm_clients) == 0
        assert evaluator.total_evaluations == 0
        assert evaluator.successful_evaluations == 0
    
    async def test_evaluate_plan_success(
        self, 
        flash_evaluator, 
        sample_k8s_plan, 
        sample_cluster_state, 
        sample_evaluation_response
    ):
        """Test successful plan evaluation."""
        # Setup mock LLM response
        flash_evaluator.llm_clients[LLMProvider.CLAUDE_HAIKU].generate_response.return_value = sample_evaluation_response
        
        # Evaluate plan
        result = await flash_evaluator.evaluate_plan(
            plan=sample_k8s_plan,
            cluster_state=sample_cluster_state,
            emergency=False
        )
        
        # Verify evaluation result
        assert isinstance(result, EvaluationResult)
        assert result.plan_id == "test_plan_001"
        assert result.approval_status == ApprovalStatus.APPROVED
        assert result.overall_score == 0.85
        assert result.risk_level == RiskLevel.LOW
        assert result.is_approved()
        assert not result.requires_human_approval()
        
        # Verify assessment scores
        assert result.safety_assessment.command_safety == 0.9
        assert result.effectiveness_assessment.goal_alignment == 0.9
        assert result.business_impact_assessment.service_disruption_risk == 0.1
        
        # Verify recommendations and warnings
        assert len(result.recommendations) == 3
        assert len(result.warnings) == 1
        assert "Monitor execution progress" in result.recommendations[0]
        
        # Verify evaluator statistics
        assert flash_evaluator.total_evaluations == 1
        assert flash_evaluator.successful_evaluations == 1
    
    async def test_evaluate_plan_rejection(
        self, 
        flash_evaluator, 
        sample_k8s_plan, 
        sample_cluster_state
    ):
        """Test plan evaluation with rejection."""
        # Setup mock LLM response for rejected plan
        rejection_response = {
            "evaluation_result": {
                "approval_status": "REJECTED",
                "overall_score": 0.45,
                "risk_level": "HIGH",
                "approval_rationale": "Plan contains unsafe operations with insufficient rollback mechanisms.",
                "safety_assessment": {
                    "command_safety": 0.3,
                    "resource_impact": 0.6,
                    "rollback_available": 0.4,
                    "security_compliance": 0.5
                },
                "effectiveness_assessment": {
                    "goal_alignment": 0.7,
                    "resource_efficiency": 0.4,
                    "execution_feasibility": 0.3,
                    "monitoring_coverage": 0.5
                },
                "business_impact_assessment": {
                    "service_disruption_risk": 0.8,
                    "performance_impact": 0.7,
                    "cost_implications": 0.3,
                    "compliance_risk": 0.6
                },
                "recommendations": [
                    "Add comprehensive rollback steps",
                    "Reduce scope to minimize risk",
                    "Implement staging environment testing first"
                ],
                "warnings": [
                    "High risk operations detected",
                    "Insufficient rollback coverage"
                ]
            }
        }
        
        flash_evaluator.llm_clients[LLMProvider.CLAUDE_HAIKU].generate_response.return_value = rejection_response
        
        # Evaluate plan
        result = await flash_evaluator.evaluate_plan(
            plan=sample_k8s_plan,
            cluster_state=sample_cluster_state
        )
        
        # Verify rejection
        assert result.approval_status == ApprovalStatus.REJECTED
        assert result.overall_score == 0.45
        assert result.risk_level == RiskLevel.HIGH
        assert not result.is_approved()
        assert not result.requires_human_approval()
        
        # Verify low safety scores
        assert result.safety_assessment.command_safety == 0.3
        assert result.business_impact_assessment.service_disruption_risk == 0.8
        
        # Verify rejection recommendations
        assert "Add comprehensive rollback steps" in result.recommendations[0]
        assert len(result.warnings) == 2
    
    async def test_evaluate_plan_human_approval_required(
        self, 
        flash_evaluator, 
        sample_k8s_plan, 
        sample_cluster_state
    ):
        """Test plan evaluation requiring human approval."""
        # Setup mock LLM response for human approval required
        human_approval_response = {
            "evaluation_result": {
                "approval_status": "HUMAN_APPROVAL_REQUIRED",
                "overall_score": 0.65,
                "risk_level": "MEDIUM",
                "approval_rationale": "Plan has moderate risk and potential business impact requiring human review.",
                "safety_assessment": {
                    "command_safety": 0.7,
                    "resource_impact": 0.6,
                    "rollback_available": 0.8,
                    "security_compliance": 0.7
                },
                "effectiveness_assessment": {
                    "goal_alignment": 0.8,
                    "resource_efficiency": 0.6,
                    "execution_feasibility": 0.7,  
                    "monitoring_coverage": 0.6
                },
                "business_impact_assessment": {
                    "service_disruption_risk": 0.4,
                    "performance_impact": 0.5,
                    "cost_implications": 0.6,
                    "compliance_risk": 0.3
                },
                "recommendations": [
                    "Review with operations team before execution",
                    "Consider phased rollout approach",
                    "Ensure monitoring is in place"
                ],
                "warnings": [
                    "Moderate business impact expected",
                    "Consider peak traffic timing"
                ]
            }
        }
        
        flash_evaluator.llm_clients[LLMProvider.CLAUDE_HAIKU].generate_response.return_value = human_approval_response
        
        # Evaluate plan
        result = await flash_evaluator.evaluate_plan(
            plan=sample_k8s_plan,
            cluster_state=sample_cluster_state
        )
        
        # Verify human approval requirement
        assert result.approval_status == ApprovalStatus.HUMAN_APPROVAL_REQUIRED
        assert result.overall_score == 0.65
        assert result.risk_level == RiskLevel.MEDIUM
        assert not result.is_approved()
        assert result.requires_human_approval()
        
        # Verify moderate scores
        assert result.safety_assessment.command_safety == 0.7
        assert result.business_impact_assessment.service_disruption_risk == 0.4
    
    async def test_evaluate_plan_emergency_mode(
        self, 
        flash_evaluator, 
        sample_k8s_plan, 
        sample_cluster_state,
        sample_evaluation_response
    ):
        """Test plan evaluation in emergency mode."""
        flash_evaluator.llm_clients[LLMProvider.CLAUDE_HAIKU].generate_response.return_value = sample_evaluation_response
        
        # Evaluate in emergency mode
        result = await flash_evaluator.evaluate_plan(
            plan=sample_k8s_plan,
            cluster_state=sample_cluster_state,
            emergency=True
        )
        
        # Verify emergency evaluation
        assert result.emergency_evaluation is True
        assert result.is_approved()  # Should approve high-scoring plans in emergency
        
        # Verify LLM was called with emergency context
        call_args = flash_evaluator.llm_clients[LLMProvider.CLAUDE_HAIKU].generate_response.call_args
        assert "emergency" in call_args[0][0].lower()  # Emergency should be in prompt
    
    async def test_evaluate_plan_fallback_provider(
        self, 
        flash_evaluator, 
        sample_k8s_plan, 
        sample_cluster_state,
        sample_evaluation_response
    ):
        """Test fallback to secondary LLM provider."""
        # Setup primary provider failure
        flash_evaluator.llm_clients[LLMProvider.CLAUDE_HAIKU].generate_response.side_effect = Exception("Primary LLM unavailable")
        
        # Setup fallback provider success
        flash_evaluator.llm_clients[LLMProvider.GPT_4O_MINI].generate_response.return_value = sample_evaluation_response
        
        # Evaluate plan (should fallback)
        result = await flash_evaluator.evaluate_plan(
            plan=sample_k8s_plan,
            cluster_state=sample_cluster_state
        )
        
        # Verify successful evaluation with fallback
        assert result.is_approved()
        assert result.overall_score == 0.85
        
        # Verify both providers were called
        assert flash_evaluator.llm_clients[LLMProvider.CLAUDE_HAIKU].generate_response.called
        assert flash_evaluator.llm_clients[LLMProvider.GPT_4O_MINI].generate_response.called
    
    async def test_evaluate_plan_timeout(
        self, 
        flash_evaluator, 
        sample_k8s_plan, 
        sample_cluster_state
    ):
        """Test evaluation timeout handling."""
        # Set short timeout for testing
        original_timeout = flash_evaluator.evaluation_timeout_seconds
        flash_evaluator.evaluation_timeout_seconds = 0.1  # 100ms
        
        try:
            # Setup slow LLM response
            async def slow_response(prompt):
                await asyncio.sleep(0.2)  # Longer than timeout
                return {"evaluation_result": {"approval_status": "APPROVED"}}
            
            flash_evaluator.llm_clients[LLMProvider.CLAUDE_HAIKU].generate_response = slow_response
            flash_evaluator.llm_clients[LLMProvider.GPT_4O_MINI].generate_response = slow_response
            
            # Evaluation should timeout and return conservative result
            result = await flash_evaluator.evaluate_plan(
                plan=sample_k8s_plan,
                cluster_state=sample_cluster_state
            )
            
            # Should get conservative evaluation result
            assert result.approval_status == ApprovalStatus.HUMAN_APPROVAL_REQUIRED
            assert result.overall_score <= 0.5  # Conservative score
            assert "timeout" in result.approval_rationale.lower()
            
        finally:
            # Restore original timeout
            flash_evaluator.evaluation_timeout_seconds = original_timeout
    
    async def test_evaluate_plan_different_plan_types(
        self, 
        flash_evaluator, 
        sample_cluster_state,
        sample_evaluation_response
    ):
        """Test evaluation of different plan types."""
        flash_evaluator.llm_clients[LLMProvider.CLAUDE_HAIKU].generate_response.return_value = sample_evaluation_response
        
        plan_types = [
            PlanType.PERFORMANCE,
            PlanType.COST_OPTIMIZATION,
            PlanType.SECURITY,
            PlanType.DEPLOYMENT,
            PlanType.ROLLBACK,
            PlanType.TROUBLESHOOTING,
            PlanType.GENERAL
        ]
        
        for plan_type in plan_types:
            plan = K8sPlan(
                plan_id=f"test_{plan_type.value}",
                plan_type=plan_type,
                title=f"{plan_type.value.title()} Plan",
                description=f"Test {plan_type.value} plan",
                steps=[{"description": "Test step", "command": "kubectl get nodes"}]
            )
            
            result = await flash_evaluator.evaluate_plan(
                plan=plan,
                cluster_state=sample_cluster_state
            )
            
            assert result.plan_id == f"test_{plan_type.value}"
            assert result.is_approved()  # All should pass with good mock response
    
    def test_evaluation_criteria_creation(self):
        """Test evaluation criteria objects creation."""
        criteria = EvaluationCriteria(
            safety_weight=0.4,
            effectiveness_weight=0.35,
            business_impact_weight=0.25,
            minimum_overall_score=0.7,
            emergency_auto_approve_threshold=0.8
        )
        
        assert criteria.safety_weight == 0.4
        assert criteria.effectiveness_weight == 0.35
        assert criteria.business_impact_weight == 0.25
        assert criteria.get_total_weight() == 1.0
    
    def test_llm_provider_enum(self):
        """Test LLM provider enumeration."""
        assert LLMProvider.CLAUDE_HAIKU == "claude-3-haiku"
        assert LLMProvider.CLAUDE_SONNET == "claude-3-sonnet"
        assert LLMProvider.GPT_4O_MINI == "gpt-4o-mini"
        assert LLMProvider.GPT_4O == "gpt-4o"
        assert LLMProvider.GEMINI_FLASH == "gemini-1.5-flash"
    
    def test_evaluation_statistics(self, flash_evaluator):
        """Test evaluation statistics tracking."""
        # Simulate evaluation history
        flash_evaluator.total_evaluations = 50
        flash_evaluator.successful_evaluations = 47
        flash_evaluator.average_evaluation_time_ms = 425.3
        
        stats = flash_evaluator.get_evaluation_stats()
        
        assert stats["total_evaluations"] == 50
        assert stats["successful_evaluations"] == 47
        assert stats["success_rate"] == "94.0%"
        assert stats["average_evaluation_time_ms"] == "425.3"
        assert stats["primary_provider"] == "claude-3-haiku"
        assert stats["fallback_provider"] == "gpt-4o-mini"
    
    async def test_health_check(self, flash_evaluator):
        """Test Flash LLM evaluator health check."""
        # Setup mock health responses
        flash_evaluator.llm_clients[LLMProvider.CLAUDE_HAIKU].health_check.return_value = {"status": "healthy"}
        flash_evaluator.llm_clients[LLMProvider.GPT_4O_MINI].health_check.return_value = {"status": "healthy"}
        
        health = await flash_evaluator.health_check()
        
        assert health["status"] == "healthy"
        assert health["component"] == "FlashLLMEvaluator"
        assert health["primary_provider_status"] == "healthy"
        assert health["fallback_provider_status"] == "healthy"
        assert health["total_evaluations"] == 0
        assert health["ready"] is True
    
    async def test_health_check_unhealthy(self, flash_evaluator):
        """Test health check with unhealthy providers."""
        # Setup unhealthy providers
        flash_evaluator.llm_clients[LLMProvider.CLAUDE_HAIKU].health_check.return_value = {"status": "unhealthy"}
        flash_evaluator.llm_clients[LLMProvider.GPT_4O_MINI].health_check.return_value = {"status": "degraded"}
        
        health = await flash_evaluator.health_check()
        
        assert health["status"] == "degraded"
        assert health["primary_provider_status"] == "unhealthy"
        assert health["fallback_provider_status"] == "degraded"
    
    async def test_get_flash_evaluator_singleton(self):
        """Test singleton Flash evaluator instance."""
        # Get evaluator instances
        evaluator1 = get_flash_evaluator()
        evaluator2 = get_flash_evaluator()
        
        # Should be the same instance
        assert evaluator1 is evaluator2
        assert isinstance(evaluator1, FlashLLMEvaluator)


class TestEvaluationModels:
    """Test evaluation model classes."""
    
    def test_evaluation_result_approval_methods(self):
        """Test evaluation result approval methods."""
        # Test approved result
        approved_result = EvaluationResult(
            evaluation_id="test_001",
            plan_id="plan_001",
            approval_status=ApprovalStatus.APPROVED,
            overall_score=0.85,
            risk_level=RiskLevel.LOW,
            approval_rationale="Plan is safe and effective"
        )
        
        assert approved_result.is_approved()
        assert not approved_result.requires_human_approval()
        
        # Test human approval required
        human_approval_result = EvaluationResult(
            evaluation_id="test_002",
            plan_id="plan_002",
            approval_status=ApprovalStatus.HUMAN_APPROVAL_REQUIRED,
            overall_score=0.65,
            risk_level=RiskLevel.MEDIUM,
            approval_rationale="Moderate risk requires review"
        )
        
        assert not human_approval_result.is_approved()
        assert human_approval_result.requires_human_approval()
        
        # Test rejected result
        rejected_result = EvaluationResult(
            evaluation_id="test_003",
            plan_id="plan_003",
            approval_status=ApprovalStatus.REJECTED,
            overall_score=0.35,
            risk_level=RiskLevel.HIGH,
            approval_rationale="Plan is too risky"
        )
        
        assert not rejected_result.is_approved()
        assert not rejected_result.requires_human_approval()
    
    def test_task_complexity_enum(self):
        """Test task complexity enumeration."""
        assert TaskComplexity.SIMPLE == "simple"
        assert TaskComplexity.MODERATE == "moderate"
        assert TaskComplexity.COMPLEX == "complex"
        assert TaskComplexity.CRITICAL == "critical"


# Integration tests
class TestFlashLLMEvaluatorIntegration:
    """Integration tests for Flash LLM evaluator."""
    
    @pytest.mark.integration
    async def test_real_llm_integration(self):
        """Test integration with real LLM providers (if available)."""
        # This test would require actual LLM API access
        # Skip if not in integration test environment
        pytest.skip("Requires real LLM API access for integration testing")
    
    async def test_evaluation_prompt_generation(self, flash_evaluator, sample_k8s_plan, sample_cluster_state):
        """Test evaluation prompt generation."""
        # Mock LLM client to capture prompt
        captured_prompt = None
        
        async def capture_prompt(prompt):
            nonlocal captured_prompt
            captured_prompt = prompt
            return {
                "evaluation_result": {
                    "approval_status": "APPROVED",
                    "overall_score": 0.8,
                    "risk_level": "LOW",
                    "approval_rationale": "Test evaluation"
                }
            }
        
        flash_evaluator.llm_clients[LLMProvider.CLAUDE_HAIKU].generate_response = capture_prompt
        
        # Evaluate plan to capture prompt
        await flash_evaluator.evaluate_plan(
            plan=sample_k8s_plan,
            cluster_state=sample_cluster_state
        )
        
        # Verify prompt contains essential information
        assert captured_prompt is not None
        assert "Performance Optimization Plan" in captured_prompt
        assert "production" in captured_prompt
        assert "kubectl" in captured_prompt
        assert "safety" in captured_prompt.lower()
        assert "effectiveness" in captured_prompt.lower()
        assert "business impact" in captured_prompt.lower()


# Performance tests
class TestFlashLLMEvaluatorPerformance:
    """Performance tests for Flash LLM evaluator."""
    
    @pytest.mark.performance
    async def test_evaluation_speed(
        self, 
        flash_evaluator, 
        sample_k8s_plan, 
        sample_cluster_state,
        sample_evaluation_response
    ):
        """Test evaluation speed performance."""
        # Setup fast mock response
        flash_evaluator.llm_clients[LLMProvider.CLAUDE_HAIKU].generate_response.return_value = sample_evaluation_response
        
        # Measure evaluation time
        start_time = datetime.now()
        result = await flash_evaluator.evaluate_plan(
            plan=sample_k8s_plan,
            cluster_state=sample_cluster_state
        )
        end_time = datetime.now()
        
        evaluation_time = (end_time - start_time).total_seconds()
        
        # Should be fast with mocked LLM
        assert evaluation_time < 0.5, f"Evaluation took {evaluation_time}s, expected <0.5s"
        assert result.is_approved()
    
    @pytest.mark.performance
    async def test_concurrent_evaluations(
        self, 
        sample_cluster_state,
        sample_evaluation_response
    ):
        """Test concurrent evaluation performance."""
        async def evaluate_plan():
            evaluator = FlashLLMEvaluator()
            mock_client = Mock()
            mock_client.generate_response = AsyncMock(return_value=sample_evaluation_response)
            evaluator.llm_clients[LLMProvider.CLAUDE_HAIKU] = mock_client
            
            plan = K8sPlan(
                plan_id="concurrent_test",
                plan_type=PlanType.GENERAL,
                title="Concurrent Test Plan",
                description="Test plan for concurrent evaluation",
                steps=[{"description": "Test step", "command": "kubectl get nodes"}]
            )
            
            return await evaluator.evaluate_plan(plan, sample_cluster_state)
        
        # Execute multiple evaluations concurrently
        start_time = datetime.now()
        tasks = [evaluate_plan() for _ in range(10)]
        results = await asyncio.gather(*tasks)
        end_time = datetime.now()
        
        concurrent_time = (end_time - start_time).total_seconds()
        
        # All should succeed
        assert all(result.is_approved() for result in results)
        
        # Concurrent evaluation should be efficient
        assert concurrent_time < 2.0, f"Concurrent evaluations took {concurrent_time}s, expected <2.0s"
    
    @pytest.mark.performance
    async def test_large_plan_evaluation(
        self, 
        flash_evaluator, 
        sample_cluster_state,
        sample_evaluation_response
    ):
        """Test evaluation performance with large plans."""
        # Create large plan with many steps
        large_plan = K8sPlan(
            plan_id="large_plan_test",
            plan_type=PlanType.GENERAL,
            title="Large Plan Performance Test",
            description="Large plan with many steps for performance testing",
            steps=[
                {
                    "description": f"Step {i}: Process resource {i}",
                    "command": f"kubectl get resource-{i} --namespace=test-{i}",
                    "risk_level": "low"
                }
                for i in range(100)  # 100 steps
            ],
            kubectl_commands=[f"kubectl get resource-{i}" for i in range(100)],
            target_resources=[f"resource-{i}" for i in range(50)],
            affected_namespaces=[f"namespace-{i}" for i in range(10)]
        )
        
        flash_evaluator.llm_clients[LLMProvider.CLAUDE_HAIKU].generate_response.return_value = sample_evaluation_response
        
        # Measure evaluation time for large plan
        start_time = datetime.now()
        result = await flash_evaluator.evaluate_plan(
            plan=large_plan,
            cluster_state=sample_cluster_state
        )
        end_time = datetime.now()
        
        evaluation_time = (end_time - start_time).total_seconds()
        
        # Should handle large plans efficiently
        assert evaluation_time < 1.0, f"Large plan evaluation took {evaluation_time}s, expected <1.0s"
        assert result.is_approved()
        assert result.plan_id == "large_plan_test"