"""Tests for K8s Query Classifier - Natural Language Query Classification.

Test suite for the K8sQueryClassifier that analyzes user queries
and routes them to appropriate agents (Operations/Security/Deployment).
"""

import pytest
from agents.shared.k8s_query_classifier import K8sQueryClassifier, K8sQueryAnalysis
from agents.shared.k8s_models import K8sTaskType, K8sContext
from agents.shared.data_models import TaskType


class TestK8sQueryClassifier:
    """Test K8s Query Classifier functionality."""
    
    @pytest.fixture
    def classifier(self):
        """Create K8s Query Classifier for testing."""
        return K8sQueryClassifier()
    
    def test_classifier_initialization(self, classifier):
        """Test K8sQueryClassifier initialization."""
        assert classifier is not None
        assert hasattr(classifier, 'logger')
        assert classifier.logger.name == "k8s.classifier"
    
    def test_k8s_query_analysis_creation(self):
        """Test K8sQueryAnalysis dataclass creation."""
        context = K8sContext(namespace="default")
        analysis = K8sQueryAnalysis(
            primary_task=K8sTaskType.OPERATIONS,
            secondary_tasks=[K8sTaskType.SECURITY],
            confidence_score=0.85,
            extracted_context=context,
            mixed_query=True,
            complexity="moderate"
        )
        
        assert analysis.primary_task == K8sTaskType.OPERATIONS
        assert analysis.secondary_tasks == [K8sTaskType.SECURITY]
        assert analysis.confidence_score == 0.85
        assert analysis.extracted_context == context
        assert analysis.mixed_query is True
        assert analysis.complexity == "moderate"
    
    def test_k8s_query_analysis_defaults(self):
        """Test K8sQueryAnalysis with default values."""
        context = K8sContext()
        analysis = K8sQueryAnalysis(
            primary_task=K8sTaskType.OPERATIONS,
            secondary_tasks=[],
            confidence_score=0.9,
            extracted_context=context
        )
        
        assert analysis.mixed_query is False  # Default
        assert analysis.complexity == "simple"  # Default
    
    def test_classifier_methods_exist(self, classifier):
        """Test that K8sQueryClassifier has expected methods."""
        # Should have core classification methods
        assert hasattr(classifier, 'classify')
        assert hasattr(classifier, 'analyze_k8s_query')
        assert hasattr(classifier, 'get_classification_stats')
    
    def test_classifier_domain_keywords_access(self, classifier):
        """Test access to domain keywords through classifier."""
        # The classifier should have converted K8s keywords to base task types
        assert hasattr(classifier, 'domain_keywords')
        assert isinstance(classifier.domain_keywords, dict)
        
        # Check that TaskType keys exist
        assert TaskType.OPERATIONS in classifier.domain_keywords
        assert TaskType.SECURITY in classifier.domain_keywords
        assert TaskType.DEPLOYMENT in classifier.domain_keywords
    
    def test_k8s_context_extraction_basic(self):
        """Test basic K8sContext functionality."""
        context = K8sContext(
            namespace="kube-system",
            cluster="production",
            time_range={"start": "2023-01-01", "end": "2023-01-02"}
        )
        
        assert context.namespace == "kube-system"
        assert context.cluster == "production"
        assert context.time_range["start"] == "2023-01-01"
        assert isinstance(context.labels, dict)
        assert isinstance(context.annotations, dict)
    
    def test_query_complexity_levels(self):
        """Test different query complexity levels."""
        # Test complexity levels exist
        complexities = ["simple", "moderate", "complex"]
        
        for complexity in complexities:
            context = K8sContext()
            analysis = K8sQueryAnalysis(
                primary_task=K8sTaskType.OPERATIONS,
                secondary_tasks=[],
                confidence_score=0.8,
                extracted_context=context,
                complexity=complexity
            )
            assert analysis.complexity == complexity
    
    def test_mixed_query_scenarios(self):
        """Test mixed query scenarios."""
        context = K8sContext()
        
        # Single task (not mixed)
        single_analysis = K8sQueryAnalysis(
            primary_task=K8sTaskType.OPERATIONS,
            secondary_tasks=[],
            confidence_score=0.9,
            extracted_context=context,
            mixed_query=False
        )
        assert single_analysis.mixed_query is False
        assert len(single_analysis.secondary_tasks) == 0
        
        # Mixed task
        mixed_analysis = K8sQueryAnalysis(
            primary_task=K8sTaskType.OPERATIONS,
            secondary_tasks=[K8sTaskType.SECURITY, K8sTaskType.DEPLOYMENT],
            confidence_score=0.7,
            extracted_context=context,
            mixed_query=True
        )
        assert mixed_analysis.mixed_query is True
        assert len(mixed_analysis.secondary_tasks) == 2
    
    def test_confidence_score_ranges(self):
        """Test confidence score ranges."""
        context = K8sContext()
        
        # High confidence
        high_confidence = K8sQueryAnalysis(
            primary_task=K8sTaskType.SECURITY,
            secondary_tasks=[],
            confidence_score=0.95,
            extracted_context=context
        )
        assert high_confidence.confidence_score >= 0.9
        
        # Low confidence
        low_confidence = K8sQueryAnalysis(
            primary_task=K8sTaskType.OPERATIONS,
            secondary_tasks=[K8sTaskType.SECURITY],
            confidence_score=0.6,
            extracted_context=context,
            mixed_query=True
        )
        assert low_confidence.confidence_score < 0.7
    
    def test_all_k8s_task_types_coverage(self):
        """Test coverage of all K8sTaskType values."""
        context = K8sContext()
        
        # Test that we can create analysis for all task types
        task_types = [
            K8sTaskType.OPERATIONS,
            K8sTaskType.SECURITY,
            K8sTaskType.DEPLOYMENT,
            K8sTaskType.GITOPS,
            K8sTaskType.ROLLBACK,
            K8sTaskType.LOG_ANALYSIS,
            K8sTaskType.MONITORING,
            K8sTaskType.COMPLIANCE,
            K8sTaskType.VULNERABILITY_MANAGEMENT,
            K8sTaskType.POLICY_MANAGEMENT,
            K8sTaskType.MIXED
        ]
        
        for task_type in task_types:
            analysis = K8sQueryAnalysis(
                primary_task=task_type,
                secondary_tasks=[],
                confidence_score=0.8,
                extracted_context=context
            )
            assert analysis.primary_task == task_type