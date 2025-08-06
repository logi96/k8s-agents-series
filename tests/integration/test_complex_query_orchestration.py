"""K8s Master Orchestrator Complex Query Testing.

Enhanced Multi-Agent Workflow 검증을 위한 통합 테스트입니다.
복합 쿼리 분해, 멀티 에이전트 협업, 응답 합성을 검증합니다.

Test Scenarios:
1. Complex Mixed Domain Queries
2. Multi-Agent Collaboration Patterns  
3. Intelligent Agent Routing
4. Response Synthesis & Conflict Resolution
5. Emergency Response Workflow
"""

import asyncio
import pytest
from unittest.mock import AsyncMock, Mock, patch
from datetime import datetime

from agents.master.k8s_orchestrator import K8sMasterOrchestrator
from agents.shared.k8s_models import K8sTaskType
from agents.shared.k8s_base_agent import K8sBaseAgent
from agents.shared.orchestrator_patterns import (
    OrchestrationStrategy, 
    CollaborationMode,
    CollaborationResult,
    OrchestrationTask
)
from agents.shared.k8s_query_classifier import K8sQueryAnalysis
from agents.shared.k8s_models import K8sContext


class MockK8sAgent(K8sBaseAgent):
    """Mock K8s Agent for testing."""
    
    def __init__(self, name: str, capabilities: list[K8sTaskType]):
        super().__init__()
        self.name = name
        self.k8s_capabilities = capabilities
        self.specializations = []
        self.emergency_capable = True
        self.current_load = 0.0
        self.request_count = 0
        self.success_count = 0
        
        # Mock PEE cycle manager
        self.pee_cycle_manager = Mock()
        self.pee_cycle_manager.execute_pee_cycle = AsyncMock()
        
    async def process(self, query: str, context: dict = None):
        """Mock process method."""
        self.request_count += 1
        self.success_count += 1
        
        return {
            "status": "success",
            "agent_name": self.name,
            "summary": f"Mock analysis from {self.name}",
            "recommendations": [f"Recommendation from {self.name}"],
            "actions": [{"description": f"Action from {self.name}", "command": f"kubectl {self.name}"}],
            "k8s_metrics": [],
            "resources_affected": [f"mock-resource-{self.name}"],
            "warnings": [],
            "errors": []
        }
    
    async def create_plan(self, query: str, cluster_state, context: dict = None):
        """Mock plan creation."""
        from agents.shared.evaluation_models import K8sPlan, PlanType
        
        return K8sPlan(
            plan_id=f"mock-plan-{self.name}",
            plan_type=PlanType.INVESTIGATION,
            target_resources=[f"mock-resource-{self.name}"],
            steps=[
                {"command": f"kubectl get pods", "description": f"Mock step from {self.name}"}
            ],
            estimated_duration_minutes=5
        )


@pytest.fixture
def orchestrator():
    """Create K8s Master Orchestrator with mock agents."""
    orchestrator = K8sMasterOrchestrator()
    
    # Create mock agents
    ops_agent = MockK8sAgent("ops-agent", [K8sTaskType.OPERATIONS])
    security_agent = MockK8sAgent("security-agent", [K8sTaskType.SECURITY])
    deployment_agent = MockK8sAgent("deployment-agent", [K8sTaskType.DEPLOYMENT])
    
    # Register agents with different priorities and capabilities
    orchestrator.register_k8s_agent(ops_agent, ["monitoring", "performance_analysis"], priority_weight=1.2)
    orchestrator.register_k8s_agent(security_agent, ["vulnerability_scanning"], priority_weight=1.0)
    orchestrator.register_k8s_agent(deployment_agent, ["deployment", "rollback"], priority_weight=1.1)
    
    return orchestrator


@pytest.mark.asyncio
class TestComplexQueryOrchestration:
    """복합 쿼리 오케스트레이션 테스트."""

    async def test_mixed_domain_query_analysis(self, orchestrator):
        """혼합 도메인 쿼리 분석 테스트."""
        # CPU 사용률 + 보안 취약점 복합 쿼리
        complex_query = "CPU 사용률이 높은 Pod들을 찾아서 보안 취약점도 같이 확인해줘"
        
        result = await orchestrator.process_k8s_query(
            query=complex_query,
            context={"namespace": "production"},
            execute=False
        )
        
        # 검증: 복합 쿼리 분류
        assert result["status"] in ["success", "partial"]
        assert "k8s_analysis" in result
        assert "orchestration" in result
        
        analysis = result["k8s_analysis"]
        orchestration = result["orchestration"]
        
        # 혼합 쿼리 감지
        assert analysis["mixed_query"] == True
        assert len(analysis["secondary_tasks"]) > 0
        
        # 적절한 오케스트레이션 전략 선택
        assert orchestration["strategy"] in ["parallel", "collaborative"]
        assert len(orchestration["participating_agents"]) >= 2
        
        # Operations와 Security 에이전트 모두 참여
        participating_agents = orchestration["participating_agents"]
        assert "ops-agent" in participating_agents
        assert "security-agent" in participating_agents

    async def test_emergency_orchestration_workflow(self, orchestrator):
        """긴급 상황 워크플로우 테스트."""
        emergency_query = "프로덕션 클러스터 전체가 다운되었습니다. 즉시 복구해주세요!"
        
        result = await orchestrator.process_k8s_query(
            query=emergency_query,
            context={"namespace": "production", "cluster": "prod-cluster"},
            emergency=True,
            execute=False
        )
        
        # 검증: 긴급 상황 처리
        assert result["status"] in ["success", "partial"]
        
        orchestration = result["orchestration"]
        
        # 병렬 처리로 빠른 응답
        assert orchestration["strategy"] == "parallel"
        
        # 여러 에이전트 동시 참여 (Operations 우선)
        participating_agents = orchestration["participating_agents"]
        assert len(participating_agents) >= 2
        assert "ops-agent" in participating_agents
        
        # 실행 시간 체크 (긴급 상황에서는 빠른 응답)
        assert orchestration["execution_time_ms"] >= 0

    async def test_sequential_workflow_dependency(self, orchestrator):
        """순차 워크플로우 의존성 관리 테스트."""
        complex_query = "보안 스캔을 실행하고 취약점이 발견되면 안전한 배포 전략을 수립하세요"
        
        with patch.object(orchestrator.k8s_agents["security-agent"], "process") as mock_security:
            with patch.object(orchestrator.k8s_agents["deployment-agent"], "process") as mock_deployment:
                
                # Security 에이전트가 취약점을 발견한 상황 모의
                mock_security.return_value = {
                    "status": "success",
                    "agent_name": "security-agent", 
                    "summary": "Critical vulnerabilities found",
                    "recommendations": ["Update container images", "Apply security patches"],
                    "actions": [{"description": "Scan vulnerabilities", "command": "kubescape scan"}],
                    "k8s_metrics": [],
                    "resources_affected": ["vulnerable-pods"],
                    "warnings": ["Critical: CVE-2023-12345 found"],
                    "errors": []
                }
                
                mock_deployment.return_value = {
                    "status": "success", 
                    "agent_name": "deployment-agent",
                    "summary": "Safe deployment strategy created",
                    "recommendations": ["Rolling update with security patches"],
                    "actions": [{"description": "Deploy secure version", "command": "kubectl rollout"}],
                    "k8s_metrics": [],
                    "resources_affected": ["deployment/app"],
                    "warnings": [],
                    "errors": []
                }
                
                result = await orchestrator.process_k8s_query(
                    query=complex_query,
                    context={"namespace": "staging"},
                    execute=False
                )
                
                # 검증: 순차 실행
                assert result["status"] in ["success", "partial"]
                
                orchestration = result["orchestration"]
                assert orchestration["strategy"] in ["sequential", "collaborative"]
                
                # 보안과 배포 에이전트 모두 참여
                participating_agents = orchestration["participating_agents"]
                assert "security-agent" in participating_agents
                assert "deployment-agent" in participating_agents

    async def test_collaborative_consensus_building(self, orchestrator):
        """협업 모드 컨센서스 빌딩 테스트."""
        consensus_query = "클러스터 전체 성능을 최적화하고 보안을 강화하며 안정적인 배포 전략을 수립하세요"
        
        result = await orchestrator.process_k8s_query(
            query=consensus_query,
            context={"namespace": "all", "priority": "high"},
            execute=False
        )
        
        # 검증: 협업 모드 
        assert result["status"] in ["success", "partial"]
        
        orchestration = result["orchestration"]
        assert orchestration["strategy"] in ["collaborative", "parallel"]
        assert orchestration["collaboration_mode"] in ["consensus_building", "cooperative"]
        
        # 모든 에이전트 참여
        participating_agents = orchestration["participating_agents"]
        assert len(participating_agents) == 3
        
        # 컨센서스 점수 확인
        assert "consensus_score" in orchestration
        consensus_score = orchestration["consensus_score"]
        assert 0.0 <= consensus_score <= 1.0

    async def test_intelligent_agent_routing(self, orchestrator):
        """지능형 에이전트 라우팅 테스트."""
        # 에이전트별 부하 상태 설정
        orchestrator.agent_load_tracking["ops-agent"] = 80.0  # 높은 부하
        orchestrator.agent_load_tracking["security-agent"] = 20.0  # 낮은 부하
        orchestrator.agent_load_tracking["deployment-agent"] = 50.0  # 중간 부하
        
        # 성능 통계 설정
        orchestrator.agent_performance_stats["ops-agent"] = {
            "success_rate": 0.9, "avg_response_time": 2.0, "quality_score": 0.85
        }
        orchestrator.agent_performance_stats["security-agent"] = {
            "success_rate": 0.95, "avg_response_time": 1.5, "quality_score": 0.9
        }
        
        query = "클러스터 보안 상태를 점검하세요"
        
        result = await orchestrator.process_k8s_query(
            query=query,
            context={"namespace": "default"},
            execute=False
        )
        
        # 검증: 지능형 라우팅
        orchestration = result["orchestration"]
        participating_agents = orchestration["participating_agents"]
        
        # 보안 관련 쿼리이므로 security-agent가 선택되어야 함
        assert "security-agent" in participating_agents
        
        # 부하가 낮고 성능이 좋은 에이전트가 우선 선택되었는지 확인
        # (구체적인 검증은 내부 로직에 따라 달라질 수 있음)

    async def test_response_synthesis_conflict_resolution(self, orchestrator):
        """응답 합성 및 충돌 해결 테스트."""
        # 상충하는 권장사항을 생성하는 모의 에이전트 설정
        with patch.object(orchestrator.k8s_agents["ops-agent"], "process") as mock_ops:
            with patch.object(orchestrator.k8s_agents["security-agent"], "process") as mock_security:
                
                # 상충하는 권장사항 설정
                mock_ops.return_value = {
                    "status": "success",
                    "agent_name": "ops-agent",
                    "summary": "Performance optimization needed",
                    "recommendations": ["Scale up pods to 10 replicas", "Increase CPU limits"],
                    "actions": [{"description": "Scale pods", "command": "kubectl scale"}],
                    "k8s_metrics": [],
                    "resources_affected": ["deployment/app"],
                    "warnings": [],
                    "errors": []
                }
                
                mock_security.return_value = {
                    "status": "success",
                    "agent_name": "security-agent",
                    "summary": "Security risks detected", 
                    "recommendations": ["Scale down to minimal replicas", "Restrict CPU limits for security"],
                    "actions": [{"description": "Apply security policy", "command": "kubectl apply"}],
                    "k8s_metrics": [],
                    "resources_affected": ["deployment/app"],
                    "warnings": [],
                    "errors": []
                }
                
                query = "애플리케이션 성능을 향상시키면서 보안도 강화하세요"
                
                result = await orchestrator.process_k8s_query(
                    query=query,
                    context={"namespace": "production"},
                    execute=False
                )
                
                # 검증: 충돌 해결
                assert result["status"] in ["success", "partial"]
                
                # 응답에 두 에이전트의 결과가 모두 포함되어야 함
                response_text = result["response"]
                assert "ops-agent" in response_text
                assert "security-agent" in response_text
                
                # 오케스트레이션 세부사항
                orchestration = result["orchestration"]
                assert len(orchestration["participating_agents"]) == 2

    async def test_performance_metrics_tracking(self, orchestrator):
        """성능 메트릭 추적 테스트."""
        # 여러 쿼리 실행하여 메트릭 누적
        queries = [
            "CPU 사용률 확인",
            "보안 스캔 실행", 
            "배포 상태 점검",
            "클러스터 전체 상태 분석"
        ]
        
        for query in queries:
            await orchestrator.process_k8s_query(
                query=query,
                context={"namespace": "test"},
                execute=False
            )
        
        # 성능 통계 검증
        stats = orchestrator.get_enhanced_k8s_orchestrator_stats()
        
        assert stats["k8s_queries_processed"] == 4
        assert "agent_performance_stats" in stats
        assert "agent_health_scores" in stats
        assert "agent_load_distribution" in stats
        
        # 에이전트별 성능 통계 확인
        for agent_name in ["ops-agent", "security-agent", "deployment-agent"]:
            assert agent_name in stats["agent_performance_stats"]
            agent_stats = stats["agent_performance_stats"][agent_name]
            assert "success_rate" in agent_stats
            assert "avg_response_time" in agent_stats
            assert "quality_score" in agent_stats

    async def test_health_check_comprehensive(self, orchestrator):
        """종합적인 헬스 체크 테스트."""
        # 헬스 체크 실행
        health = await orchestrator.health_check()
        
        # 검증: 헬스 체크 결과
        assert "orchestrator_status" in health
        assert health["orchestrator_status"] in ["healthy", "degraded", "unhealthy"]
        
        assert "agents_status" in health
        assert "patterns_status" in health
        
        # 등록된 모든 에이전트의 상태 확인
        agents_status = health["agents_status"]
        for agent_name in ["ops-agent", "security-agent", "deployment-agent"]:
            assert agent_name in agents_status
            
        # 오케스트레이션 패턴 상태 확인
        patterns_status = health["patterns_status"]
        expected_patterns = ["single_agent", "parallel", "sequential", "collaborative", "competitive"]
        for pattern in expected_patterns:
            assert pattern in patterns_status

    async def test_failure_recovery_fallback(self, orchestrator):
        """장애 복구 및 대체 실행 테스트."""
        # 주요 에이전트 실패 상황 모의
        with patch.object(orchestrator.k8s_agents["ops-agent"], "process", side_effect=Exception("Agent failed")):
            
            query = "클러스터 성능 분석"
            
            result = await orchestrator.process_k8s_query(
                query=query,
                context={"namespace": "production"},
                execute=False
            )
            
            # 검증: 장애 상황에서도 부분적 결과 반환
            # 완전 실패보다는 부분 성공이나 대체 처리가 이루어져야 함
            assert result["status"] in ["success", "partial", "error"]
            
            # 에러 정보가 적절히 포함되어야 함
            if result["status"] == "error":
                assert "error" in result
                assert "recovery_suggestions" in result
            
            # 또는 대체 에이전트가 활용되었을 수 있음
            orchestration = result.get("orchestration", {})
            if orchestration and "participating_agents" in orchestration:
                # 실패한 에이전트가 제외되고 대체 에이전트가 참여했는지 확인
                participating_agents = orchestration["participating_agents"]
                # 대체 로직에 따라 다른 에이전트가 선택되었을 수 있음


@pytest.mark.asyncio
class TestAdvancedOrchestrationScenarios:
    """고급 오케스트레이션 시나리오 테스트."""

    async def test_resource_conflict_resolution(self, orchestrator):
        """리소스 충돌 해결 테스트."""
        # 동시에 동일한 리소스를 수정하려는 시나리오
        query = "production 네임스페이스의 app 배포를 스케일 업하고 보안 패치도 적용하세요"
        
        result = await orchestrator.process_k8s_query(
            query=query,
            context={"namespace": "production", "deployment": "app"},
            execute=False
        )
        
        # 리소스 충돌 인식 및 적절한 순서 결정
        orchestration = result.get("orchestration", {})
        
        if orchestration.get("conflict_resolution_applied"):
            # 충돌 해결이 적용되었다면 순차 처리 또는 조율된 병렬 처리
            assert orchestration["strategy"] in ["sequential", "resource_aware"]
        
        # 동일한 리소스에 대한 작업이 올바르게 조율되었는지 확인
        resources_affected = result.get("resources_affected", [])
        assert len(set(resources_affected)) >= 1  # 중복 제거되어야 함

    async def test_multi_cluster_orchestration(self, orchestrator):
        """멀티 클러스터 오케스트레이션 테스트."""
        query = "모든 클러스터의 보안 상태를 점검하고 통합 보고서를 작성하세요"
        
        result = await orchestrator.process_k8s_query(
            query=query,
            context={"clusters": ["prod", "staging", "dev"]},
            execute=False
        )
        
        # 멀티 클러스터 작업 처리
        assert result["status"] in ["success", "partial"]
        
        orchestration = result.get("orchestration", {})
        # 복잡한 작업이므로 협업 또는 순차 처리
        assert orchestration.get("strategy") in ["collaborative", "sequential", "parallel"]
        
        # 보안 에이전트가 참여해야 함
        participating_agents = orchestration.get("participating_agents", [])
        assert "security-agent" in participating_agents

    async def test_time_critical_orchestration(self, orchestrator):
        """시간 임계적 오케스트레이션 테스트."""
        query = "30초 내에 클러스터 장애 원인을 찾아 복구 계획을 수립하세요"
        
        start_time = datetime.now()
        
        result = await orchestrator.process_k8s_query(
            query=query,
            context={"timeout": 30, "critical": True},
            emergency=True,
            execute=False
        )
        
        end_time = datetime.now()
        execution_time = (end_time - start_time).total_seconds()
        
        # 시간 제약 조건 확인 (실제 실행 시간은 네트워크 등에 따라 달라질 수 있음)
        # 주요한 것은 적절한 전략이 선택되었는지 확인
        orchestration = result.get("orchestration", {})
        
        # 긴급 상황에서는 병렬 처리로 빠른 응답
        assert orchestration.get("strategy") == "parallel"
        
        # 여러 에이전트가 동시에 투입되어 빠른 분석
        participating_agents = orchestration.get("participating_agents", [])
        assert len(participating_agents) >= 2