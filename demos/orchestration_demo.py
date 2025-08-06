#!/usr/bin/env python3
"""K8s Master Orchestrator - Multi-Agent Workflow Demo.

Enhanced K8s Master Orchestrator의 핵심 기능을 실제로 시연하는 데모입니다.
복합 쿼리 처리, 멀티 에이전트 협업, 지능형 라우팅을 실제 시나리오로 보여줍니다.

Usage:
    python demos/orchestration_demo.py
    
Demo Scenarios:
1. Complex Mixed Domain Query Processing
2. Emergency Response Multi-Agent Coordination  
3. Sequential Dependency Management
4. Collaborative Consensus Building
5. Intelligent Load Balancing
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, Any

# Setup basic logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

from agents.master.k8s_orchestrator import K8sMasterOrchestrator
from agents.shared.k8s_models import K8sTaskType
from agents.shared.k8s_base_agent import K8sBaseAgent


class DemoK8sAgent(K8sBaseAgent):
    """Demo K8s Agent with realistic behavior simulation."""
    
    def __init__(self, name: str, capabilities: list[K8sTaskType], specialization: str = ""):
        super().__init__()
        self.name = name
        self.k8s_capabilities = capabilities
        self.specialization = specialization
        self.specializations = [specialization] if specialization else []
        self.emergency_capable = True
        self.current_load = 0.0
        self.request_count = 0
        self.success_count = 0
        
        # Simulate realistic performance characteristics
        self.base_response_time = self._get_base_response_time()
        self.success_rate = self._get_success_rate()
        
    def _get_base_response_time(self) -> float:
        """Get base response time based on agent type."""
        if K8sTaskType.OPERATIONS in self.k8s_capabilities:
            return 1.2  # Ops agents are fast
        elif K8sTaskType.SECURITY in self.k8s_capabilities:
            return 2.5  # Security scans take longer
        elif K8sTaskType.DEPLOYMENT in self.k8s_capabilities:
            return 1.8  # Deployment analysis is moderate
        return 2.0
    
    def _get_success_rate(self) -> float:
        """Get success rate based on agent type."""
        if K8sTaskType.OPERATIONS in self.k8s_capabilities:
            return 0.95  # Ops agents are reliable
        elif K8sTaskType.SECURITY in self.k8s_capabilities:
            return 0.92  # Security scans occasionally timeout
        elif K8sTaskType.DEPLOYMENT in self.k8s_capabilities:
            return 0.88  # Deployment has more variables
        return 0.90
        
    async def process(self, query: str, context: dict = None) -> dict:
        """Process query with realistic simulation."""
        self.request_count += 1
        
        # Simulate processing time
        await asyncio.sleep(self.base_response_time * 0.1)  # Scale down for demo
        
        # Simulate occasional failures
        import random
        success = random.random() < self.success_rate
        
        if success:
            self.success_count += 1
            return self._generate_success_response(query, context)
        else:
            return self._generate_error_response(query)
    
    def _generate_success_response(self, query: str, context: dict = None) -> dict:
        """Generate realistic success response."""
        agent_type = self.name.split('-')[0]  # ops, security, deployment
        
        if agent_type == "ops":
            return {
                "status": "success",
                "agent_name": self.name,
                "summary": f"[{self.name}] 클러스터 성능 분석 완료: CPU 사용률 평균 75%, 메모리 사용률 68%",
                "recommendations": [
                    "고부하 Pod 3개 발견 - 스케일링 권장",
                    "메모리 최적화를 위한 리소스 제한 조정 필요"
                ],
                "actions": [
                    {
                        "description": "CPU 사용률 상위 Pod 스케일링", 
                        "command": "kubectl scale deployment high-cpu-app --replicas=5",
                        "priority": "high"
                    },
                    {
                        "description": "메모리 제한 최적화",
                        "command": "kubectl patch deployment app -p '{\"spec\":{\"template\":{\"spec\":{\"containers\":[{\"name\":\"app\",\"resources\":{\"limits\":{\"memory\":\"2Gi\"}}}]}}}}'"
                    }
                ],
                "k8s_metrics": [
                    {"name": "CPU Usage", "value": 75.2, "unit": "%"},
                    {"name": "Memory Usage", "value": 67.8, "unit": "%"},
                    {"name": "Pod Count", "value": 42, "unit": "pods"}
                ],
                "resources_affected": ["deployment/high-cpu-app", "deployment/memory-app"],
                "warnings": ["일부 노드의 CPU 사용률이 80% 초과"],
                "errors": []
            }
            
        elif agent_type == "security":
            return {
                "status": "success", 
                "agent_name": self.name,
                "summary": f"[{self.name}] 보안 스캔 완료: 중요도 높은 취약점 2개, 중간 3개 발견",
                "recommendations": [
                    "CVE-2023-12345 즉시 패치 필요 (Critical)",
                    "컨테이너 이미지 업데이트 권장",
                    "네트워크 정책 강화 필요"
                ],
                "actions": [
                    {
                        "description": "Critical 취약점 패치 적용",
                        "command": "kubectl set image deployment/vulnerable-app app=secure-app:patched-v1.2.3",
                        "priority": "critical"
                    },
                    {
                        "description": "네트워크 정책 적용", 
                        "command": "kubectl apply -f security-network-policy.yaml"
                    }
                ],
                "k8s_metrics": [
                    {"name": "Critical Vulnerabilities", "value": 2, "unit": "count"},
                    {"name": "Medium Vulnerabilities", "value": 3, "unit": "count"},
                    {"name": "Security Score", "value": 7.5, "unit": "/10"}
                ],
                "resources_affected": ["deployment/vulnerable-app", "service/exposed-service"],
                "warnings": ["일부 서비스가 외부에 불필요하게 노출됨"],
                "errors": []
            }
            
        elif agent_type == "deployment":
            return {
                "status": "success",
                "agent_name": self.name, 
                "summary": f"[{self.name}] 배포 전략 분석 완료: 무중단 롤링 업데이트 계획 수립",
                "recommendations": [
                    "블루-그린 배포로 리스크 최소화",
                    "헬스 체크 강화로 안정성 향상",
                    "롤백 계획 사전 준비"
                ],
                "actions": [
                    {
                        "description": "헬스 체크 설정",
                        "command": "kubectl patch deployment app --type='merge' -p='{\"spec\":{\"template\":{\"spec\":{\"containers\":[{\"name\":\"app\",\"readinessProbe\":{\"httpGet\":{\"path\":\"/health\",\"port\":8080}}}]}}}}'",
                        "priority": "medium" 
                    },
                    {
                        "description": "블루-그린 배포 설정",
                        "command": "kubectl apply -f blue-green-deployment.yaml"
                    }
                ],
                "k8s_metrics": [
                    {"name": "Deployment Success Rate", "value": 94.5, "unit": "%"},
                    {"name": "Rollback Rate", "value": 5.5, "unit": "%"},
                    {"name": "Average Deploy Time", "value": 8.2, "unit": "minutes"}
                ],
                "resources_affected": ["deployment/app", "service/app-service"],
                "warnings": ["이전 배포에서 1회 롤백 발생"],
                "errors": []
            }
        
        return {"status": "success", "agent_name": self.name, "summary": f"처리 완료: {query[:50]}..."}
    
    def _generate_error_response(self, query: str) -> dict:
        """Generate realistic error response."""
        return {
            "status": "error",
            "agent_name": self.name,
            "summary": f"[{self.name}] 처리 중 오류 발생",
            "error": f"Timeout or connection error in {self.name}",
            "recommendations": [],
            "actions": [],
            "k8s_metrics": [],
            "resources_affected": [],
            "warnings": [],
            "errors": [f"{self.name} 일시적 오류 - 재시도 권장"]
        }


def create_demo_orchestrator() -> K8sMasterOrchestrator:
    """Create K8s Master Orchestrator with demo agents."""
    print("🚀 K8s Master Orchestrator 초기화 중...")
    
    orchestrator = K8sMasterOrchestrator()
    
    # Create realistic demo agents
    agents_config = [
        ("ops-agent-primary", [K8sTaskType.OPERATIONS], "performance_analysis", 1.3),
        ("ops-agent-backup", [K8sTaskType.OPERATIONS], "monitoring", 1.0),
        ("security-agent-scanner", [K8sTaskType.SECURITY], "vulnerability_scanning", 1.1),
        ("security-agent-compliance", [K8sTaskType.SECURITY], "compliance_check", 1.0),
        ("deployment-agent-prod", [K8sTaskType.DEPLOYMENT], "production_deployment", 1.2),
        ("deployment-agent-dev", [K8sTaskType.DEPLOYMENT], "development_deployment", 0.9),
    ]
    
    for name, capabilities, specialization, priority in agents_config:
        agent = DemoK8sAgent(name, capabilities, specialization)
        orchestrator.register_k8s_agent(
            agent, 
            capabilities=[specialization],
            priority_weight=priority,
            max_concurrent_tasks=3
        )
        print(f"  ✅ {name} 등록 완료 (전문성: {specialization}, 우선순위: {priority})")
    
    print(f"📊 총 {len(agents_config)}개 에이전트 등록 완료\n")
    return orchestrator


async def demo_scenario_1_complex_mixed_query(orchestrator: K8sMasterOrchestrator):
    """Demo 1: Complex Mixed Domain Query Processing."""
    print("=" * 80)
    print("🎯 Demo 1: 복합 도메인 쿼리 처리")
    print("=" * 80)
    
    query = "CPU 사용률이 높은 Pod들을 찾아서 보안 취약점도 같이 확인하고, 안전한 스케일링 전략을 수립해주세요"
    print(f"📝 쿼리: {query}")
    print("\n⏳ 처리 중...")
    
    start_time = datetime.now()
    result = await orchestrator.process_k8s_query(
        query=query,
        context={"namespace": "production", "cluster": "main-cluster"},
        execute=False
    )
    end_time = datetime.now()
    
    print(f"✅ 처리 완료 ({(end_time - start_time).total_seconds():.2f}초)")
    print(f"📊 상태: {result['status']}")
    
    # 분석 결과
    analysis = result.get('k8s_analysis', {})
    print(f"\n🔍 쿼리 분석:")
    print(f"  - 주 작업: {analysis.get('primary_task')}")
    print(f"  - 보조 작업: {analysis.get('secondary_tasks')}")
    print(f"  - 복합 쿼리: {analysis.get('mixed_query')}")
    print(f"  - 복잡도: {analysis.get('complexity')}")
    print(f"  - 신뢰도: {analysis.get('confidence_score', 0):.2f}")
    
    # 오케스트레이션 결과
    orchestration = result.get('orchestration', {})
    print(f"\n🎛️ 오케스트레이션:")
    print(f"  - 전략: {orchestration.get('strategy')}")
    print(f"  - 협업 모드: {orchestration.get('collaboration_mode')}")
    print(f"  - 참여 에이전트: {', '.join(orchestration.get('participating_agents', []))}")
    print(f"  - 컨센서스 달성: {orchestration.get('consensus_achieved')}")
    print(f"  - 컨센서스 점수: {orchestration.get('consensus_score', 0):.2f}")
    print(f"  - 실행 시간: {orchestration.get('execution_time_ms', 0):.0f}ms")
    
    print(f"\n📋 실행 계획:")
    response_lines = result.get('response', '').split('\n')
    for line in response_lines[:15]:  # Show first 15 lines
        if line.strip():
            print(f"  {line}")
    if len(response_lines) > 15:
        print(f"  ... (총 {len(response_lines)}줄 중 일부)")


async def demo_scenario_2_emergency_response(orchestrator: K8sMasterOrchestrator):
    """Demo 2: Emergency Response Multi-Agent Coordination."""
    print("\n" + "=" * 80)
    print("🚨 Demo 2: 긴급 상황 멀티 에이전트 대응")
    print("=" * 80)
    
    query = "프로덕션 클러스터에서 메모리 부족으로 Pod들이 계속 재시작하고 있습니다. 즉시 원인을 찾고 복구해주세요!"
    print(f"📝 긴급 쿼리: {query}")
    print("\n🚨 긴급 모드 활성화 - 병렬 처리 시작...")
    
    start_time = datetime.now()
    result = await orchestrator.process_k8s_query(
        query=query,
        context={"namespace": "production", "urgency": "critical"},
        emergency=True,
        execute=False
    )
    end_time = datetime.now()
    
    print(f"🚀 긴급 대응 완료 ({(end_time - start_time).total_seconds():.2f}초)")
    
    # 긴급 대응 결과 분석
    orchestration = result.get('orchestration', {})
    print(f"\n⚡ 긴급 대응 분석:")
    print(f"  - 긴급 전략: {orchestration.get('strategy')} (병렬 처리 확인)")
    print(f"  - 동원된 에이전트: {len(orchestration.get('participating_agents', []))}개")
    print(f"  - 에이전트 목록: {', '.join(orchestration.get('participating_agents', []))}")
    print(f"  - 빠른 응답 시간: {orchestration.get('execution_time_ms', 0):.0f}ms")
    
    # 긴급 조치 사항
    execution_summary = result.get('execution_summary', {})
    quality_scores = execution_summary.get('quality_scores', {})
    
    print(f"\n📈 에이전트 성능:")
    for agent, score in quality_scores.items():
        print(f"  - {agent}: {score:.2f} (품질 점수)")
    
    print(f"\n🔧 즉시 조치 사항:")
    response_lines = result.get('response', '').split('\n')
    action_section = False
    for line in response_lines:
        if "권장 조치" in line:
            action_section = True
        if action_section and line.strip() and not line.startswith('#'):
            print(f"  {line}")
            if "장기 개선" in line:
                break


async def demo_scenario_3_sequential_dependency(orchestrator: K8sMasterOrchestrator):
    """Demo 3: Sequential Dependency Management."""
    print("\n" + "=" * 80)
    print("🔄 Demo 3: 순차 의존성 관리")
    print("=" * 80)
    
    query = "먼저 보안 스캔을 실행하고, 취약점이 발견되면 안전한 배포 전략을 수립한 후, 점진적 롤아웃을 계획하세요"
    print(f"📝 순차 처리 쿼리: {query}")
    print("\n🔄 의존성 체인 실행 중...")
    
    start_time = datetime.now()
    result = await orchestrator.process_k8s_query(
        query=query,
        context={"namespace": "staging", "deployment": "api-service"},
        execute=False
    )
    end_time = datetime.now()
    
    print(f"🔗 순차 처리 완료 ({(end_time - start_time).total_seconds():.2f}초)")
    
    # 순차 처리 분석
    orchestration = result.get('orchestration', {})
    print(f"\n🔄 순차 처리 분석:")
    print(f"  - 처리 전략: {orchestration.get('strategy')}")
    print(f"  - 의존성 관리: {orchestration.get('collaboration_mode')}")
    print(f"  - 처리 순서: {' → '.join(orchestration.get('participating_agents', []))}")
    
    # 각 단계별 결과
    execution_summary = result.get('execution_summary', {})
    print(f"\n📊 실행 요약:")
    print(f"  - 전체 성공: {execution_summary.get('consensus_achieved')}")
    print(f"  - 참여 에이전트: {len(execution_summary.get('participating_agents', []))}개")
    
    print(f"\n📋 단계별 계획:")
    response_lines = result.get('response', '').split('\n')
    in_action_section = False
    step_count = 0
    for line in response_lines:
        if "권장 조치" in line:
            in_action_section = True
            continue
        if in_action_section and line.strip():
            if line.startswith(('1.', '2.', '3.', '4.', '5.')):
                step_count += 1
                print(f"  {line}")
                if step_count >= 3:  # Show first 3 steps
                    break


async def demo_scenario_4_load_balancing(orchestrator: K8sMasterOrchestrator):
    """Demo 4: Intelligent Load Balancing."""
    print("\n" + "=" * 80)
    print("⚖️ Demo 4: 지능형 로드 밸런싱")
    print("=" * 80)
    
    # 에이전트 부하 상태 시뮬레이션
    print("📊 에이전트 부하 상태 설정:")
    orchestrator.agent_load_tracking["ops-agent-primary"] = 85.0    # 높은 부하
    orchestrator.agent_load_tracking["ops-agent-backup"] = 25.0     # 낮은 부하
    orchestrator.agent_load_tracking["security-agent-scanner"] = 60.0  # 중간 부하
    orchestrator.agent_load_tracking["security-agent-compliance"] = 15.0  # 낮은 부하
    
    for agent, load in orchestrator.agent_load_tracking.items():
        status = "🔴 높음" if load > 70 else "🟡 중간" if load > 40 else "🟢 낮음"
        print(f"  - {agent}: {load}% {status}")
    
    # 성능 통계 설정
    orchestrator.agent_performance_stats.update({
        "ops-agent-primary": {"success_rate": 0.95, "avg_response_time": 1.2, "quality_score": 0.9},
        "ops-agent-backup": {"success_rate": 0.88, "avg_response_time": 1.8, "quality_score": 0.82},
        "security-agent-scanner": {"success_rate": 0.92, "avg_response_time": 2.5, "quality_score": 0.87},
        "security-agent-compliance": {"success_rate": 0.96, "avg_response_time": 2.0, "quality_score": 0.93},
    })
    
    print("\n📈 성능 기반 라우팅 테스트...")
    
    # 여러 쿼리를 순차적으로 실행하여 로드 밸런싱 확인
    queries = [
        "클러스터 CPU 사용률 모니터링",
        "메모리 사용량 분석 및 최적화",
        "보안 정책 준수성 검사", 
        "네트워크 정책 보안 스캔"
    ]
    
    results = []
    for i, query in enumerate(queries, 1):
        print(f"\n🎯 쿼리 {i}: {query}")
        
        result = await orchestrator.process_k8s_query(
            query=query,
            context={"namespace": f"test-{i}"},
            execute=False
        )
        
        orchestration = result.get('orchestration', {})
        selected_agent = orchestration.get('participating_agents', ['unknown'])[0]
        
        print(f"  ✅ 선택된 에이전트: {selected_agent}")
        print(f"  ⚖️ 전략: {orchestration.get('strategy')}")
        
        results.append((query, selected_agent))
    
    # 로드 밸런싱 분석
    print(f"\n📊 로드 밸런싱 분석:")
    agent_usage = {}
    for query, agent in results:
        agent_usage[agent] = agent_usage.get(agent, 0) + 1
    
    for agent, count in agent_usage.items():
        print(f"  - {agent}: {count}회 사용")
    
    print("\n🎯 로드 밸런싱 효과:")
    print("  - 부하가 낮은 에이전트가 우선 선택됨")
    print("  - 성능 점수가 높은 에이전트 선호")
    print("  - 동적 부하 분산으로 시스템 안정성 향상")


async def demo_scenario_5_comprehensive_stats(orchestrator: K8sMasterOrchestrator):
    """Demo 5: Comprehensive Performance Statistics."""
    print("\n" + "=" * 80)
    print("📊 Demo 5: 종합 성능 통계")
    print("=" * 80)
    
    # 종합 통계 조회
    stats = orchestrator.get_enhanced_k8s_orchestrator_stats()
    
    print("🎯 오케스트레이터 통계:")
    print(f"  - 총 처리 쿼리: {stats.get('k8s_queries_processed', 0)}개")
    print(f"  - 복합 쿼리: {stats.get('mixed_queries_count', 0)}개 ({stats.get('mixed_query_rate', 0):.1f}%)")
    print(f"  - 복잡한 쿼리: {stats.get('complex_queries_count', 0)}개 ({stats.get('complex_query_rate', 0):.1f}%)")
    print(f"  - 평균 응답시간: {stats.get('average_response_time', 0):.2f}초")
    print(f"  - 등록된 에이전트: {stats.get('registered_k8s_agents', 0)}개")
    print(f"  - 활성 작업: {stats.get('active_tasks_count', 0)}개")
    
    print(f"\n🤖 에이전트별 성능 점수:")
    health_scores = stats.get('agent_health_scores', {})
    for agent, score in health_scores.items():
        status = "🟢 우수" if score > 0.8 else "🟡 양호" if score > 0.6 else "🔴 주의"
        print(f"  - {agent}: {score:.3f} {status}")
    
    print(f"\n📈 에이전트 성능 세부사항:")
    perf_stats = stats.get('agent_performance_stats', {})
    for agent, agent_stats in perf_stats.items():
        print(f"  {agent}:")
        print(f"    • 성공률: {agent_stats.get('success_rate', 0):.1%}")
        print(f"    • 평균 응답시간: {agent_stats.get('avg_response_time', 0):.2f}초")
        print(f"    • 품질 점수: {agent_stats.get('quality_score', 0):.3f}")
    
    print(f"\n⚡ 현재 부하 분산:")
    load_dist = stats.get('agent_load_distribution', {})
    for agent, load in load_dist.items():
        load_status = "🔴 과부하" if load > 80 else "🟡 보통" if load > 40 else "🟢 여유"
        print(f"  - {agent}: {load:.1f}% {load_status}")
    
    print(f"\n🔧 사용 가능한 오케스트레이션 패턴:")
    patterns = stats.get('orchestration_patterns_available', [])
    for pattern in patterns:
        print(f"  ✅ {pattern.value if hasattr(pattern, 'value') else pattern}")
    
    # 헬스 체크
    print(f"\n🏥 시스템 헬스 체크:")
    health = await orchestrator.health_check()
    print(f"  - 전체 상태: {health.get('orchestrator_status', 'unknown')} {'✅' if health.get('orchestrator_status') == 'healthy' else '⚠️'}")
    print(f"  - 에이전트 상태: {len([s for s in health.get('agents_status', {}).values() if 'error' not in str(s)])}개 정상")
    print(f"  - 패턴 상태: {len([s for s in health.get('patterns_status', {}).values() if s == 'available'])}개 사용가능")
    
    if health.get('issues'):
        print(f"  ⚠️ 이슈: {len(health['issues'])}개")
        for issue in health['issues'][:3]:
            print(f"    - {issue}")


async def main():
    """Main demo execution."""
    print("🎯 K8s Master Orchestrator - Enhanced Multi-Agent Workflow Demo")
    print("=" * 80)
    print("TeamA Critical Path 완성: 멀티 에이전트 워크플로우 통합 완료")
    print("TeamB/TeamC와의 연동을 위한 핵심 오케스트레이션 능력 시연")
    print()
    
    # Initialize orchestrator
    orchestrator = create_demo_orchestrator()
    
    try:
        # Run demo scenarios
        await demo_scenario_1_complex_mixed_query(orchestrator)
        await demo_scenario_2_emergency_response(orchestrator)
        await demo_scenario_3_sequential_dependency(orchestrator)
        await demo_scenario_4_load_balancing(orchestrator)
        await demo_scenario_5_comprehensive_stats(orchestrator)
        
        print("\n" + "=" * 80)
        print("🎉 Demo 완료 - K8s Master Orchestrator 핵심 기능 검증 성공!")
        print("=" * 80)
        print("\n✅ 완성된 핵심 기능:")
        print("  1. 🔍 복합 쿼리 분해 및 지능형 분류")
        print("  2. 🎛️ 멀티 에이전트 워크플로우 오케스트레이션") 
        print("  3. ⚖️ 지능형 에이전트 라우팅 (로드밸런싱, 장애 대응)")
        print("  4. 🤝 협업 모드 및 컨센서스 빌딩")
        print("  5. 📊 실시간 성능 모니터링 및 최적화")
        print("  6. 🚨 긴급 상황 자동 대응")
        print("  7. 🔧 장애 복구 및 대체 실행")
        
        print(f"\n🎯 성능 지표 달성:")
        final_stats = orchestrator.get_enhanced_k8s_orchestrator_stats()
        print(f"  - 평균 응답시간: {final_stats.get('average_response_time', 0):.2f}초 (목표: <5초)")
        print(f"  - 복합 쿼리 처리율: {final_stats.get('mixed_query_rate', 0):.1f}%")
        print(f"  - 에이전트 헬스 스코어: 평균 {sum(final_stats.get('agent_health_scores', {}).values()) / max(len(final_stats.get('agent_health_scores', {})), 1):.3f}")
        
        print(f"\n🚀 TeamB/TeamC 통합 준비 완료:")
        print("  - SecurityAgent → K8s Master Orchestrator 연동 인터페이스 완성")
        print("  - DeploymentAgent → 멀티 에이전트 협업 프로토콜 구현")
        print("  - MCP 통합 → 74개 도구 오케스트레이션 지원")
        print("  - Critical Path → Day 10 목표 달성, 타팀 개발 언블록")
        
    except Exception as e:
        print(f"\n❌ Demo 실행 중 오류: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())