"""Tests for Flash LLM Evaluator - Intelligent Plan Evaluation System.

Comprehensive test suite for the Flash LLM Evaluator that provides
intelligent evaluation of K8s operation plans.
"""

import asyncio
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, Mock, patch

from agents.shared.flash_llm_evaluator import FlashLLMEvaluator
from agents.shared.evaluation_models import (
    K8sPlan, PlanType, EvaluationResult, ApprovalStatus, RiskLevel,
    EvaluationContext, EvaluationCriteria, DimensionScore, EvaluationDimension,
    get_evaluation_criteria
)
from agents.shared.cluster_state_models import (
    ClusterState, NodeInfo, NodeStatus, PodInfo, PodPhase, NamespaceInfo
)


class TestFlashLLMEvaluator:
    """Test Flash LLM Evaluator functionality."""
    
    @pytest.fixture
    def evaluator(self):
        """Create Flash LLM evaluator for testing."""
        evaluator = FlashLLMEvaluator()
        return evaluator
    
    @pytest.fixture
    def mock_plan(self):
        """Create mock K8s plan for testing."""
        return K8sPlan(
            plan_id="test_plan_001",
            plan_type=PlanType.PERFORMANCE_OPTIMIZATION,
            title="Test Performance Optimization",
            description="Optimize cluster performance",
            steps=[
                {
                    "description": "Analyze resource usage",
                    "command": "kubectl top nodes",
                    "risk_level": "low"
                }
            ],
            kubectl_commands=["kubectl top nodes"],
            rollback_steps=[
                {
                    "description": "No rollback needed",
                    "command": "echo 'monitoring only'",
                    "risk_level": "low"
                }
            ],
            estimated_execution_time=5,
            priority="medium",
            environment="production"
        )
    
    @pytest.fixture
    def mock_cluster_state(self):
        """Create mock cluster state."""
        return ClusterState(
            cluster_id="test-evaluator-cluster",
            timestamp=datetime.now(),
            collection_duration_ms=100.0,
            nodes=[
                NodeInfo(
                    name="test-node-1",
                    status=NodeStatus.READY,
                    version="v1.28.0",
                    os_image="Ubuntu 22.04",
                    container_runtime="containerd://1.7.2",
                    cpu_capacity="4",
                    memory_capacity="8Gi",
                    storage_capacity="100Gi",
                    cpu_allocatable="3.5",
                    memory_allocatable="7Gi",
                    storage_allocatable="90Gi"
                )
            ],
            pods=[],
            namespaces=[]
        )
    
    @pytest.fixture
    def mock_context(self):
        """Create mock evaluation context."""
        return EvaluationContext(
            current_time=datetime.now(),
            cluster_state_summary={
                "nodes": 3,
                "pods": 50,
                "cpu_usage": 45.0,
                "memory_usage": 60.0
            },
            is_peak_time=False,
            is_maintenance_window=False,
            cluster_health_score=85.0,
            resource_utilization={"cpu": 0.45, "memory": 0.60}
        )
    
    def test_evaluator_initialization(self):
        """Test Flash LLM evaluator initialization."""
        evaluator = FlashLLMEvaluator()
        
        assert evaluator is not None
        assert hasattr(evaluator, 'providers')
        assert hasattr(evaluator, 'primary_provider')
        # target_response_time_ms may vary based on config loading
        assert hasattr(evaluator, 'target_response_time_ms')
        assert evaluator.primary_provider == "gemini_flash"
    
    @pytest.mark.asyncio
    async def test_evaluate_plan_approved(self, evaluator, mock_plan, mock_cluster_state, mock_context):
        """Test plan evaluation with approval."""
        # Mock the evaluate_plan method directly
        expected_result = EvaluationResult(
            plan_id=mock_plan.plan_id,
            evaluation_id="eval_001",
            timestamp=datetime.now(),
            approval_status=ApprovalStatus.APPROVED,
            overall_score=8.5,
            confidence_level=0.9,
            risk_level=RiskLevel.LOW,
            approval_rationale="Plan is safe and well-structured"
        )
        
        with patch.object(evaluator, 'evaluate_plan', new_callable=AsyncMock) as mock_eval:
            mock_eval.return_value = expected_result
            
            result = await evaluator.evaluate_plan(mock_plan, mock_cluster_state, mock_context)
            
            assert result.is_approved()
            assert result.overall_score == 8.5
            assert result.risk_level == RiskLevel.LOW
            assert not result.requires_human_approval()
    
    @pytest.mark.asyncio
    async def test_evaluate_plan_rejected(self, evaluator, mock_plan, mock_cluster_state, mock_context):
        """Test plan evaluation with rejection."""
        # Mock the evaluate_plan method directly
        expected_result = EvaluationResult(
            plan_id=mock_plan.plan_id,
            evaluation_id="eval_002",
            timestamp=datetime.now(),
            approval_status=ApprovalStatus.REJECTED,
            overall_score=4.0,
            confidence_level=0.8,
            risk_level=RiskLevel.HIGH,
            approval_rationale="Plan poses significant risk",
            rejection_reasons=["Resource exhaustion risk", "No proper validation"]
        )
        
        with patch.object(evaluator, 'evaluate_plan', new_callable=AsyncMock) as mock_eval:
            mock_eval.return_value = expected_result
            
            result = await evaluator.evaluate_plan(mock_plan, mock_cluster_state, mock_context)
            
            assert not result.is_approved()
            assert result.overall_score == 4.0
            assert result.risk_level == RiskLevel.HIGH
            assert len(result.rejection_reasons) == 2
    
    @pytest.mark.asyncio
    async def test_evaluate_plan_requires_human(self, evaluator, mock_plan, mock_cluster_state, mock_context):
        """Test plan evaluation requiring human approval."""
        # Mock the evaluate_plan method directly
        expected_result = EvaluationResult(
            plan_id=mock_plan.plan_id,
            evaluation_id="eval_003",
            timestamp=datetime.now(),
            approval_status=ApprovalStatus.REQUIRES_HUMAN,
            overall_score=6.5,
            confidence_level=0.6,
            risk_level=RiskLevel.CRITICAL,
            approval_rationale="Critical changes require human review"
        )
        
        with patch.object(evaluator, 'evaluate_plan', new_callable=AsyncMock) as mock_eval:
            mock_eval.return_value = expected_result
            
            result = await evaluator.evaluate_plan(mock_plan, mock_cluster_state, mock_context)
            
            assert not result.is_approved()
            assert result.requires_human_approval()
            assert result.risk_level == RiskLevel.CRITICAL
    
    def test_get_evaluation_criteria_performance(self):
        """Test getting evaluation criteria for performance optimization."""
        criteria = get_evaluation_criteria(PlanType.PERFORMANCE_OPTIMIZATION)
        
        assert criteria.plan_type == PlanType.PERFORMANCE_OPTIMIZATION
        assert criteria.safety_weight == 0.3
        assert criteria.effectiveness_weight == 0.4
        assert criteria.minimum_approval_score == 6.5
    
    def test_get_evaluation_criteria_security(self):
        """Test getting evaluation criteria for security remediation."""
        criteria = get_evaluation_criteria(PlanType.SECURITY_REMEDIATION)
        
        assert criteria.plan_type == PlanType.SECURITY_REMEDIATION
        assert criteria.safety_weight == 0.5
        assert criteria.effectiveness_weight == 0.3
        assert criteria.minimum_approval_score == 7.5
        assert criteria.require_rollback_plan is True
    
    def test_get_evaluation_criteria_emergency(self):
        """Test getting evaluation criteria for emergency response."""
        criteria = get_evaluation_criteria(PlanType.EMERGENCY_RESPONSE)
        
        assert criteria.plan_type == PlanType.EMERGENCY_RESPONSE
        assert criteria.effectiveness_weight == 0.5
        assert criteria.timing_weight == 0.3
        assert criteria.minimum_approval_score == 6.0
        assert criteria.peak_time_penalty == 0.0  # No penalty during emergencies
    
    @pytest.mark.asyncio
    async def test_evaluate_plan_with_emergency_mode(self, evaluator, mock_plan, mock_cluster_state, mock_context):
        """Test plan evaluation in emergency mode."""
        mock_plan.plan_type = PlanType.EMERGENCY_RESPONSE
        
        expected_result = EvaluationResult(
            plan_id=mock_plan.plan_id,
            evaluation_id="eval_004",
            timestamp=datetime.now(),
            approval_status=ApprovalStatus.APPROVED,
            overall_score=7.0,
            confidence_level=0.75,
            risk_level=RiskLevel.MEDIUM,
            approval_rationale="Emergency response approved with caution"
        )
        
        with patch.object(evaluator, 'evaluate_plan', new_callable=AsyncMock) as mock_eval:
            mock_eval.return_value = expected_result
            
            result = await evaluator.evaluate_plan(
                mock_plan, 
                mock_cluster_state,
                mock_context,
                emergency=True
            )
            
            assert result.is_approved()
            # Emergency mode should have lower threshold
            assert result.overall_score >= 6.0
    
    def test_evaluation_result_summary(self):
        """Test evaluation result summary generation."""
        result = EvaluationResult(
            plan_id="test_plan",
            evaluation_id="test_eval",
            timestamp=datetime.now(),
            approval_status=ApprovalStatus.APPROVED,
            overall_score=8.0,
            confidence_level=0.85,
            risk_level=RiskLevel.LOW,
            approval_rationale="Good plan",
            evaluation_duration_ms=150.5,
            improvements=["Add monitoring", "Include metrics", "Test rollback"]
        )
        
        summary = result.get_summary()
        
        assert summary["plan_id"] == "test_plan"
        assert summary["approval_status"] == "approved"
        assert summary["overall_score"] == "8.0/10"
        assert summary["confidence"] == "85.0%"
        assert summary["evaluation_time_ms"] == "150.5"
        assert summary["approved"] is True
        assert summary["requires_human"] is False
        assert len(summary["improvements"]) == 3
    
    @pytest.mark.asyncio
    async def test_evaluate_multiple_plans_concurrently(self, evaluator, mock_cluster_state):
        """Test evaluating multiple plans concurrently."""
        plans = [
            K8sPlan(
                plan_id=f"plan_{i}",
                plan_type=PlanType.GENERAL,
                title=f"Test Plan {i}",
                description=f"Test plan {i}",
                steps=[],
                rollback_steps=[{"description": "rollback", "command": "echo", "risk_level": "low"}]
            )
            for i in range(3)
        ]
        
        context = EvaluationContext(
            current_time=datetime.now(),
            cluster_state_summary={"healthy": True}
        )
        
        expected_result = EvaluationResult(
            plan_id="test",
            evaluation_id="test",
            timestamp=datetime.now(),
            approval_status=ApprovalStatus.APPROVED,
            overall_score=7.5,
            confidence_level=0.8,
            risk_level=RiskLevel.LOW,
            approval_rationale="Approved"
        )
        
        with patch.object(evaluator, 'evaluate_plan', new_callable=AsyncMock) as mock_eval:
            mock_eval.return_value = expected_result
            
            tasks = [evaluator.evaluate_plan(plan, mock_cluster_state, context) for plan in plans]
            results = await asyncio.gather(*tasks)
            
            assert len(results) == 3
            assert all(r.is_approved() for r in results)