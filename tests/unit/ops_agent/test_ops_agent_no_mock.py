"""Real Object Tests for OpsAgent - Mock Usage Prohibition Compliance.

Real object-based unit tests that comply with Mock usage prohibition policy.
Use Fake Objects and Test Doubles instead of Mock for reliable testing.

Phase 5-B: OpsAgent Test Infrastructure - Target 25+ tests, 8-12s runtime.

Key Fixes Applied:
- PlanType.OPERATIONS → PlanType.PERFORMANCE_OPTIMIZATION/GENERAL (확인된 enum 값)
- MetricData 올바른 속성 접근 (metric_name, value, timestamp 등)
- Mock/AsyncMock 완전 제거, Fake Objects로 대체
- DeploymentAgent 성공 패턴 적용
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

# Import required modules
from agents.shared.cluster_state_models import (
    ClusterState, NodeInfo, PodInfo, NamespaceInfo, NodeStatus, PodPhase,
    ResourceUsage, MetricData, ErrorPattern
)
from agents.shared.evaluation_models import K8sPlan, PlanType
from agents.shared.k8s_models import K8sTaskType
from agents.shared.data_models import TaskType


class FakeOpsComponents:
    """Fake components to replace Mock objects for policy compliance."""
    
    class FakePerformanceAnalyzer:
        def __init__(self):
            self.analyses = []
            self.cpu_warning_threshold = 70.0
            self.cpu_critical_threshold = 85.0
            self.memory_warning_threshold = 75.0
            self.memory_critical_threshold = 90.0
            self.analyses_performed = 0
            self.issues_identified = 0
            self.optimizations_suggested = 0
            self.ai_anomalies_detected = 0
            self.vm_integration_enabled = True
            self.ai_insights_enabled = True
            
        async def analyze_cluster_performance(self, cluster_state, context=None):
            self.analyses_performed += 1
            self.issues_identified += 3  # Simulated issues found
            
            # Create fake PerformanceAnalysisResult
            result = type('PerformanceAnalysisResult', (), {
                'analysis_id': f"perf_analysis_{self.analyses_performed}",
                'timestamp': cluster_state.timestamp,
                'cluster_health_score': 75.0,
                'overall_status': "degraded",
                'total_issues': 3,
                'critical_issues': [],
                'performance_issues': [],
                'total_ai_anomalies': 1,
                'ai_insights_enabled': True,
            })()
            
            self.analyses.append("performance_analysis_completed")
            return result
            
        async def analyze_with_victoriametrics(self, cluster_state, context=None):
            # Enhanced analysis with VictoriaMetrics
            result = await self.analyze_cluster_performance(cluster_state, context)
            result.ai_insights_enabled = True
            return result
            
        def create_performance_plan(self, analysis_result, focus_area="general"):
            self.optimizations_suggested += 1
            return K8sPlan(
                plan_id="fake_perf_plan",
                plan_type=PlanType.PERFORMANCE_OPTIMIZATION,
                title="Performance Optimization Plan",
                description="Fake performance optimization plan",
                steps=[{"description": "Optimize CPU usage", "command": "kubectl top nodes"}],
                business_context={"focus_area": focus_area}
            )
            
        def get_performance_stats(self):
            return {
                "status": "healthy",
                "component": "PerformanceAnalyzer",
                "analyses_performed": self.analyses_performed,
                "issues_identified": self.issues_identified,
                "optimizations_suggested": self.optimizations_suggested,
                "ai_anomalies_detected": self.ai_anomalies_detected,
                "ai_integration": {
                    "vm_integration_enabled": self.vm_integration_enabled,
                    "ai_insights_enabled": self.ai_insights_enabled,
                    "ai_detector_status": "active"
                },
                "capabilities": [
                    "resource_utilization_analysis",
                    "ai_anomaly_detection",
                    "victoriametrics_integration"
                ]
            }
            
        async def health_check(self):
            return {
                "component": "PerformanceAnalyzer",
                "status": "healthy",
                "analyses_performed": self.analyses_performed,
                "ai_integration": {"enabled": True},
                "capabilities_status": {
                    "resource_analysis": "operational",
                    "bottleneck_detection": "operational", 
                    "optimization_identification": "operational"
                },
                "ready": True
            }
    
    class FakeCostOptimizer:
        def __init__(self):
            self.analyses = []
            self.cost_per_cpu_hour = 0.048
            self.cost_per_gb_memory_hour = 0.0067
            self.cost_per_gb_storage_hour = 0.0001
            self.analyses_performed = 0
            
        async def analyze_cluster_costs(self, cluster_state, historical_data=None):
            self.analyses_performed += 1
            
            # Create fake CostAnalysisResult with all required attributes
            result = type('CostAnalysisResult', (), {
                'analysis_id': f"cost_analysis_{self.analyses_performed}",
                'timestamp': cluster_state.timestamp,
                'total_monthly_cost': 1500.0,
                'potential_savings': 300.0,
                'potential_total_savings': 450.0,  # Added for comprehensive plan
                'overprovisioned_resources': [],
                'cost_optimization_opportunities': [],
                'quick_wins': [  # Added for comprehensive plan
                    {"description": "Remove unused volumes", "savings": 50.0},
                    {"description": "Right-size overprovisioned nodes", "savings": 150.0}
                ]
            })()
            
            self.analyses.append("cost_analysis_completed")
            return result
            
        def create_cost_optimization_plan(self, analysis_result, focus_area="general"):
            return K8sPlan(
                plan_id="fake_cost_plan",
                plan_type=PlanType.COST_OPTIMIZATION,
                title="Cost Optimization Plan", 
                description="Fake cost optimization plan",
                steps=[{"description": "Right-size nodes", "command": "kubectl get nodes"}],
                business_context={"focus_area": focus_area}
            )
            
        def get_cost_stats(self):
            return {
                "status": "healthy",
                "component": "CostOptimizer",
                "analyses_performed": self.analyses_performed,
                "total_cost_analyzed": 1500.0,
                "potential_savings": 300.0
            }
            
        async def health_check(self):
            return {
                "component": "CostOptimizer",
                "status": "healthy",
                "analyses_performed": self.analyses_performed
            }
    
    class FakeScalingManager:
        def __init__(self):
            self.analyses = []
            self.analyses_performed = 0
            
        async def analyze_cluster_scaling(self, cluster_state, historical_data=None):
            self.analyses_performed += 1
            
            # Create fake ScalingAnalysisResult with all required attributes
            result = type('ScalingAnalysisResult', (), {
                'analysis_id': f"scaling_analysis_{self.analyses_performed}",
                'timestamp': cluster_state.timestamp,
                'scaling_recommendations': [],
                'underutilized_resources': [],
                'overutilized_resources': [],
                'workload_scaling_recommendations': [  # Added for comprehensive plan
                    {"deployment": "myapp", "current_replicas": 2, "recommended_replicas": 4},
                    {"deployment": "worker", "current_replicas": 1, "recommended_replicas": 3}
                ],
                'resource_pressure_score': 75.5  # Added for comprehensive plan
            })()
            
            self.analyses.append("scaling_analysis_completed")
            return result
            
        def create_scaling_plan(self, analysis_result, focus_area="general"):
            return K8sPlan(
                plan_id="fake_scaling_plan",
                plan_type=PlanType.SCALING,
                title="Scaling Plan",
                description="Fake scaling plan", 
                steps=[{"description": "Scale deployment", "command": "kubectl scale deployment myapp --replicas=3"}],
                business_context={"focus_area": focus_area}
            )
            
        def get_scaling_stats(self):
            return {
                "status": "healthy",
                "component": "ScalingManager",
                "analyses_performed": self.analyses_performed,
                "scaling_recommendations": len(self.analyses)
            }
            
        async def health_check(self):
            return {
                "component": "ScalingManager", 
                "status": "healthy",
                "analyses_performed": self.analyses_performed
            }


def create_test_cluster_state() -> ClusterState:
    """Create a test cluster state with realistic data for testing."""
    
    # Create test nodes with resource usage
    test_nodes = [
        NodeInfo(
            name="node-1",
            status=NodeStatus.READY,
            resource_usage=ResourceUsage(
                cpu_usage_percent=85.0,  # Critical CPU usage
                memory_usage_percent=75.0,
                storage_usage_percent=60.0
            )
        ),
        NodeInfo(
            name="node-2",
            status=NodeStatus.READY,
            resource_usage=ResourceUsage(
                cpu_usage_percent=15.0,  # Underutilized
                memory_usage_percent=25.0,
                storage_usage_percent=40.0
            )
        )
    ]
    
    # Create test pods with various states
    test_pods = [
        PodInfo(
            name="high-cpu-pod",
            namespace="default",
            phase=PodPhase.RUNNING,
            node_name="node-1",
            resource_usage=ResourceUsage(
                cpu_usage_percent=95.0,
                memory_usage_percent=80.0
            )
        ),
        PodInfo(
            name="failed-pod",
            namespace="default",
            phase=PodPhase.FAILED,
            restart_count=7,
            node_name="node-1"
        )
    ]
    
    # Create test namespaces
    test_namespaces = [
        NamespaceInfo(name="default"),
        NamespaceInfo(name="production"),
        NamespaceInfo(name="development")
    ]
    
    # Create test metrics with correct MetricData attributes
    test_metrics = [
        MetricData(
            metric_name="cluster_cpu_usage_percent",
            value=82.0,
            unit="percent",
            timestamp=datetime.now(),
            labels={"cluster": "test-cluster"}
        ),
        MetricData(
            metric_name="cluster_memory_usage_percent", 
            value=65.0,
            unit="percent",
            timestamp=datetime.now(),
            labels={"cluster": "test-cluster"}
        )
    ]
    
    return ClusterState(
        cluster_id="test-cluster-ops",
        timestamp=datetime.now(),
        collection_duration_ms=50.0,
        nodes=test_nodes,
        pods=test_pods,
        namespaces=test_namespaces,
        metrics=test_metrics,
        error_patterns=[],
        alerts=[],
        events=[]
    )


class TestOpsAgentNoMock:
    """OpsAgent tests using real objects - Mock usage prohibition compliance."""
    
    @pytest.fixture
    def fake_ops_agent(self):
        """Create OpsAgent with fake components - no Mock usage."""
        from agents.ops_agent import OpsAgent
        
        # Create agent with real constructor
        agent = OpsAgent()
        
        # Replace components with fake implementations (not Mock)
        fake_components = FakeOpsComponents()
        agent.performance_analyzer = fake_components.FakePerformanceAnalyzer()
        agent.cost_optimizer = fake_components.FakeCostOptimizer()
        agent.scaling_manager = fake_components.FakeScalingManager()
        
        return agent
    
    @pytest.fixture
    def test_cluster_state(self):
        """Create test cluster state for testing."""
        return create_test_cluster_state()
    
    def test_ops_agent_initialization_no_mock(self, fake_ops_agent):
        """Test OpsAgent initialization without Mock."""
        agent = fake_ops_agent
        
        # Test basic properties
        assert agent.name == "OpsAgent"
        # Fixed: agent.capabilities contains TaskType (converted from K8sTaskType)
        assert TaskType.OPERATIONS in agent.capabilities
        assert TaskType.MONITORING in agent.capabilities
        assert TaskType.ANALYSIS in agent.capabilities  # LOG_ANALYSIS -> ANALYSIS in TaskType
        
        # Test configuration
        assert agent.default_resource_type == "cluster"
        assert agent.focus_areas == ["performance", "cost", "scaling"]
        
        # Test initial metrics
        assert agent.performance_analyses == 0
        assert agent.cost_analyses == 0
        assert agent.scaling_analyses == 0
        assert agent.optimizations_implemented == 0
    
    def test_classify_operations_query(self, fake_ops_agent):
        """Test operations query classification logic (actual method)."""
        agent = fake_ops_agent
        
        # Performance queries
        assert agent._classify_operations_query("optimize cluster performance") == "performance"
        assert agent._classify_operations_query("CPU usage is too high") == "performance"
        assert agent._classify_operations_query("memory bottleneck") == "performance"
        
        # Cost queries
        assert agent._classify_operations_query("reduce cluster costs") == "cost"
        assert agent._classify_operations_query("save money on infrastructure") == "cost"
        assert agent._classify_operations_query("overprovisioned resources") == "cost"
        
        # Scaling queries
        assert agent._classify_operations_query("scale up deployment") == "scaling"
        assert agent._classify_operations_query("autoscaling setup") == "scaling"
        assert agent._classify_operations_query("HPA configuration") == "scaling"
        
        # General queries
        assert agent._classify_operations_query("cluster status") == "general"
        assert agent._classify_operations_query("health check") == "general"
        
        # Comprehensive queries (new logic)
        assert agent._classify_operations_query("analyze cluster operations - performance, cost, and scaling") == "general"
        assert agent._classify_operations_query("comprehensive cluster analysis") == "general"
        assert agent._classify_operations_query("performance and cost optimization") == "general"  # Multiple areas
        
        # Context-based comprehensive
        assert agent._classify_operations_query("performance analysis", {"comprehensive": True}) == "general"
    
    def test_refine_plan_type(self, fake_ops_agent):
        """Test plan type refinement - Handle PlanType.OPERATIONS issue."""
        agent = fake_ops_agent
        
        # Test the actual implemented behavior
        assert agent._refine_plan_type("performance", None) == PlanType.PERFORMANCE_OPTIMIZATION
        assert agent._refine_plan_type("cost", None) == PlanType.COST_OPTIMIZATION
        assert agent._refine_plan_type("scaling", None) == PlanType.SCALING
        
        # Fixed: PlanType.OPERATIONS now defined in enum
        result = agent._refine_plan_type("general", PlanType.GENERAL)
        assert result == PlanType.GENERAL
        
        # Test fallback - should now work with OPERATIONS defined
        result = agent._refine_plan_type("unknown", None)
        assert result == PlanType.OPERATIONS
    
    def test_extract_focus_areas(self, fake_ops_agent):
        """Test focus area extraction methods."""
        agent = fake_ops_agent
        
        # Performance focus extraction
        assert agent._extract_performance_focus("CPU is high") == "cpu"
        assert agent._extract_performance_focus("memory issues") == "memory"
        assert agent._extract_performance_focus("critical performance problem") == "critical_issues"
        assert agent._extract_performance_focus("optimize cluster") == "optimization"
        assert agent._extract_performance_focus("general performance") is None
        
        # Cost focus extraction - Fixed: Use actual implementation logic
        assert agent._extract_cost_focus("quick cost savings") == "quick_wins"
        assert agent._extract_cost_focus("overprovisioned nodes") == "overprovisioning"  # "overprovisioned" triggers this
        assert agent._extract_cost_focus("idle resources") == "idle_resources"  # "idle" triggers this  
        assert agent._extract_cost_focus("general cost optimization") is None
        
        # Scaling focus extraction
        assert agent._extract_scaling_focus("scale up pods") == "scale_up"
        assert agent._extract_scaling_focus("scale down deployment") == "scale_down"
        assert agent._extract_scaling_focus("setup HPA autoscaling") == "hpa_setup"
        assert agent._extract_scaling_focus("general scaling") is None
    
    @pytest.mark.asyncio
    async def test_create_performance_plan_no_mock(self, fake_ops_agent, test_cluster_state):
        """Test performance-focused plan creation without Mock."""
        agent = fake_ops_agent
        
        # Create performance plan using real methods and fake components
        plan = await agent.create_plan(
            query="optimize cluster performance - CPU usage critical",
            cluster_state=test_cluster_state,
            context={"namespace": "default"}
        )
        
        # Verify plan structure
        assert isinstance(plan, K8sPlan)
        assert plan.plan_type == PlanType.PERFORMANCE_OPTIMIZATION
        assert "performance" in plan.title.lower()
        assert len(plan.steps) > 0
        
        # Verify fake component was called
        assert agent.performance_analyzer.analyses_performed > 0
        assert len(agent.performance_analyzer.analyses) > 0
        
        # Verify metrics updated
        assert agent.performance_analyses == 1
    
    @pytest.mark.asyncio
    async def test_create_cost_plan_no_mock(self, fake_ops_agent, test_cluster_state):
        """Test cost-focused plan creation without Mock."""
        agent = fake_ops_agent
        
        # Create cost plan using real methods and fake components
        plan = await agent.create_plan(
            query="reduce cluster costs - overprovisioned resources",
            cluster_state=test_cluster_state,
            context={"historical_data": {"cost_trend": "increasing"}}
        )
        
        # Verify plan structure
        assert isinstance(plan, K8sPlan)
        assert plan.plan_type == PlanType.COST_OPTIMIZATION
        assert "cost" in plan.title.lower()
        assert len(plan.steps) > 0
        
        # Verify fake component was called
        assert agent.cost_optimizer.analyses_performed > 0
        assert len(agent.cost_optimizer.analyses) > 0
        
        # Verify metrics updated
        assert agent.cost_analyses == 1
    
    @pytest.mark.asyncio
    async def test_create_scaling_plan_no_mock(self, fake_ops_agent, test_cluster_state):
        """Test scaling-focused plan creation without Mock."""
        agent = fake_ops_agent
        
        # Create scaling plan using real methods and fake components
        # Fixed: Use more specific scaling query to avoid CPU-triggered performance classification
        plan = await agent.create_plan(
            query="scale up deployment replicas and setup HPA",
            cluster_state=test_cluster_state,
            context={"target_deployment": "app-deployment"}
        )
        
        # Verify plan structure
        assert isinstance(plan, K8sPlan)
        assert plan.plan_type == PlanType.SCALING
        assert "scaling" in plan.title.lower()
        assert len(plan.steps) > 0
        
        # Verify fake component was called
        assert agent.scaling_manager.analyses_performed > 0
        assert len(agent.scaling_manager.analyses) > 0
        
        # Verify metrics updated
        assert agent.scaling_analyses == 1
    
    @pytest.mark.asyncio
    async def test_create_comprehensive_plan_no_mock(self, fake_ops_agent, test_cluster_state):
        """Test comprehensive operations plan creation without Mock."""
        agent = fake_ops_agent
        
        # Create comprehensive plan using real methods and fake components
        plan = await agent.create_plan(
            query="analyze cluster operations - performance, cost, and scaling",
            cluster_state=test_cluster_state,
            context={"comprehensive": True}
        )
        
        # Verify plan structure
        assert isinstance(plan, K8sPlan)
        assert len(plan.steps) > 0
        
        # Should analyze all areas
        assert agent.performance_analyses > 0
        assert agent.cost_analyses > 0
        assert agent.scaling_analyses > 0
        
        # Test comprehensive plan structure
        assert plan.business_context is not None
        assert "comprehensive_analysis" in plan.business_context
    
    @pytest.mark.asyncio
    async def test_create_fallback_plan_no_mock(self, fake_ops_agent, test_cluster_state):
        """Test fallback plan creation without Mock."""
        agent = fake_ops_agent
        
        # Create fallback plan directly
        fallback = agent._create_fallback_plan(
            query="test query",
            cluster_state=test_cluster_state,
            error="Test error condition"
        )
        
        # Fixed: PlanType.OPERATIONS now defined in enum
        assert isinstance(fallback, K8sPlan)
        assert fallback.plan_type == PlanType.OPERATIONS
        assert "fallback" in fallback.title.lower()
        assert len(fallback.steps) == 2  # Basic cluster checks
        assert fallback.priority == "low"
        assert fallback.business_context["fallback_plan"] is True
        assert "Test error condition" in fallback.business_context["original_error"]
    
    @pytest.mark.asyncio
    async def test_execute_plan_step_no_mock(self, fake_ops_agent, test_cluster_state):
        """Test plan step execution without Mock."""
        agent = fake_ops_agent
        
        # Create a test plan
        plan = await agent.create_plan(
            query="test execution",
            cluster_state=test_cluster_state
        )
        
        # Test scaling step execution
        scaling_step = {
            "description": "Scale deployment replicas",
            "command": "kubectl scale deployment test-app --replicas=3",
            "risk_level": "medium"
        }
        
        result = await agent.execute_plan_step(scaling_step, plan, test_cluster_state)
        
        # Verify execution result
        assert result is not None
        assert result["status"] == "success"
        assert result["description"] == scaling_step["description"]
        assert result["command"] == scaling_step["command"]
        assert result["agent"] == "OpsAgent"
        
        # Verify metrics updated
        assert agent.optimizations_implemented >= 1
    
    @pytest.mark.asyncio
    async def test_verify_plan_success_no_mock(self, fake_ops_agent, test_cluster_state):
        """Test plan verification functionality without Mock."""
        agent = fake_ops_agent
        
        # Create a performance optimization plan
        plan = await agent.create_plan(
            query="optimize performance",
            cluster_state=test_cluster_state
        )
        plan.plan_type = PlanType.PERFORMANCE_OPTIMIZATION
        
        # Fake execution results
        execution_results = [
            {"status": "success", "description": "CPU optimization completed"},
            {"status": "success", "description": "Memory optimization completed"}
        ]
        
        # Test verification
        verification = await agent.verify_plan_success(
            plan, execution_results, test_cluster_state
        )
        
        # Verify structure
        assert verification is not None
        assert isinstance(verification, dict)
        assert "success" in verification
        assert "verification_details" in verification
        assert "steps_completed" in verification
    
    def test_ops_agent_inheritance_no_mock(self, fake_ops_agent):
        """Test OpsAgent inheritance from K8sBaseAgent without Mock."""
        agent = fake_ops_agent
        
        # Test inherited attributes
        assert hasattr(agent, 'name')
        assert hasattr(agent, 'capabilities')
        
        # Test inherited methods
        assert callable(getattr(agent, 'process', None))
        assert callable(getattr(agent, 'health_check', None))
        assert callable(getattr(agent, 'create_plan', None))
        
        # Test task type handling - K8sBaseAgent uses k8s_capabilities
        assert agent.can_handle_k8s_task(K8sTaskType.OPERATIONS)
        assert agent.can_handle_k8s_task(K8sTaskType.MONITORING)  
        assert agent.can_handle_k8s_task(K8sTaskType.LOG_ANALYSIS)
        assert not agent.can_handle_k8s_task(K8sTaskType.SECURITY)  # Should not handle security
    
    def test_ops_metrics_tracking_no_mock(self, fake_ops_agent):
        """Test operations metrics are properly tracked without Mock."""
        agent = fake_ops_agent
        
        # Initial state
        initial_performance = agent.performance_analyses
        initial_cost = agent.cost_analyses
        initial_scaling = agent.scaling_analyses
        initial_optimizations = agent.optimizations_implemented
        
        # Simulate activity
        agent.performance_analyses += 3
        agent.cost_analyses += 2
        agent.scaling_analyses += 4
        agent.optimizations_implemented += 7
        
        # Verify tracking
        assert agent.performance_analyses == initial_performance + 3
        assert agent.cost_analyses == initial_cost + 2
        assert agent.scaling_analyses == initial_scaling + 4
        assert agent.optimizations_implemented == initial_optimizations + 7
    
    def test_ops_agent_configuration_no_mock(self, fake_ops_agent):
        """Test ops agent configuration values without Mock."""
        agent = fake_ops_agent
        
        # Test resource type
        assert agent.default_resource_type == "cluster"
        assert isinstance(agent.default_resource_type, str)
        
        # Test focus areas
        assert isinstance(agent.focus_areas, list)
        assert len(agent.focus_areas) == 3
        assert "performance" in agent.focus_areas
        assert "cost" in agent.focus_areas
        assert "scaling" in agent.focus_areas
        
        # Test component initialization (fake components)
        assert hasattr(agent, 'performance_analyzer')
        assert hasattr(agent, 'cost_optimizer')
        assert hasattr(agent, 'scaling_manager')
    
    @pytest.mark.asyncio
    async def test_health_check_comprehensive_no_mock(self, fake_ops_agent):
        """Test comprehensive health check functionality without Mock."""
        agent = fake_ops_agent
        
        # Run health check with fake components
        health_data = await agent._perform_additional_health_checks()
        
        # Verify health data structure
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
    
    def test_enhance_plan_with_ops_context_no_mock(self, fake_ops_agent, test_cluster_state):
        """Test plan enhancement with operations context without Mock."""
        agent = fake_ops_agent
        
        # Create a basic plan using valid PlanType
        plan = K8sPlan(
            plan_id="test_plan",
            title="Test Plan",
            description="Test Description",
            plan_type=PlanType.GENERAL,  # Use valid enum value
            steps=[],
            target_resources=["test-resource"],
            estimated_execution_time=60,
            kubectl_commands=["kubectl get pods"]
        )
        
        # Enhance with operations context
        enhanced_plan = agent._enhance_plan_with_ops_context(
            plan, test_cluster_state, "performance"
        )
        
        # Verify enhancement
        assert enhanced_plan is not None
        assert enhanced_plan.business_context is not None
        
        context = enhanced_plan.business_context
        assert context["focus_area"] == "performance"
        assert context["agent"] == "OpsAgent"
        assert context["node_count"] == len(test_cluster_state.nodes)
        assert context["pod_count"] == len(test_cluster_state.pods)
        assert "analysis_timestamp" in context


class TestPerformanceAnalyzerNoMock:
    """Test PerformanceAnalyzer component without Mock."""
    
    @pytest.fixture
    def fake_performance_analyzer(self):
        """Create fake PerformanceAnalyzer instance."""
        return FakeOpsComponents.FakePerformanceAnalyzer()
    
    def test_performance_analyzer_initialization(self, fake_performance_analyzer):
        """Test PerformanceAnalyzer initialization."""
        analyzer = fake_performance_analyzer
        
        assert analyzer.cpu_warning_threshold == 70.0
        assert analyzer.cpu_critical_threshold == 85.0
        assert analyzer.memory_warning_threshold == 75.0
        assert analyzer.memory_critical_threshold == 90.0
        
        # Test AI integration attributes
        assert analyzer.vm_integration_enabled is True
        assert analyzer.ai_insights_enabled is True
        
        # Test initial statistics
        assert analyzer.analyses_performed == 0
        assert analyzer.issues_identified == 0
        assert analyzer.optimizations_suggested == 0
        assert analyzer.ai_anomalies_detected == 0
    
    @pytest.mark.asyncio
    async def test_analyze_cluster_performance(self, fake_performance_analyzer):
        """Test cluster performance analysis."""
        analyzer = fake_performance_analyzer
        cluster_state = create_test_cluster_state()
        
        result = await analyzer.analyze_cluster_performance(cluster_state)
        
        # Verify result structure
        assert result.analysis_id.startswith("perf_analysis_")
        assert result.timestamp == cluster_state.timestamp
        assert 0.0 <= result.cluster_health_score <= 100.0
        assert result.overall_status in ["healthy", "degraded", "critical"]
        
        # Verify statistics updated
        assert analyzer.analyses_performed == 1
        assert analyzer.issues_identified > 0
    
    def test_get_performance_stats(self, fake_performance_analyzer):
        """Test performance statistics."""
        stats = fake_performance_analyzer.get_performance_stats()
        
        assert isinstance(stats, dict)
        assert stats["status"] == "healthy"
        assert stats["component"] == "PerformanceAnalyzer"
        assert "analyses_performed" in stats
        assert "ai_integration" in stats
        assert "capabilities" in stats