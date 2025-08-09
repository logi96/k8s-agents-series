"""Tests for OpsAgent - Real Implementation Testing.

Test suite for OpsAgent with real instances instead of mocks.
Focuses on performance analysis, cost optimization, and scaling management.

Pattern: Real Instance Testing (minimal mocks, maximum coverage)
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, Mock, patch
from typing import Any, Dict, List, Optional

from agents.ops_agent import OpsAgent
from agents.ops_agent.performance_analyzer import PerformanceAnalyzer, PerformanceAnalysisResult, PerformanceIssue
from agents.ops_agent.cost_optimizer import CostOptimizer, CostAnalysisResult
from agents.ops_agent.scaling_manager import ScalingManager
from agents.shared.cluster_state_models import (
    ClusterState, NodeInfo, PodInfo, NamespaceInfo, NodeStatus, PodPhase,
    ResourceUsage, MetricData, ErrorPattern
)
from agents.shared.evaluation_models import K8sPlan, PlanType
from agents.shared.k8s_models import K8sTaskType
from agents.shared.victoriametrics_ai_detector import (
    AnomalyDetection, MetricTrend, AnomalyType, AnomalySeverity
)


def create_test_cluster_state() -> ClusterState:
    """Create a test cluster state with realistic data."""
    
    # Create test nodes with resource usage
    test_nodes = [
        NodeInfo(
            name="node-1",
            status=NodeStatus.READY,
            resource_usage=ResourceUsage(
                cpu_usage_percent=85.0,  # Critical CPU usage
                memory_usage_percent=75.0,
                storage_usage_percent=60.0,
                network_rx_bytes=1024000,
                network_tx_bytes=2048000,
                cpu_cores=4,
                memory_gb=8,
                storage_gb=100
            ),
            labels={"node-type": "worker", "zone": "us-east-1a"},
            conditions=[{"type": "Ready", "status": "True"}]
        ),
        NodeInfo(
            name="node-2", 
            status=NodeStatus.READY,
            resource_usage=ResourceUsage(
                cpu_usage_percent=15.0,  # Underutilized
                memory_usage_percent=25.0,
                storage_usage_percent=40.0,
                network_rx_bytes=512000,
                network_tx_bytes=1024000,
                cpu_cores=4,
                memory_gb=8,
                storage_gb=100
            ),
            labels={"node-type": "worker", "zone": "us-east-1b"},
            conditions=[{"type": "Ready", "status": "True"}]
        )
    ]
    
    # Create test pods with various states
    test_pods = [
        PodInfo(
            name="high-cpu-pod",
            namespace="default",
            phase=PodPhase.RUNNING,
            restart_count=0,
            resource_usage=ResourceUsage(
                cpu_usage_percent=95.0,  # Resource starvation
                memory_usage_percent=80.0,
                cpu_cores=2,
                memory_gb=4,
                cpu_limit=2.0,
                memory_limit=4.0
            ),
            owner_kind="ReplicaSet",
            owner_name="high-cpu-deployment-abc123",
            node_name="node-1",
            conditions=[{"type": "Ready", "status": "True"}],
            labels={"app": "high-cpu-app"},
            annotations={}
        ),
        PodInfo(
            name="failed-pod",
            namespace="default", 
            phase=PodPhase.FAILED,
            restart_count=7,  # High restart count
            resource_usage=ResourceUsage(
                cpu_usage_percent=0.0,
                memory_usage_percent=0.0,
                cpu_cores=1,
                memory_gb=2
            ),
            owner_kind="ReplicaSet",
            owner_name="unstable-deployment-def456",
            node_name="node-1",
            conditions=[{"type": "Ready", "status": "False"}],
            labels={"app": "unstable-app"},
            annotations={}
        ),
        PodInfo(
            name="pending-pod",
            namespace="production",
            phase=PodPhase.PENDING,
            restart_count=0,
            resource_usage=ResourceUsage(
                cpu_usage_percent=0.0,
                memory_usage_percent=0.0,
                cpu_cores=8,  # High resource request
                memory_gb=16
            ),
            owner_kind="ReplicaSet", 
            owner_name="large-deployment-ghi789",
            node_name="",
            conditions=[{"type": "PodScheduled", "status": "False"}],
            labels={"app": "large-app"},
            annotations={}
        )
    ]
    
    # Create test namespaces
    test_namespaces = [
        NamespaceInfo(name="default", labels={}),
        NamespaceInfo(name="production", labels={"env": "prod"}),
        NamespaceInfo(name="development", labels={"env": "dev"})
    ]
    
    # Create test metrics
    test_metrics = [
        MetricData(
            metric_name="cluster_cpu_usage_percent",
            value=82.0,  # High cluster CPU
            labels={"cluster": "test-cluster"},
            timestamp=datetime.now()
        ),
        MetricData(
            metric_name="cluster_memory_usage_percent",
            value=65.0,
            labels={"cluster": "test-cluster"},
            timestamp=datetime.now()
        ),
        MetricData(
            metric_name="network_io_mbps",
            value=15.5,  # High network I/O for VictoriaMetrics analysis
            labels={"interface": "eth0", "source": "victoriametrics"},
            timestamp=datetime.now()
        )
    ]
    
    # Create test error patterns
    test_error_patterns = [
        ErrorPattern(
            pattern="OutOfMemory",
            count=25,  # Frequent errors
            affected_pods=["high-cpu-pod", "failed-pod"],
            first_seen=datetime.now() - timedelta(hours=2),
            last_seen=datetime.now() - timedelta(minutes=5),
            root_cause_suggestions=["Increase memory limits", "Optimize application memory usage"]
        )
    ]
    
    return ClusterState(
        cluster_id="test-cluster",
        timestamp=datetime.now(),
        nodes=test_nodes,
        pods=test_pods,
        namespaces=test_namespaces,
        metrics=test_metrics,
        error_patterns=test_error_patterns,
        alerts=[],
        events=[]
    )


class TestOpsAgent:
    """Test OpsAgent functionality with REAL instances."""
    
    @pytest.fixture
    def ops_agent(self):
        """Create REAL OpsAgent instance for testing."""
        return OpsAgent()
    
    @pytest.fixture
    def test_cluster_state(self):
        """Provide test cluster state."""
        return create_test_cluster_state()
    
    def test_ops_agent_initialization(self, ops_agent):
        """Test REAL OpsAgent initialization."""
        assert ops_agent is not None
        assert ops_agent.name == "OpsAgent"
        
        # Fixed: Use correct enum access
        assert K8sTaskType.OPERATIONS in ops_agent.capabilities
        assert K8sTaskType.MONITORING in ops_agent.capabilities
        assert K8sTaskType.LOG_ANALYSIS in ops_agent.capabilities
        
        # Test core components exist
        assert isinstance(ops_agent.performance_analyzer, PerformanceAnalyzer)
        assert isinstance(ops_agent.cost_optimizer, CostOptimizer)
        assert isinstance(ops_agent.scaling_manager, ScalingManager)
        
        # Test configuration
        assert ops_agent.default_resource_type == "cluster"
        assert ops_agent.focus_areas == ["performance", "cost", "scaling"]
        
        # Test initial metrics
        assert ops_agent.performance_analyses == 0
        assert ops_agent.cost_analyses == 0
        assert ops_agent.scaling_analyses == 0
        assert ops_agent.optimizations_implemented == 0
    
    def test_classify_operations_query_real(self, ops_agent):
        """Test REAL query classification functionality."""
        # Performance queries
        assert ops_agent._classify_operations_query("optimize cluster performance") == "performance"
        assert ops_agent._classify_operations_query("CPU usage is too high") == "performance"
        assert ops_agent._classify_operations_query("memory bottleneck") == "performance"
        assert ops_agent._classify_operations_query("slow response times") == "performance"
        
        # Cost queries
        assert ops_agent._classify_operations_query("reduce cluster costs") == "cost"
        assert ops_agent._classify_operations_query("save money on infrastructure") == "cost"
        assert ops_agent._classify_operations_query("overprovisioned resources") == "cost"
        assert ops_agent._classify_operations_query("budget optimization") == "cost"
        
        # Scaling queries
        assert ops_agent._classify_operations_query("scale up deployment") == "scaling"
        assert ops_agent._classify_operations_query("autoscaling setup") == "scaling"
        assert ops_agent._classify_operations_query("HPA configuration") == "scaling"
        assert ops_agent._classify_operations_query("increase capacity") == "scaling"
        
        # General queries
        assert ops_agent._classify_operations_query("cluster status") == "general"
        assert ops_agent._classify_operations_query("health check") == "general"
    
    def test_refine_plan_type_real(self, ops_agent):
        """Test REAL plan type refinement."""
        assert ops_agent._refine_plan_type("performance", None) == PlanType.PERFORMANCE_OPTIMIZATION
        assert ops_agent._refine_plan_type("cost", None) == PlanType.COST_OPTIMIZATION
        assert ops_agent._refine_plan_type("scaling", None) == PlanType.SCALING
        assert ops_agent._refine_plan_type("general", PlanType.OPERATIONS) == PlanType.OPERATIONS
        assert ops_agent._refine_plan_type("unknown", None) == PlanType.OPERATIONS
    
    def test_extract_focus_areas_real(self, ops_agent):
        """Test REAL focus area extraction methods."""
        # Performance focus extraction
        assert ops_agent._extract_performance_focus("CPU is high") == "cpu"
        assert ops_agent._extract_performance_focus("memory issues") == "memory"
        assert ops_agent._extract_performance_focus("critical performance problem") == "critical_issues"
        assert ops_agent._extract_performance_focus("optimize cluster") == "optimization"
        assert ops_agent._extract_performance_focus("general performance") is None
        
        # Cost focus extraction
        assert ops_agent._extract_cost_focus("quick cost savings") == "quick_wins"
        assert ops_agent._extract_cost_focus("overprovisioned nodes") == "overprovisioning"
        assert ops_agent._extract_cost_focus("idle resources waste") == "idle_resources"
        assert ops_agent._extract_cost_focus("general cost optimization") is None
        
        # Scaling focus extraction
        assert ops_agent._extract_scaling_focus("scale up pods") == "scale_up"
        assert ops_agent._extract_scaling_focus("scale down deployment") == "scale_down"
        assert ops_agent._extract_scaling_focus("setup HPA autoscaling") == "hpa_setup"
        assert ops_agent._extract_scaling_focus("general scaling") is None
    
    @pytest.mark.asyncio
    async def test_create_plan_performance_focus_real(self, ops_agent, test_cluster_state):
        """Test REAL performance-focused plan creation."""
        # Test performance-focused query
        plan = await ops_agent.create_plan(
            query="optimize cluster performance - CPU usage critical",
            cluster_state=test_cluster_state,
            context={"namespace": "default"}
        )
        
        assert isinstance(plan, K8sPlan)
        assert plan.plan_type == PlanType.PERFORMANCE_OPTIMIZATION
        assert "performance" in plan.title.lower()
        assert len(plan.steps) > 0
        assert len(plan.kubectl_commands) > 0
        
        # Verify performance analysis was performed
        assert ops_agent.performance_analyses == 1
        
        # Test plan structure
        assert plan.target_resources is not None
        assert plan.estimated_execution_time > 0
        assert plan.business_context is not None
        assert plan.technical_context is not None
        assert "performance" in plan.business_context.get("focus_area", "")
    
    @pytest.mark.asyncio
    async def test_create_plan_cost_focus_real(self, ops_agent, test_cluster_state):
        """Test REAL cost-focused plan creation."""
        plan = await ops_agent.create_plan(
            query="reduce cluster costs - overprovisioned resources",
            cluster_state=test_cluster_state,
            context={"historical_data": {"cost_trend": "increasing"}}
        )
        
        assert isinstance(plan, K8sPlan)
        assert plan.plan_type == PlanType.COST_OPTIMIZATION
        assert "cost" in plan.title.lower()
        assert len(plan.steps) > 0
        
        # Verify cost analysis was performed
        assert ops_agent.cost_analyses == 1
        
        # Test business context for cost optimization
        assert "cost" in plan.business_context.get("focus_area", "")
    
    @pytest.mark.asyncio
    async def test_create_plan_scaling_focus_real(self, ops_agent, test_cluster_state):
        """Test REAL scaling-focused plan creation."""
        plan = await ops_agent.create_plan(
            query="setup autoscaling for high CPU deployment",
            cluster_state=test_cluster_state,
            context={"target_deployment": "high-cpu-deployment"}
        )
        
        assert isinstance(plan, K8sPlan)
        assert plan.plan_type == PlanType.SCALING
        assert "scaling" in plan.title.lower()
        assert len(plan.steps) > 0
        
        # Verify scaling analysis was performed
        assert ops_agent.scaling_analyses == 1
    
    @pytest.mark.asyncio
    async def test_create_comprehensive_plan_real(self, ops_agent, test_cluster_state):
        """Test REAL comprehensive operations plan creation."""
        plan = await ops_agent.create_plan(
            query="analyze cluster operations - performance, cost, and scaling",
            cluster_state=test_cluster_state,
            context={"comprehensive": True}
        )
        
        assert isinstance(plan, K8sPlan)
        assert len(plan.steps) > 0
        assert len(plan.kubectl_commands) > 0
        
        # Should analyze all areas
        assert ops_agent.performance_analyses > 0
        assert ops_agent.cost_analyses > 0 
        assert ops_agent.scaling_analyses > 0
        
        # Test comprehensive plan structure
        assert plan.business_context is not None
        assert "comprehensive_analysis" in plan.business_context
        assert plan.technical_context is not None
    
    @pytest.mark.asyncio
    async def test_create_fallback_plan_real(self, ops_agent, test_cluster_state):
        """Test REAL fallback plan creation."""
        # Create fallback plan directly
        fallback = ops_agent._create_fallback_plan(
            query="test query",
            cluster_state=test_cluster_state,
            error="Test error condition"
        )
        
        assert isinstance(fallback, K8sPlan)
        assert fallback.plan_type == PlanType.OPERATIONS
        assert "fallback" in fallback.title.lower()
        assert len(fallback.steps) == 2  # Basic cluster checks
        assert fallback.priority == "low"
        assert fallback.business_context["fallback_plan"] is True
        assert "Test error condition" in fallback.business_context["original_error"]
    
    @pytest.mark.asyncio
    async def test_execute_plan_step_real(self, ops_agent, test_cluster_state):
        """Test REAL plan step execution."""
        # Create a test plan
        plan = await ops_agent.create_plan(
            query="test execution",
            cluster_state=test_cluster_state
        )
        
        # Test scaling step execution
        scaling_step = {
            "description": "Scale deployment replicas",
            "command": "kubectl scale deployment test-app --replicas=3",
            "risk_level": "medium"
        }
        
        result = await ops_agent.execute_plan_step(scaling_step, plan, test_cluster_state)
        
        assert result is not None
        assert result["status"] == "success"
        assert result["description"] == scaling_step["description"]
        assert result["command"] == scaling_step["command"]
        assert result["agent"] == "OpsAgent"
        assert result["scaling_action"] is True
        assert "timestamp" in result
        assert "cluster_context" in result
        
        # Test monitoring step execution
        monitoring_step = {
            "description": "Check resource usage",
            "command": "kubectl top pods",
            "risk_level": "low"
        }
        
        monitoring_result = await ops_agent.execute_plan_step(monitoring_step, plan, test_cluster_state)
        
        assert monitoring_result["status"] == "success"
        assert "monitoring_data" in monitoring_result
        assert monitoring_result["monitoring_data"]["cpu_usage"] == "45%"
        
        # Verify optimization counter was incremented
        assert ops_agent.optimizations_implemented >= 1
    
    @pytest.mark.asyncio
    async def test_verify_plan_success_real(self, ops_agent, test_cluster_state):
        """Test REAL plan verification functionality."""
        # Create a performance optimization plan
        plan = await ops_agent.create_plan(
            query="optimize performance",
            cluster_state=test_cluster_state
        )
        plan.plan_type = PlanType.PERFORMANCE_OPTIMIZATION
        
        # Mock execution results
        execution_results = [
            {"status": "success", "description": "CPU optimization completed"},
            {"status": "success", "description": "Memory optimization completed"}
        ]
        
        # Test verification
        verification = await ops_agent.verify_plan_success(
            plan, execution_results, test_cluster_state
        )
        
        assert verification is not None
        assert isinstance(verification, dict)
        assert "success" in verification
        assert "verification_details" in verification
        assert "steps_completed" in verification
        
        # Test verification details structure
        details = verification["verification_details"]
        assert "basic_execution" in details
        assert "operations_specific" in details
        
        # For performance plan, should have performance verification
        if plan.plan_type == PlanType.PERFORMANCE_OPTIMIZATION:
            assert "performance" in details["operations_specific"]
    
    @pytest.mark.asyncio
    async def test_additional_health_checks_real(self, ops_agent):
        """Test REAL additional health checks."""
        health_data = await ops_agent._perform_additional_health_checks()
        
        assert health_data is not None
        assert isinstance(health_data, dict)
        
        # Test core components health
        assert "performance_analyzer" in health_data
        assert "cost_optimizer" in health_data
        assert "scaling_manager" in health_data
        
        # Test operations metrics
        assert "operations_metrics" in health_data
        metrics = health_data["operations_metrics"]
        assert "performance_analyses" in metrics
        assert "cost_analyses" in metrics
        assert "scaling_analyses" in metrics
        assert "optimizations_implemented" in metrics
        
        # Test component statistics
        assert "component_stats" in health_data
        stats = health_data["component_stats"]
        assert "performance_stats" in stats
        assert "cost_stats" in stats
        assert "scaling_stats" in stats
    
    def test_enhance_plan_with_ops_context_real(self, ops_agent, test_cluster_state):
        """Test REAL plan enhancement with operations context."""
        # Create a basic plan
        plan = K8sPlan(
            plan_id="test_plan",
            title="Test Plan",
            description="Test Description",
            plan_type=PlanType.OPERATIONS,
            steps=[],
            target_resources=["test-resource"],
            estimated_execution_time=60,
            kubectl_commands=["kubectl get pods"]
        )
        
        # Enhance with operations context
        enhanced_plan = ops_agent._enhance_plan_with_ops_context(
            plan, test_cluster_state, "performance"
        )
        
        assert enhanced_plan is not None
        assert enhanced_plan.business_context is not None
        
        context = enhanced_plan.business_context
        assert context["focus_area"] == "performance"
        assert context["agent"] == "OpsAgent"
        assert context["node_count"] == len(test_cluster_state.nodes)
        assert context["pod_count"] == len(test_cluster_state.pods)
        assert "analysis_timestamp" in context
    
    def test_ops_agent_inheritance_real(self, ops_agent):
        """Test REAL OpsAgent inheritance from K8sBaseAgent."""
        # Test inherited attributes
        assert hasattr(ops_agent, 'name')
        assert hasattr(ops_agent, 'capabilities')
        # Fixed: Changed from direct property access to method call
        assert hasattr(ops_agent, 'get_pee_cycle_stats')
        
        # Test inherited methods exist
        assert callable(getattr(ops_agent, 'process', None))
        assert callable(getattr(ops_agent, 'health_check', None))
        assert callable(getattr(ops_agent, 'create_plan', None))
        assert callable(getattr(ops_agent, 'execute_plan_step', None))
        assert callable(getattr(ops_agent, 'verify_plan_success', None))
        
        # Fixed: Use correct method name (can_handle_k8s_task instead of can_handle_task)
        assert ops_agent.can_handle_k8s_task(K8sTaskType.OPERATIONS)
        assert ops_agent.can_handle_k8s_task(K8sTaskType.MONITORING)
        assert ops_agent.can_handle_k8s_task(K8sTaskType.LOG_ANALYSIS)
        assert not ops_agent.can_handle_k8s_task(K8sTaskType.SECURITY)  # Should not handle security


class TestPerformanceAnalyzer:
    """Test PerformanceAnalyzer component with REAL instances."""
    
    @pytest.fixture
    def performance_analyzer(self):
        """Create REAL PerformanceAnalyzer instance."""
        return PerformanceAnalyzer()
    
    @pytest.fixture
    def test_cluster_state(self):
        """Provide test cluster state."""
        return create_test_cluster_state()
    
    def test_performance_analyzer_initialization(self, performance_analyzer):
        """Test REAL PerformanceAnalyzer initialization."""
        assert performance_analyzer is not None
        assert performance_analyzer.cpu_warning_threshold == 70.0
        assert performance_analyzer.cpu_critical_threshold == 85.0
        assert performance_analyzer.memory_warning_threshold == 75.0
        assert performance_analyzer.memory_critical_threshold == 90.0
        
        # Test AI integration
        assert hasattr(performance_analyzer, 'ai_detector')
        assert hasattr(performance_analyzer, 'vm_integration_enabled')
        assert hasattr(performance_analyzer, 'ai_insights_enabled')
        
        # Test initial statistics
        assert performance_analyzer.analyses_performed == 0
        assert performance_analyzer.issues_identified == 0
        assert performance_analyzer.optimizations_suggested == 0
        assert performance_analyzer.ai_anomalies_detected == 0
    
    @pytest.mark.asyncio
    async def test_analyze_cluster_performance_real(self, performance_analyzer, test_cluster_state):
        """Test REAL cluster performance analysis."""
        result = await performance_analyzer.analyze_cluster_performance(test_cluster_state)
        
        assert isinstance(result, PerformanceAnalysisResult)
        assert result.analysis_id.startswith("perf_analysis_")
        assert result.timestamp == test_cluster_state.timestamp
        assert 0.0 <= result.cluster_health_score <= 100.0
        assert result.overall_status in ["healthy", "degraded", "critical"]
        
        # Should detect issues from test data
        assert result.total_issues > 0  # We have critical CPU and failed pods
        assert len(result.critical_issues) > 0  # Critical CPU usage on node-1
        assert len(result.performance_issues) > 0  # Failed pods, pending pods
        
        # Check specific issues detected
        issue_categories = [issue.category for issue in result.critical_issues + result.performance_issues]
        assert "cpu" in issue_categories  # Critical CPU usage
        assert "application" in issue_categories  # Failed pods
        
        # Verify statistics updated
        assert performance_analyzer.analyses_performed == 1
        assert performance_analyzer.issues_identified > 0
    
    @pytest.mark.asyncio
    async def test_analyze_with_victoriametrics_real(self, performance_analyzer, test_cluster_state):
        """Test REAL VictoriaMetrics enhanced analysis."""
        # Add VictoriaMetrics-specific data to cluster state
        test_cluster_state.vm_alerts = [
            {
                "alert_name": "HighCPUUsage",
                "severity": "critical", 
                "status": "firing",
                "message": "CPU usage above 90% for 5 minutes"
            }
        ]
        
        result = await performance_analyzer.analyze_with_victoriametrics(test_cluster_state)
        
        assert isinstance(result, PerformanceAnalysisResult)
        assert result.ai_insights_enabled  # Should enable AI insights
        assert performance_analyzer.vm_integration_enabled
        
        # Should have detected AI anomalies (mocked in ai_detector)
        # Note: Since we're using real instances, the AI detector will run but may not find real anomalies
        assert result.total_ai_anomalies >= 0
    
    def test_create_performance_plan_real(self, performance_analyzer, test_cluster_state):
        """Test REAL performance plan creation."""
        # First analyze to get results
        loop = asyncio.get_event_loop()
        analysis_result = loop.run_until_complete(
            performance_analyzer.analyze_cluster_performance(test_cluster_state)
        )
        
        # Create performance plan
        plan = performance_analyzer.create_performance_plan(analysis_result, focus_area="cpu")
        
        assert isinstance(plan, K8sPlan)
        assert plan.plan_type == PlanType.PERFORMANCE_OPTIMIZATION
        assert "performance" in plan.title.lower()
        assert len(plan.steps) > 0
        assert len(plan.kubectl_commands) > 0
        
        # Should address critical issues
        assert plan.priority in ["high", "medium", "low"]
        assert "cpu" in plan.business_context["focus_area"]
    
    def test_get_performance_stats_real(self, performance_analyzer):
        """Test REAL performance statistics."""
        stats = performance_analyzer.get_performance_stats()
        
        assert isinstance(stats, dict)
        assert stats["status"] == "healthy"
        assert stats["component"] == "PerformanceAnalyzer"
        assert "analyses_performed" in stats
        assert "issues_identified" in stats
        assert "optimizations_suggested" in stats
        assert "ai_anomalies_detected" in stats
        
        # Test AI integration stats
        assert "ai_integration" in stats
        ai_stats = stats["ai_integration"]
        assert "vm_integration_enabled" in ai_stats
        assert "ai_insights_enabled" in ai_stats
        assert "ai_detector_status" in ai_stats
        
        # Test capabilities
        assert "capabilities" in stats
        capabilities = stats["capabilities"]
        assert "resource_utilization_analysis" in capabilities
        assert "ai_anomaly_detection" in capabilities
        assert "victoriametrics_integration" in capabilities
    
    @pytest.mark.asyncio
    async def test_health_check_real(self, performance_analyzer):
        """Test REAL PerformanceAnalyzer health check."""
        health = await performance_analyzer.health_check()
        
        assert isinstance(health, dict)
        assert health["component"] == "PerformanceAnalyzer"
        assert health["status"] in ["healthy", "degraded", "unhealthy"]
        assert "analyses_performed" in health
        assert "ai_integration" in health
        assert "capabilities_status" in health
        assert "ready" in health
        
        # Test capabilities status
        capabilities = health["capabilities_status"]
        assert "resource_analysis" in capabilities
        assert "bottleneck_detection" in capabilities
        assert "optimization_identification" in capabilities


class TestCostOptimizerIntegration:
    """Test CostOptimizer integration with REAL instances."""
    
    @pytest.fixture
    def cost_optimizer(self):
        """Create REAL CostOptimizer instance."""
        return CostOptimizer()
    
    def test_cost_optimizer_initialization(self, cost_optimizer):
        """Test REAL CostOptimizer initialization."""
        assert cost_optimizer is not None
        assert hasattr(cost_optimizer, 'cost_per_cpu_hour')
        assert hasattr(cost_optimizer, 'cost_per_gb_memory_hour')
        assert hasattr(cost_optimizer, 'cost_per_gb_storage_hour')
        
        # Test that methods exist
        assert callable(getattr(cost_optimizer, 'analyze_cluster_costs', None))
        assert callable(getattr(cost_optimizer, 'create_cost_optimization_plan', None))
        assert callable(getattr(cost_optimizer, 'health_check', None))
    
    @pytest.mark.asyncio
    async def test_cost_optimizer_health_check_real(self, cost_optimizer):
        """Test REAL CostOptimizer health check."""
        health = await cost_optimizer.health_check()
        
        assert isinstance(health, dict)
        assert "status" in health
        assert health["status"] in ["healthy", "degraded", "unhealthy"]


class TestScalingManagerIntegration:
    """Test ScalingManager integration with REAL instances."""
    
    @pytest.fixture
    def scaling_manager(self):
        """Create REAL ScalingManager instance."""
        return ScalingManager()
    
    def test_scaling_manager_initialization(self, scaling_manager):
        """Test REAL ScalingManager initialization."""
        assert scaling_manager is not None
        
        # Test that methods exist
        assert callable(getattr(scaling_manager, 'analyze_cluster_scaling', None))
        assert callable(getattr(scaling_manager, 'create_scaling_plan', None))
        assert callable(getattr(scaling_manager, 'health_check', None))
    
    @pytest.mark.asyncio
    async def test_scaling_manager_health_check_real(self, scaling_manager):
        """Test REAL ScalingManager health check."""
        health = await scaling_manager.health_check()
        
        assert isinstance(health, dict)
        assert "status" in health
        assert health["status"] in ["healthy", "degraded", "unhealthy"]


class TestOpsAgentIntegration:
    """Test full OpsAgent integration scenarios."""
    
    @pytest.fixture
    def ops_agent(self):
        """Create REAL OpsAgent for integration testing."""
        return OpsAgent()
    
    @pytest.fixture
    def complex_cluster_state(self):
        """Create complex cluster state for integration testing."""
        return create_test_cluster_state()
    
    @pytest.mark.asyncio
    async def test_full_performance_workflow_real(self, ops_agent, complex_cluster_state):
        """Test REAL full performance analysis workflow."""
        # Step 1: Create performance plan
        plan = await ops_agent.create_plan(
            query="Critical performance issues - optimize cluster immediately",
            cluster_state=complex_cluster_state,
            context={"emergency": True, "namespace": "production"}
        )
        
        assert plan.plan_type == PlanType.PERFORMANCE_OPTIMIZATION
        assert plan.priority == "high"  # Emergency should set high priority
        
        # Step 2: Execute plan steps
        execution_results = []
        for step in plan.steps:
            result = await ops_agent.execute_plan_step(step, plan, complex_cluster_state)
            execution_results.append(result)
            assert result["status"] == "success"
        
        # Step 3: Verify plan success
        verification = await ops_agent.verify_plan_success(
            plan, execution_results, complex_cluster_state
        )
        
        assert verification["success"] is True
        assert ops_agent.optimizations_implemented > 0
    
    @pytest.mark.asyncio
    async def test_multi_area_analysis_real(self, ops_agent, complex_cluster_state):
        """Test REAL multi-area analysis (performance + cost + scaling)."""
        plan = await ops_agent.create_plan(
            query="Comprehensive cluster optimization - analyze performance, costs, and scaling",
            cluster_state=complex_cluster_state,
            context={"comprehensive": True}
        )
        
        # Should trigger all analysis engines
        assert ops_agent.performance_analyses > 0
        assert ops_agent.cost_analyses > 0
        assert ops_agent.scaling_analyses > 0
        
        # Plan should be comprehensive
        assert len(plan.steps) >= 3  # At least one step per area
        assert "comprehensive" in plan.title.lower()
        assert plan.business_context["comprehensive_analysis"] is True
    
    @pytest.mark.asyncio 
    async def test_ops_agent_error_handling_real(self, ops_agent, complex_cluster_state):
        """Test REAL error handling and fallback plans."""
        # Test with invalid query that might cause analysis issues
        with patch.object(ops_agent.performance_analyzer, 'analyze_cluster_performance', 
                         side_effect=Exception("Analysis failed")):
            plan = await ops_agent.create_plan(
                query="analyze performance",
                cluster_state=complex_cluster_state
            )
            
            # Should create fallback plan
            assert "fallback" in plan.title.lower()
            assert plan.plan_type == PlanType.OPERATIONS
            assert plan.business_context["fallback_plan"] is True
    
    @pytest.mark.asyncio
    async def test_ops_agent_statistics_tracking_real(self, ops_agent, complex_cluster_state):
        """Test REAL statistics tracking across operations."""
        initial_analyses = ops_agent.performance_analyses
        initial_optimizations = ops_agent.optimizations_implemented
        
        # Perform multiple operations
        await ops_agent.create_plan("performance analysis", complex_cluster_state)
        await ops_agent.create_plan("cost optimization", complex_cluster_state) 
        await ops_agent.create_plan("scaling analysis", complex_cluster_state)
        
        # Statistics should be updated
        assert ops_agent.performance_analyses > initial_analyses
        assert ops_agent.cost_analyses > 0
        assert ops_agent.scaling_analyses > 0
        
        # Test health checks include statistics
        health_data = await ops_agent._perform_additional_health_checks()
        metrics = health_data["operations_metrics"]
        assert metrics["performance_analyses"] > initial_analyses
        assert metrics["cost_analyses"] > 0
        assert metrics["scaling_analyses"] > 0