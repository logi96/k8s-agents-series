"""Test Critical Path Implementation - PEE Cycle Integration Tests.

Critical Path 구현 검증을 위한 핵심 테스트:
1. 각 에이전트별 PEE 매니저 초기화
2. 데이터 모델 호환성 검증  
3. MCP 클라이언트 기본 연결 테스트
4. PEE 사이클 기본 실행 흐름 검증
"""

import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from agents.shared.data_models import (
    ExecutionContext, ExecutionPlan, ExecutionStatus, TaskType, Priority,
    ExecutionStep, AgentResponse, ToolResult, Recommendation
)
from agents.shared.cluster_state_models import ClusterState, NodeInfo, PodInfo, NamespaceInfo
from agents.shared.evaluation_models import K8sPlan, PlanType
from agents.ops_agent.pee_ops_manager import OpsAgentPEEManager
from agents.security_agent.pee_security_manager import SecurityAgentPEEManager  
from agents.deployment_agent.pee_deployment_manager import DeploymentAgentPEEManager
from mcp_wrappers.kom_mcp.client import KomMCPClient, KOMCommandResult
from mcp_wrappers.kubescape_mcp.client import KubescapeMCPClient, KubescapeScanResult


class TestCriticalPathImplementation:
    """Critical Path 구현 검증 테스트 클래스."""
    
    @pytest.fixture
    def mock_cluster_state(self):
        """Mock cluster state for testing."""
        return ClusterState(
            cluster_name="test-cluster",
            nodes=[
                NodeInfo(
                    name="node-1",
                    status="Ready",
                    cpu_capacity="4",
                    memory_capacity="8Gi",
                    labels={"node-role": "worker"}
                )
            ],
            pods=[
                PodInfo(
                    name="test-pod",
                    namespace="default",
                    node_name="node-1",
                    phase="Running",
                    labels={"app": "test-app"}
                )
            ],
            namespaces=[
                NamespaceInfo(name="default", status="Active"),
                NamespaceInfo(name="kube-system", status="Active")
            ]
        )
    
    @pytest.mark.asyncio
    async def test_data_models_creation(self):
        """데이터 모델 생성 및 호환성 테스트."""
        # ExecutionStep 생성 테스트
        step = ExecutionStep(
            id="test_step_01",
            description="Test step",
            command="kubectl get nodes",
            expected_outcome="List of nodes",
            validation="echo 'validated'"
        )
        assert step.id == "test_step_01"
        assert step.status == ExecutionStatus.PENDING
        assert step.retry_count == 0
        
        # ExecutionPlan 생성 테스트
        plan = ExecutionPlan(
            id="test_plan_01",
            name="Test Plan",
            description="Test execution plan",
            task_type=TaskType.OPERATIONS,
            steps=[step]
        )
        assert plan.id == "test_plan_01" 
        assert plan.progress == 0.0
        assert len(plan.steps) == 1
        
        # ExecutionContext 생성 테스트
        context = ExecutionContext(plan)
        assert context.plan == plan
        assert context.current_step_index == 0
        
        current_step = context.get_current_step()
        assert current_step == step
        
        # Recommendation 생성 및 변환 테스트
        recommendation = Recommendation(
            title="Test Recommendation",
            description="Test recommendation description",
            category="performance",
            priority=Priority.HIGH,
            commands=["kubectl top nodes", "kubectl describe nodes"]
        )
        
        execution_plan = recommendation.to_execution_plan()
        assert execution_plan.name == "Execute: Test Recommendation"
        assert len(execution_plan.steps) == 2
    
    @pytest.mark.asyncio
    async def test_ops_agent_pee_manager_initialization(self):
        """OpsAgent PEE Manager 초기화 테스트."""
        ops_pee = OpsAgentPEEManager("TestOpsAgent")
        
        assert ops_pee.agent_name == "TestOpsAgent"
        assert ops_pee.performance_analyzer is not None
        assert ops_pee.cost_optimizer is not None
        assert ops_pee.scaling_manager is not None
        
        # 설정 검증
        assert ops_pee.enable_cost_optimization is True
        assert ops_pee.enable_performance_optimization is True
        assert ops_pee.enable_auto_scaling is True
        
        # 통계 검증
        stats = ops_pee.get_ops_stats()
        assert "performance_analyses" in stats
        assert "cost_analyses" in stats
        assert "autonomous_actions_taken" in stats
    
    @pytest.mark.asyncio
    async def test_security_agent_pee_manager_initialization(self):
        """SecurityAgent PEE Manager 초기화 테스트."""
        security_pee = SecurityAgentPEEManager("TestSecurityAgent")
        
        assert security_pee.agent_name == "TestSecurityAgent"
        assert security_pee.vulnerability_scanner is not None
        assert security_pee.compliance_checker is not None
        assert security_pee.policy_manager is not None
        
        # 설정 검증
        assert security_pee.enable_vulnerability_scanning is True
        assert security_pee.enable_compliance_checking is True
        assert security_pee.enable_policy_enforcement is True
        assert security_pee.auto_quarantine_threshold == 8.0
        
        # 통계 검증
        stats = security_pee.get_security_stats()
        assert "vulnerability_scans" in stats
        assert "compliance_checks" in stats
        assert "security_violations_found" in stats
    
    @pytest.mark.asyncio
    async def test_deployment_agent_pee_manager_initialization(self):
        """DeploymentAgent PEE Manager 초기화 테스트."""
        deployment_pee = DeploymentAgentPEEManager("TestDeploymentAgent")
        
        assert deployment_pee.agent_name == "TestDeploymentAgent"
        assert deployment_pee.gitops_manager is not None
        assert deployment_pee.rollback_manager is not None
        
        # 설정 검증
        assert deployment_pee.enable_auto_deployment is True
        assert deployment_pee.enable_auto_rollback is True
        assert deployment_pee.enable_gitops_sync is True
        assert deployment_pee.deployment_timeout_minutes == 15
        
        # 통계 검증
        stats = deployment_pee.get_deployment_stats()
        assert "deployments_analyzed" in stats
        assert "deployments_executed" in stats
        assert "rollbacks_performed" in stats
    
    @pytest.mark.asyncio
    @patch('agents.shared.mcp_state_collector.get_state_collector')
    @patch('agents.shared.flash_llm_evaluator.get_flash_evaluator')
    async def test_ops_agent_create_plan(self, mock_flash_evaluator, mock_state_collector, mock_cluster_state):
        """OpsAgent PEE Manager 계획 생성 테스트."""
        # Mock setup
        mock_state_collector.return_value = AsyncMock()
        mock_flash_evaluator.return_value = MagicMock()
        
        ops_pee = OpsAgentPEEManager("TestOpsAgent")
        
        # Mock the analysis components
        with patch.object(ops_pee.performance_analyzer, 'analyze_cluster_performance', new_callable=AsyncMock) as mock_perf:
            with patch.object(ops_pee.cost_optimizer, 'analyze_cluster_costs', new_callable=AsyncMock) as mock_cost:
                with patch.object(ops_pee.scaling_manager, 'analyze_scaling_opportunities', new_callable=AsyncMock) as mock_scaling:
                    
                    # Setup mock returns
                    mock_perf.return_value = MagicMock()
                    mock_perf.return_value.bottlenecks = []
                    mock_perf.return_value.critical_bottlenecks = []
                    
                    mock_cost.return_value = MagicMock()
                    mock_cost.return_value.potential_total_savings = 100.0
                    mock_cost.return_value.quick_wins = []
                    mock_cost.return_value.total_monthly_cost = 1000.0
                    
                    mock_scaling.return_value = MagicMock()
                    mock_scaling.return_value.recommendations = []
                    
                    # Test plan creation
                    plan = await ops_pee._create_plan(
                        query="Optimize cluster performance and reduce costs",
                        cluster_state=mock_cluster_state,
                        context={"priority": "high"}
                    )
                    
                    # Verify plan structure
                    assert isinstance(plan, K8sPlan)
                    assert plan.plan_type in [PlanType.COST_OPTIMIZATION, PlanType.PERFORMANCE_OPTIMIZATION, PlanType.GENERAL]
                    assert len(plan.steps) > 0
                    assert plan.business_context is not None
                    assert plan.technical_context is not None
    
    @pytest.mark.asyncio
    async def test_kom_mcp_client_basic_functionality(self):
        """KOM MCP 클라이언트 기본 기능 테스트."""
        with patch('aiohttp.ClientSession') as mock_session:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.json = AsyncMock(return_value={
                "result": {
                    "success": True,
                    "output": "test output",
                    "exit_code": 0
                }
            })
            
            mock_session_instance = AsyncMock()
            mock_session_instance.post.return_value.__aenter__.return_value = mock_response
            mock_session.return_value = mock_session_instance
            
            async with KomMCPClient("http://localhost:8081") as kom_client:
                result = await kom_client.execute_kubectl("get nodes")
                
                assert isinstance(result, KOMCommandResult)
                assert result.success is True
                assert result.output == "test output"
                assert result.exit_code == 0
                assert result.command == "get nodes"
    
    @pytest.mark.asyncio
    async def test_kubescape_mcp_client_basic_functionality(self):
        """Kubescape MCP 클라이언트 기본 기능 테스트."""
        with patch('aiohttp.ClientSession') as mock_session:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.json = AsyncMock(return_value={
                "result": {
                    "summary": {
                        "total_resources": 10,
                        "failed_resources": 2,
                        "risk_score": 7.5
                    },
                    "top_issues": ["High CPU usage", "Missing security context"],
                    "recommendations": ["Add resource limits", "Enable security policies"]
                }
            })
            
            mock_session_instance = AsyncMock()
            mock_session_instance.post.return_value.__aenter__.return_value = mock_response
            mock_session.return_value = mock_session_instance
            
            async with KubescapeMCPClient("http://localhost:8080") as kubescape_client:
                result = await kubescape_client.scan_security(target="cluster", framework="nsa")
                
                assert isinstance(result, KubescapeScanResult)
                assert result.total_resources == 10
                assert result.failed_resources == 2
                assert result.risk_score == 7.5
                assert result.framework == "nsa"
                assert len(result.top_issues) == 2
                assert len(result.recommendations) == 2
    
    @pytest.mark.asyncio
    async def test_pee_cycle_basic_workflow(self, mock_cluster_state):
        """PEE 사이클 기본 워크플로우 테스트."""
        ops_pee = OpsAgentPEEManager("TestOpsAgent")
        
        # Mock all the dependencies
        with patch.object(ops_pee, '_ensure_initialized', return_value=True):
            with patch.object(ops_pee, '_create_plan') as mock_create_plan:
                with patch.object(ops_pee, '_execute_plan', new_callable=AsyncMock) as mock_execute:
                    with patch.object(ops_pee, '_verify_execution_success', new_callable=AsyncMock) as mock_verify:
                        
                        # Setup mocks
                        mock_plan = K8sPlan(
                            plan_id="test_plan",
                            plan_type=PlanType.GENERAL,
                            title="Test Plan",
                            description="Test Description",
                            steps=[{
                                "description": "Test step",
                                "command": "kubectl get nodes",
                                "risk_level": "low"
                            }],
                            kubectl_commands=["kubectl get nodes"]
                        )
                        mock_create_plan.return_value = mock_plan
                        mock_execute.return_value = [{"status": "success", "output": "test"}]
                        mock_verify.return_value = {"success": True, "reason": "All good"}
                        
                        # Mock the state collector and flash evaluator
                        with patch('agents.shared.mcp_state_collector.get_state_collector') as mock_state_collector:
                            with patch('agents.shared.flash_llm_evaluator.get_flash_evaluator') as mock_flash_evaluator:
                                
                                mock_state_collector.return_value = AsyncMock()
                                mock_state_collector.return_value.collect_cluster_state = AsyncMock(return_value=mock_cluster_state)
                                
                                mock_flash_eval_instance = MagicMock()
                                mock_flash_eval_instance.evaluate_plan = AsyncMock()
                                mock_flash_eval_instance.evaluate_plan.return_value = MagicMock()
                                mock_flash_eval_instance.evaluate_plan.return_value.is_approved.return_value = True
                                mock_flash_eval_instance.evaluate_plan.return_value.overall_score = 85.0
                                mock_flash_evaluator.return_value = mock_flash_eval_instance
                                
                                # Execute PEE cycle
                                cycle_state = await ops_pee.execute_pee_cycle(
                                    query="Test query for optimization",
                                    context={"test": True}
                                )
                                
                                # Verify results
                                assert cycle_state is not None
                                assert cycle_state.agent_name == "TestOpsAgent"
                                assert cycle_state.query == "Test query for optimization"
                                
                                # Verify mocks were called
                                mock_create_plan.assert_called_once()
                                mock_execute.assert_called_once()
                                mock_verify.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_agent_response_compatibility(self):
        """에이전트 응답 호환성 테스트."""
        # AgentResponse 생성 테스트
        response = AgentResponse(
            status="success",
            agent_name="TestAgent",
            task_type=TaskType.OPERATIONS,
            summary="Test operation completed",
            data={"result": "test_data"},
            recommendations=["Consider optimization", "Monitor performance"]
        )
        
        assert response.status == "success"
        assert response.agent_name == "TestAgent"
        assert response.task_type == TaskType.OPERATIONS
        assert len(response.recommendations) == 2
        assert response.data["result"] == "test_data"
        
        # ToolResult 생성 테스트
        tool_result = ToolResult(
            tool_name="kubectl",
            command="get nodes",
            status="success",
            output="node1 Ready",
            duration=1.5
        )
        
        assert tool_result.tool_name == "kubectl"
        assert tool_result.status == "success"
        assert tool_result.duration == 1.5
    
    def test_integration_configuration_consistency(self):
        """통합 구성 일관성 테스트."""
        # 각 에이전트별 PEE 매니저 생성
        ops_pee = OpsAgentPEEManager()
        security_pee = SecurityAgentPEEManager()
        deployment_pee = DeploymentAgentPEEManager()
        
        # 공통 설정 검증
        assert ops_pee.enable_automatic_retry is True
        assert security_pee.enable_automatic_retry is True
        assert deployment_pee.enable_automatic_retry is True
        
        # 각 에이전트별 고유 설정 검증
        assert ops_pee.enable_cost_optimization is True
        assert security_pee.enable_vulnerability_scanning is True
        assert deployment_pee.enable_auto_deployment is True
        
        # 통계 메서드 존재 확인
        assert hasattr(ops_pee, 'get_ops_stats')
        assert hasattr(security_pee, 'get_security_stats')
        assert hasattr(deployment_pee, 'get_deployment_stats')
    
    @pytest.mark.asyncio
    async def test_error_handling_robustness(self, mock_cluster_state):
        """에러 처리 견고성 테스트."""
        ops_pee = OpsAgentPEEManager("TestOpsAgent")
        
        # 분석 실패 시 fallback 계획 테스트
        with patch.object(ops_pee.performance_analyzer, 'analyze_cluster_performance', side_effect=Exception("Analysis failed")):
            with patch.object(ops_pee.cost_optimizer, 'analyze_cluster_costs', side_effect=Exception("Cost analysis failed")):
                
                plan = await ops_pee._create_plan(
                    query="Test error handling",
                    cluster_state=mock_cluster_state
                )
                
                # Fallback 계획이 생성되는지 확인
                assert isinstance(plan, K8sPlan)
                assert "Fallback" in plan.title
                assert len(plan.steps) > 0
                assert plan.business_context.get("fallback_mode") is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])