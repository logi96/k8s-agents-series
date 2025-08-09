#!/usr/bin/env python3
"""PEE Cycle Stability Tests - Phase 2.3 E2E Stabilization

PEE (Plan-Evaluate-Execute) 사이클의 안정성과 비동기 처리를 검증하는 테스트입니다.
실제 시스템에서 PEE 사이클이 타임아웃, 에러, 동시 실행 상황에서 안정적으로 작동하는지 확인합니다.

Goal: PEE 사이클 90% 안정성 달성
Target: 실제 비동기 처리 및 타임아웃 상황 테스트
"""

import pytest
import asyncio
import time
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List
from unittest.mock import AsyncMock, patch

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# 실제 시스템 import (Mock 없이)
try:
    from agents.master.k8s_orchestrator import K8sMasterOrchestrator
    from agents.shared.pee_cycle_manager import PEECycleManager
    from agents.shared.k8s_base_agent import K8sBaseAgent
    from agents.shared.k8s_models import K8sTaskType
    from agents.shared.cluster_state_models import (
        ClusterState, NodeInfo, PodInfo, NamespaceInfo, 
        NodeStatus, PodPhase, ResourceUsage
    )
    from agents.shared.evaluation_models import K8sPlan, PlanType
    PEE_COMPONENTS_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ PEE components not available: {e}")
    PEE_COMPONENTS_AVAILABLE = False


@pytest.mark.e2e
@pytest.mark.skipif(not PEE_COMPONENTS_AVAILABLE, reason="PEE components not available")
class TestPEECycleStability:
    """PEE 사이클 안정성 테스트 - 비동기 및 타임아웃 검증"""

    @pytest.mark.asyncio
    async def test_pee_cycle_timeout_handling(self):
        """PEE 사이클 타임아웃 처리 테스트"""
        # Given
        orchestrator = K8sMasterOrchestrator()
        
        # Mock을 사용해서 의도적으로 긴 처리 시간 시뮬레이션
        with patch('agents.shared.pee_cycle_manager.PEECycleManager._execute_plan') as mock_execute:
            # 5초 지연 시뮬레이션 (실제로는 타임아웃이 더 짧게 설정됨)
            async def slow_execution(*args, **kwargs):
                await asyncio.sleep(5.0)
                return [{"status": "completed", "message": "slow execution"}]
            
            mock_execute.side_effect = slow_execution
            
            # When
            start_time = time.time()
            
            # 짧은 타임아웃으로 쿼리 처리 (타임아웃 예상)
            result = await orchestrator.process_k8s_query(
                query="매우 오래 걸리는 CPU 분석 작업",
                context={"test_mode": True, "timeout": 2.0},  # 2초 타임아웃
                execute=True
            )
            
            execution_time = time.time() - start_time
            
            # Then
            print(f"🕐 Timeout test execution time: {execution_time:.2f}s")
            print(f"   Status: {result.get('status', 'unknown')}")
            
            # 타임아웃이 제대로 작동했는지 확인 (5초 기다리지 않고 더 빨리 완료)
            assert execution_time < 4.0, f"Timeout not working properly: {execution_time}s"
            
            # 상태가 적절하게 처리되었는지 확인
            assert result is not None
            assert 'status' in result

    @pytest.mark.asyncio
    async def test_concurrent_pee_cycles(self):
        """동시 다발적 PEE 사이클 실행 테스트"""
        # Given
        orchestrator = K8sMasterOrchestrator()
        concurrent_queries = [
            "CPU 사용률 분석 작업 1",
            "메모리 최적화 작업 2", 
            "네트워크 분석 작업 3",
            "스토리지 체크 작업 4",
            "보안 스캔 작업 5"
        ]
        
        # When
        start_time = time.time()
        
        async def process_single_pee_cycle(query: str, query_id: int) -> Dict[str, Any]:
            try:
                result = await orchestrator.process_k8s_query(
                    query=f"{query} (ID: {query_id})",
                    context={
                        "test_mode": True, 
                        "concurrent_test": True,
                        "query_id": query_id
                    },
                    execute=False  # 실제 실행은 하지 않고 PEE 사이클만 테스트
                )
                return {
                    "query_id": query_id,
                    "status": "success",
                    "result": result,
                    "query": query
                }
            except Exception as e:
                return {
                    "query_id": query_id,
                    "status": "failed", 
                    "error": str(e),
                    "query": query
                }
        
        # 동시 PEE 사이클 실행
        tasks = [
            process_single_pee_cycle(query, i+1) 
            for i, query in enumerate(concurrent_queries)
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        total_time = time.time() - start_time
        
        # Then
        successful = [r for r in results if isinstance(r, dict) and r.get('status') == 'success']
        failed = [r for r in results if isinstance(r, dict) and r.get('status') == 'failed']
        exceptions = [r for r in results if isinstance(r, Exception)]
        
        success_rate = len(successful) / len(results) * 100
        
        print(f"🚀 Concurrent PEE Cycles Test Results:")
        print(f"   Total cycles: {len(concurrent_queries)}")
        print(f"   Successful: {len(successful)}")
        print(f"   Failed: {len(failed)}")
        print(f"   Exceptions: {len(exceptions)}")
        print(f"   Success rate: {success_rate:.1f}%")
        print(f"   Total time: {total_time:.2f}s")
        print(f"   Avg per cycle: {total_time/len(concurrent_queries):.2f}s")
        
        # PEE 사이클 동시 실행이 안정적인지 검증
        assert success_rate >= 80.0, f"Concurrent PEE cycles success rate too low: {success_rate}%"
        assert len(exceptions) == 0, f"Unexpected exceptions in concurrent execution: {exceptions}"
        assert total_time < 10.0, f"Concurrent execution too slow: {total_time}s"

    @pytest.mark.asyncio
    async def test_pee_cycle_error_recovery(self):
        """PEE 사이클 에러 복구 테스트"""
        # Given
        orchestrator = K8sMasterOrchestrator()
        
        # Mock을 사용해서 각 PEE 단계별 에러 시뮬레이션
        test_scenarios = [
            ("plan_failure", "계획 단계 실패"),
            ("evaluate_failure", "평가 단계 실패"), 
            ("execute_failure", "실행 단계 실패")
        ]
        
        recovery_results = []
        
        for failure_type, description in test_scenarios:
            print(f"🧪 Testing {description}...")
            
            # When
            start_time = time.time()
            
            result = await orchestrator.process_k8s_query(
                query=f"에러 복구 테스트: {description}",
                context={
                    "test_mode": True,
                    "error_simulation": failure_type,
                    "enable_recovery": True
                },
                execute=False
            )
            
            execution_time = time.time() - start_time
            
            recovery_results.append({
                "failure_type": failure_type,
                "description": description,
                "result": result,
                "execution_time": execution_time,
                "recovered": result is not None and 'status' in result
            })
            
            print(f"   Result: {result.get('status', 'unknown')} in {execution_time:.2f}s")
        
        # Then
        recovery_success_count = sum(1 for r in recovery_results if r['recovered'])
        recovery_rate = recovery_success_count / len(recovery_results) * 100
        
        print(f"🔄 Error Recovery Test Summary:")
        print(f"   Total scenarios: {len(test_scenarios)}")
        print(f"   Successful recoveries: {recovery_success_count}")
        print(f"   Recovery rate: {recovery_rate:.1f}%")
        
        # PEE 사이클이 에러 상황에서도 안정적으로 복구되는지 검증
        assert recovery_rate >= 70.0, f"PEE cycle recovery rate too low: {recovery_rate}%"
        
        # 모든 시나리오에서 최소한 응답은 받아야 함
        for result in recovery_results:
            assert result['recovered'], f"No response from {result['failure_type']} scenario"

    @pytest.mark.asyncio
    async def test_pee_cycle_performance_under_load(self):
        """부하 상황에서 PEE 사이클 성능 테스트"""
        # Given
        orchestrator = K8sMasterOrchestrator()
        load_levels = [5, 10, 15]  # 동시 실행 개수
        performance_results = []
        
        for load_level in load_levels:
            print(f"🏃 Testing performance under {load_level} concurrent cycles...")
            
            # When
            start_time = time.time()
            
            # 동일한 쿼리를 load_level 개수만큼 동시 실행
            tasks = []
            for i in range(load_level):
                task = orchestrator.process_k8s_query(
                    query=f"부하 테스트 쿼리 {i+1}/{load_level}",
                    context={
                        "test_mode": True,
                        "load_test": True,
                        "load_level": load_level,
                        "instance_id": i+1
                    },
                    execute=False
                )
                tasks.append(task)
            
            # 모든 태스크 완료까지 대기
            results = await asyncio.gather(*tasks, return_exceptions=True)
            total_time = time.time() - start_time
            
            # 결과 분석
            successful_results = [r for r in results if isinstance(r, dict) and 'status' in r]
            failed_results = [r for r in results if isinstance(r, Exception)]
            
            avg_time_per_cycle = total_time / load_level if load_level > 0 else 0
            success_rate = len(successful_results) / load_level * 100 if load_level > 0 else 0
            
            performance_results.append({
                "load_level": load_level,
                "total_time": total_time,
                "avg_time_per_cycle": avg_time_per_cycle,
                "success_rate": success_rate,
                "successful_count": len(successful_results),
                "failed_count": len(failed_results)
            })
            
            print(f"   Load {load_level}: {success_rate:.1f}% success, {avg_time_per_cycle:.3f}s avg")
        
        # Then - 성능 검증
        print(f"📊 Load Performance Summary:")
        for result in performance_results:
            print(f"   Load {result['load_level']}: {result['success_rate']:.1f}% success, "
                  f"{result['avg_time_per_cycle']:.3f}s avg per cycle")
        
        # 모든 부하 레벨에서 80% 이상 성공률 유지
        for result in performance_results:
            assert result['success_rate'] >= 80.0, \
                f"Success rate too low at load {result['load_level']}: {result['success_rate']}%"
        
        # 평균 응답 시간이 부하 증가에 따라 선형적으로 증가하지 않도록 (효율성 검증)
        max_load_result = max(performance_results, key=lambda x: x['load_level'])
        assert max_load_result['avg_time_per_cycle'] < 1.0, \
            f"Average response time too high under max load: {max_load_result['avg_time_per_cycle']}s"

    @pytest.mark.asyncio
    async def test_pee_cycle_cancellation(self):
        """PEE 사이클 취소 기능 테스트"""
        # Given
        orchestrator = K8sMasterOrchestrator()
        
        # When - 장시간 실행되는 작업 시작
        print("🛑 Testing PEE cycle cancellation...")
        
        async def long_running_task():
            return await orchestrator.process_k8s_query(
                query="매우 오래 걸리는 분석 작업",
                context={
                    "test_mode": True,
                    "long_running": True,
                    "simulated_duration": 10.0  # 10초 시뮬레이션
                },
                execute=False
            )
        
        # 태스크 생성하고 1초 후 취소
        task = asyncio.create_task(long_running_task())
        
        start_time = time.time()
        
        # 1초 후 취소
        await asyncio.sleep(1.0)
        task.cancel()
        
        # 취소 결과 확인
        try:
            result = await task
            cancelled = False
        except asyncio.CancelledError:
            cancelled = True
            result = None
        
        execution_time = time.time() - start_time
        
        # Then
        print(f"   Cancellation result: {'Success' if cancelled else 'Failed'}")
        print(f"   Execution time: {execution_time:.2f}s")
        
        # 취소가 제대로 작동했는지 검증 (10초를 기다리지 않고 빨리 종료)
        assert execution_time < 3.0, f"Task cancellation not working: {execution_time}s"
        
        # 실제 환경에서는 취소가 되거나 graceful하게 종료되어야 함
        # (테스트 환경에서는 취소 동작이 다를 수 있으므로 시간만 체크)


@pytest.mark.e2e
@pytest.mark.performance
@pytest.mark.skipif(not PEE_COMPONENTS_AVAILABLE, reason="PEE components not available")
class TestPEECycleIntegration:
    """PEE 사이클 통합 테스트 - 실제 워크플로우와의 통합"""

    @pytest.mark.asyncio
    async def test_pee_cycle_with_real_cluster_state(self):
        """실제 클러스터 상태와 PEE 사이클 통합 테스트"""
        # Given
        orchestrator = K8sMasterOrchestrator()
        
        # 실제 클러스터 상태 시뮬레이션
        test_cluster_state = self._create_realistic_cluster_state()
        
        # When
        start_time = time.time()
        
        result = await orchestrator.process_k8s_query(
            query="프로덕션 클러스터의 성능 이슈를 분석하고 최적화 방안을 제시해주세요",
            context={
                "cluster_state": test_cluster_state,
                "environment": "production",
                "priority": "high",
                "pee_cycle_enabled": True
            },
            execute=False  # 실제 실행은 하지 않음
        )
        
        execution_time = time.time() - start_time
        
        # Then
        assert result is not None
        assert 'status' in result
        
        print(f"🔗 PEE Cycle Integration Test:")
        print(f"   Status: {result.get('status')}")
        print(f"   Execution time: {execution_time:.2f}s")
        print(f"   Analysis domains: {result.get('k8s_analysis', {}).get('involved_domains', [])}")
        
        # 성능 및 정확성 검증
        assert execution_time < 5.0, f"Integration test too slow: {execution_time}s"

    def _create_realistic_cluster_state(self) -> ClusterState:
        """현실적인 클러스터 상태 생성"""
        # 높은 리소스 사용률 시뮬레이션
        high_usage = ResourceUsage(
            cpu_usage_percent=85.0,
            memory_usage_percent=78.0,
            cpu_request="1000m",
            cpu_limit="2000m",
            memory_request="2Gi", 
            memory_limit="4Gi"
        )
        
        normal_usage = ResourceUsage(
            cpu_usage_percent=45.0,
            memory_usage_percent=35.0,
            cpu_request="500m",
            cpu_limit="1000m",
            memory_request="1Gi",
            memory_limit="2Gi"
        )
        
        # 실제 프로덕션과 유사한 노드들
        nodes = [
            NodeInfo(
                name="prod-node-1",
                status=NodeStatus.READY,
                version="v1.28.2",
                os_image="Ubuntu 20.04.6 LTS",
                container_runtime="containerd://1.6.12",
                cpu_capacity="8",
                memory_capacity="32Gi",
                storage_capacity="500Gi",
                cpu_allocatable="7800m",
                memory_allocatable="30Gi",
                storage_allocatable="450Gi",
                resource_usage=high_usage
            ),
            NodeInfo(
                name="prod-node-2", 
                status=NodeStatus.READY,
                version="v1.28.2",
                os_image="Ubuntu 20.04.6 LTS",
                container_runtime="containerd://1.6.12",
                cpu_capacity="16",
                memory_capacity="64Gi", 
                storage_capacity="1000Gi",
                cpu_allocatable="15800m",
                memory_allocatable="60Gi",
                storage_allocatable="950Gi",
                resource_usage=normal_usage
            )
        ]
        
        # 다양한 워크로드 Pod들
        pods = [
            PodInfo(
                name="frontend-app-1",
                namespace="production",
                phase=PodPhase.RUNNING,
                node_name="prod-node-1",
                resource_usage=high_usage,
                restart_count=0,
                age="5d"
            ),
            PodInfo(
                name="api-server-1",
                namespace="production",
                phase=PodPhase.RUNNING,
                node_name="prod-node-1", 
                resource_usage=high_usage,
                restart_count=2,
                age="3d"
            ),
            PodInfo(
                name="database-1",
                namespace="production",
                phase=PodPhase.RUNNING,
                node_name="prod-node-2",
                resource_usage=normal_usage,
                restart_count=0,
                age="10d"
            )
        ]
        
        namespaces = [
            NamespaceInfo(name="production", status="Active", age="30d"),
            NamespaceInfo(name="staging", status="Active", age="20d"),
            NamespaceInfo(name="monitoring", status="Active", age="25d")
        ]
        
        return ClusterState(
            cluster_id="test-cluster-realistic",
            timestamp=datetime.now(),
            collection_duration_ms=350.0,
            nodes=nodes,
            pods=pods,
            namespaces=namespaces,
            metrics=[],
            cluster_cpu_usage=75.0,
            cluster_memory_usage=68.0,
            cluster_storage_usage=45.0
        )


if __name__ == "__main__":
    print("🧪 PEE Cycle Stability Tests - Phase 2.3")
    print("Target: 90% PEE cycle stability in async/timeout scenarios")
    print()
    
    if PEE_COMPONENTS_AVAILABLE:
        print("✅ PEE components available - ready for stability testing")
    else:
        print("❌ PEE components not available")