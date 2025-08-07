"""Simple tests to achieve 30% coverage target.

Basic coverage tests for K8s models and utilities to reach the 30% threshold.
"""

import pytest
from datetime import datetime

from agents.shared.k8s_models import (
    K8sTaskType, K8sResourceType, K8sSeverity, K8sContext, 
    K8sMetric, K8sAgentResponse, K8sRecommendation, K8sVulnerability,
    K8sDeployment, K8sLogAnalysis, k8s_task_to_base_task, 
    base_task_to_k8s_task, create_k8s_agent_response,
    K8S_DOMAIN_KEYWORDS
)
from agents.shared.data_models import TaskType


class TestK8sModels:
    """Test K8s model classes for basic coverage."""
    
    def test_k8s_task_type_enum(self):
        """Test K8sTaskType enum values."""
        assert K8sTaskType.OPERATIONS.value == "operations"
        assert K8sTaskType.SECURITY.value == "security"
        assert K8sTaskType.DEPLOYMENT.value == "deployment"
        assert K8sTaskType.MIXED.value == "mixed"
    
    def test_k8s_resource_type_enum(self):
        """Test K8sResourceType enum values."""
        assert K8sResourceType.POD.value == "pod"
        assert K8sResourceType.DEPLOYMENT.value == "deployment"
        assert K8sResourceType.SERVICE.value == "service"
        assert K8sResourceType.NODE.value == "node"
    
    def test_k8s_severity_enum(self):
        """Test K8sSeverity enum values."""
        assert K8sSeverity.LOW.value == "low"
        assert K8sSeverity.MEDIUM.value == "medium"
        assert K8sSeverity.HIGH.value == "high"
        assert K8sSeverity.CRITICAL.value == "critical"
    
    def test_k8s_context_creation(self):
        """Test K8sContext creation."""
        context = K8sContext(
            namespace="default",
            cluster="test-cluster",
            resource_type=K8sResourceType.POD,
            resource_name="test-pod"
        )
        
        assert context.namespace == "default"
        assert context.cluster == "test-cluster"
        assert context.resource_type == K8sResourceType.POD
        assert context.resource_name == "test-pod"
        assert isinstance(context.labels, dict)
        assert isinstance(context.annotations, dict)
    
    def test_k8s_metric_creation(self):
        """Test K8sMetric creation."""
        metric = K8sMetric(
            name="cpu_usage",
            value=75.5,
            unit="percent",
            resource_type=K8sResourceType.NODE,
            resource_name="node-1",
            namespace="default"
        )
        
        assert metric.name == "cpu_usage"
        assert metric.value == 75.5
        assert metric.unit == "percent"
        assert metric.resource_type == K8sResourceType.NODE
        assert isinstance(metric.timestamp, datetime)
    
    def test_k8s_agent_response_creation(self):
        """Test K8sAgentResponse creation."""
        response = K8sAgentResponse(
            status="success",
            agent_name="TestAgent",
            task_type=K8sTaskType.OPERATIONS,
            summary="Test completed"
        )
        
        assert response.status == "success"
        assert response.agent_name == "TestAgent"
        assert response.task_type == K8sTaskType.OPERATIONS
        assert response.summary == "Test completed"
        assert isinstance(response.data, dict)
        assert isinstance(response.recommendations, list)
    
    def test_k8s_recommendation_creation(self):
        """Test K8sRecommendation creation."""
        recommendation = K8sRecommendation(
            title="Test Recommendation",
            description="Test description",
            priority="high",
            resource_type=K8sResourceType.DEPLOYMENT,
            namespace="production",
            severity=K8sSeverity.HIGH
        )
        
        assert recommendation.title == "Test Recommendation"
        assert recommendation.resource_type == K8sResourceType.DEPLOYMENT
        assert recommendation.namespace == "production"
        assert recommendation.severity == K8sSeverity.HIGH
    
    def test_k8s_vulnerability_creation(self):
        """Test K8sVulnerability creation."""
        vulnerability = K8sVulnerability(
            cve_id="CVE-2023-1234",
            severity=K8sSeverity.HIGH,
            image="nginx:1.20",
            package="openssl",
            version="1.1.1",
            fixed_version="1.1.2",
            description="Security vulnerability"
        )
        
        assert vulnerability.cve_id == "CVE-2023-1234"
        assert vulnerability.severity == K8sSeverity.HIGH
        assert vulnerability.image == "nginx:1.20"
        assert vulnerability.package == "openssl"
    
    def test_k8s_deployment_creation(self):
        """Test K8sDeployment creation."""
        now = datetime.now()
        deployment = K8sDeployment(
            name="web-app",
            namespace="production",
            image="nginx:1.21",
            replicas=3,
            status="Running",
            creation_time=now,
            last_updated=now
        )
        
        assert deployment.name == "web-app"
        assert deployment.namespace == "production"
        assert deployment.replicas == 3
        assert deployment.status == "Running"
        assert deployment.strategy == "RollingUpdate"
    
    def test_k8s_log_analysis_creation(self):
        """Test K8sLogAnalysis creation."""
        log_analysis = K8sLogAnalysis(
            namespace="default",
            pod_name="test-pod",
            container="main",
            error_count=5,
            warning_count=10
        )
        
        assert log_analysis.namespace == "default"
        assert log_analysis.pod_name == "test-pod"
        assert log_analysis.container == "main"
        assert log_analysis.error_count == 5
        assert log_analysis.warning_count == 10


class TestK8sUtilityFunctions:
    """Test K8s utility functions."""
    
    def test_k8s_task_to_base_task_conversion(self):
        """Test K8sTaskType to TaskType conversion."""
        assert k8s_task_to_base_task(K8sTaskType.OPERATIONS) == TaskType.OPERATIONS
        assert k8s_task_to_base_task(K8sTaskType.SECURITY) == TaskType.SECURITY
        assert k8s_task_to_base_task(K8sTaskType.DEPLOYMENT) == TaskType.DEPLOYMENT
        assert k8s_task_to_base_task(K8sTaskType.MIXED) == TaskType.MIXED
    
    def test_base_task_to_k8s_task_conversion(self):
        """Test TaskType to K8sTaskType conversion."""
        assert base_task_to_k8s_task(TaskType.OPERATIONS) == K8sTaskType.OPERATIONS
        assert base_task_to_k8s_task(TaskType.SECURITY) == K8sTaskType.SECURITY
        assert base_task_to_k8s_task(TaskType.DEPLOYMENT) == K8sTaskType.DEPLOYMENT
        assert base_task_to_k8s_task(TaskType.MIXED) == K8sTaskType.MIXED
    
    def test_create_k8s_agent_response_utility(self):
        """Test create_k8s_agent_response utility function."""
        response = create_k8s_agent_response(
            agent_name="TestAgent",
            status="success",
            task_type=K8sTaskType.OPERATIONS,
            summary="Test completed successfully"
        )
        
        assert response.agent_name == "TestAgent"
        assert response.status == "success"
        assert response.task_type == K8sTaskType.OPERATIONS
        assert response.summary == "Test completed successfully"
        assert isinstance(response.timestamp, datetime)
    
    def test_k8s_domain_keywords_structure(self):
        """Test K8S_DOMAIN_KEYWORDS structure."""
        assert isinstance(K8S_DOMAIN_KEYWORDS, dict)
        assert K8sTaskType.OPERATIONS in K8S_DOMAIN_KEYWORDS
        assert K8sTaskType.SECURITY in K8S_DOMAIN_KEYWORDS
        assert K8sTaskType.DEPLOYMENT in K8S_DOMAIN_KEYWORDS
        
        # Check that keywords are lists of strings
        ops_keywords = K8S_DOMAIN_KEYWORDS[K8sTaskType.OPERATIONS]
        assert isinstance(ops_keywords, list)
        assert len(ops_keywords) > 0
        assert all(isinstance(keyword, str) for keyword in ops_keywords)
    
    def test_k8s_domain_keywords_content(self):
        """Test specific K8S domain keywords."""
        ops_keywords = K8S_DOMAIN_KEYWORDS[K8sTaskType.OPERATIONS]
        security_keywords = K8S_DOMAIN_KEYWORDS[K8sTaskType.SECURITY]
        deployment_keywords = K8S_DOMAIN_KEYWORDS[K8sTaskType.DEPLOYMENT]
        
        # Operations keywords
        assert "cpu" in ops_keywords
        assert "메모리" in ops_keywords
        assert "performance" in ops_keywords
        
        # Security keywords  
        assert "보안" in security_keywords
        assert "vulnerability" in security_keywords
        assert "CVE" in security_keywords
        
        # Deployment keywords
        assert "배포" in deployment_keywords
        assert "deploy" in deployment_keywords
        assert "rollback" in deployment_keywords