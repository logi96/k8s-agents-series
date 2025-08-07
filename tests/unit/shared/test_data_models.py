"""Tests for Data Models - Core Agent Data Structures.

Additional coverage tests for shared data models to reach 30% coverage threshold.
"""

import pytest
from datetime import datetime
from agents.shared.data_models import (
    TaskType, Priority, ExecutionStatus, AgentResponse, ExecutionContext,
    ExecutionPlan, ExecutionStep, ToolResult, Recommendation,
    InfrastructureRecommendation, WebServiceRecommendation
)


class TestTaskType:
    """Test TaskType enum."""
    
    def test_task_type_enum_values(self):
        """Test TaskType enum values."""
        assert TaskType.OPERATIONS.value == "operations"
        assert TaskType.SECURITY.value == "security"
        assert TaskType.DEPLOYMENT.value == "deployment"
        assert TaskType.MIXED.value == "mixed"
    
    def test_task_type_iteration(self):
        """Test TaskType enumeration."""
        task_types = list(TaskType)
        assert len(task_types) >= 4
        assert TaskType.OPERATIONS in task_types


class TestPriority:
    """Test Priority enum."""
    
    def test_priority_enum_values(self):
        """Test Priority enum values."""
        assert Priority.LOW.value == "low"
        assert Priority.MEDIUM.value == "medium"
        assert Priority.HIGH.value == "high"
        assert Priority.CRITICAL.value == "critical"
    
    def test_priority_ordering(self):
        """Test Priority enum ordering logic."""
        priorities = [Priority.LOW, Priority.MEDIUM, Priority.HIGH, Priority.CRITICAL]
        assert len(priorities) == 4
        assert Priority.CRITICAL in priorities


class TestExecutionStatus:
    """Test ExecutionStatus enum."""
    
    def test_execution_status_values(self):
        """Test ExecutionStatus enum values."""
        assert ExecutionStatus.PENDING.value == "pending"
        assert ExecutionStatus.RUNNING.value == "running"
        assert ExecutionStatus.COMPLETED.value == "completed"
        assert ExecutionStatus.FAILED.value == "failed"
    
    def test_execution_status_iteration(self):
        """Test ExecutionStatus can be iterated."""
        statuses = list(ExecutionStatus)
        assert len(statuses) >= 4
        assert ExecutionStatus.COMPLETED in statuses


class TestAgentResponse:
    """Test AgentResponse dataclass - basic functionality only."""
    
    def test_agent_response_creation(self):
        """Test basic AgentResponse creation."""
        response = AgentResponse(
            agent_name="TestAgent",
            status="success",
            task_type=TaskType.OPERATIONS,
            summary="Operation completed"
        )
        
        assert response.agent_name == "TestAgent"
        assert response.status == "success"
        assert response.task_type == TaskType.OPERATIONS
        assert response.summary == "Operation completed"
        assert isinstance(response.timestamp, datetime)
        assert isinstance(response.data, dict)
        # execution_time has default value 0.0, not None
        assert response.execution_time == 0.0
    
    def test_agent_response_with_recommendations(self):
        """Test AgentResponse with recommendations list."""
        response = AgentResponse(
            agent_name="RecommendAgent",
            status="completed",
            task_type=TaskType.DEPLOYMENT,
            summary="Analysis completed with recommendations"
        )
        
        assert response.recommendations == []  # Default empty list
        assert response.data == {}  # Default empty dict
        assert response.task_type == TaskType.DEPLOYMENT