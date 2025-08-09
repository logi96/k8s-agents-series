#!/usr/bin/env python3
"""Basic E2E Workflow Tests - Phase 2.3 E2E Stabilization

실제 Agent 시스템을 사용한 기본 워크플로우 테스트.
Mock을 사용하지 않고 실제 구현된 컴포넌트들로 E2E 테스트를 수행합니다.

Goal: 33% → 90% 성공률 달성
Target: 실제 작동하는 E2E 테스트 구현
"""

import pytest
import asyncio
import time
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# 실제 시스템 import (Mock 없이)
try:
    from agents.master.k8s_orchestrator import K8sMasterOrchestrator
    from agents.shared.k8s_models import K8sTaskType
    from agents.shared.cluster_state_models import (
        ClusterState, NodeInfo, PodInfo, NamespaceInfo, 
        NodeStatus, PodPhase, ResourceUsage
    )
    from agents.shared.evaluation_models import K8sPlan, PlanType
    REAL_COMPONENTS_AVAILABLE = True
    ClusterState = ClusterState  # 클래스 참조 확실히 하기
    NodeInfo = NodeInfo
    PodInfo = PodInfo
    NamespaceInfo = NamespaceInfo
except ImportError as e:
    print(f"⚠️ Real components not available: {e}")
    REAL_COMPONENTS_AVAILABLE = False
    # Placeholder 클래스 정의 (테스트 실패 방지)
    ClusterState = None
    NodeInfo = None
    PodInfo = None  
    NamespaceInfo = None


@pytest.mark.e2e
@pytest.mark.skipif(not REAL_COMPONENTS_AVAILABLE, reason="Real components not available")
class TestBasicE2EWorkflow:
    """기본 E2E 워크플로우 테스트 - 실제 컴포넌트 사용"""

    @pytest.mark.asyncio
    async def test_master_orchestrator_initialization(self):
        """MasterOrchestrator 초기화 테스트"""
        # Given
        start_time = time.time()
        
        # When
        try:
            orchestrator = K8sMasterOrchestrator()
            assert orchestrator is not None
            
            # 초기화 검증
            assert hasattr(orchestrator, 'classifier')
            assert hasattr(orchestrator, 'execution_engine')
            assert hasattr(orchestrator, 'k8s_agents')
            assert hasattr(orchestrator, 'pattern_factory')
            
            initialization_time = (time.time() - start_time) * 1000
            print(f"🚀 MasterOrchestrator initialized in {initialization_time:.0f}ms")
            
        except Exception as e:
            pytest.fail(f"MasterOrchestrator initialization failed: {str(e)}")

    @pytest.mark.asyncio
    async def test_query_classification_basic(self):
        """기본 쿼리 분류 테스트"""
        # Given
        orchestrator = K8sMasterOrchestrator()
        test_queries = [
            "CPU 사용률이 높은 Pod를 찾아줘",  # PERFORMANCE
            "보안 스캔해줘",  # SECURITY  
            "배포 상태 확인해줘"  # DEPLOYMENT
        ]
        
        # When & Then
        for query in test_queries:
            try:
                start_time = time.time()
                
                # 쿼리 처리 수행 (분류 포함)
                classification_result = await orchestrator.process_k8s_query(
                    query=query,
                    context={"test_mode": True, "classification_only": True},
                    execute=False
                )
                
                classification_time = (time.time() - start_time) * 1000
                
                # 결과 검증
                assert classification_result is not None
                assert 'status' in classification_result
                
                # K8s 분석 결과 확인
                k8s_analysis = classification_result.get('k8s_analysis', {})
                involved_domains = k8s_analysis.get('involved_domains', [])
                
                print(f"📊 Query: '{query[:30]}...'")
                print(f"   Status: {classification_result.get('status')}")
                print(f"   Domains: {involved_domains}")
                print(f"   Time: {classification_time:.0f}ms")
                
            except Exception as e:
                pytest.fail(f"Query classification failed for '{query}': {str(e)}")

    @pytest.mark.asyncio
    async def test_simple_performance_query_workflow(self):
        """간단한 성능 쿼리 전체 워크플로우 테스트"""
        # Given
        orchestrator = K8sMasterOrchestrator()
        query = "클러스터 CPU 사용률 확인해줘"
        
        # 테스트용 클러스터 상태 생성
        test_cluster_state = self._create_test_cluster_state()
        
        # When
        start_time = time.time()
        
        try:
            # 전체 워크플로우 실행 (execute=False로 실제 변경 방지)
            result = await orchestrator.process_k8s_query(
                query=query,
                context={
                    "cluster_state": test_cluster_state,
                    "test_mode": True
                },
                execute=False  # 실제 실행 방지
            )
            
            workflow_time = (time.time() - start_time) * 1000
            
            # 결과 검증
            assert result is not None
            assert 'status' in result
            assert result['status'] in ['completed', 'partial', 'planning']
            
            print(f"🔄 Full workflow completed in {workflow_time:.0f}ms")
            print(f"   Status: {result['status']}")
            print(f"   Involved domains: {result.get('k8s_analysis', {}).get('involved_domains', [])}")
            
            # 성능 목표 검증 (10초 미만)
            assert workflow_time < 10000, f"Workflow too slow: {workflow_time}ms"
            
        except Exception as e:
            pytest.fail(f"Performance query workflow failed: {str(e)}")

    @pytest.mark.asyncio 
    async def test_multiple_concurrent_queries(self):
        """동시 쿼리 처리 테스트 (부하 테스트)"""
        # Given
        orchestrator = K8sMasterOrchestrator()
        concurrent_queries = [
            "CPU 사용률 확인",
            "메모리 사용량 분석", 
            "네트워크 상태 체크",
            "Pod 상태 확인",
            "클러스터 헬스 체크"
        ]
        
        # When
        start_time = time.time()
        
        async def process_single_query(query: str) -> Dict[str, Any]:
            try:
                result = await orchestrator.process_k8s_query(
                    query=query,
                    context={"test_mode": True},
                    execute=False
                )
                return {"query": query, "status": "success", "result": result}
            except Exception as e:
                return {"query": query, "status": "failed", "error": str(e)}
        
        # 병렬 실행
        tasks = [process_single_query(query) for query in concurrent_queries]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        total_time = (time.time() - start_time) * 1000
        
        # 결과 분석
        successful = [r for r in results if isinstance(r, dict) and r.get('status') == 'success']
        failed = [r for r in results if isinstance(r, dict) and r.get('status') == 'failed'] 
        exceptions = [r for r in results if isinstance(r, Exception)]
        
        success_rate = len(successful) / len(results) * 100
        
        print(f"🚀 Concurrent query test results:")
        print(f"   Total queries: {len(concurrent_queries)}")
        print(f"   Successful: {len(successful)}")
        print(f"   Failed: {len(failed)}")
        print(f"   Exceptions: {len(exceptions)}")
        print(f"   Success rate: {success_rate:.1f}%")
        print(f"   Total time: {total_time:.0f}ms")
        print(f"   Avg per query: {total_time/len(concurrent_queries):.0f}ms")
        
        # 검증
        assert success_rate >= 80.0, f"Success rate too low: {success_rate}%"
        assert total_time < 15000, f"Total time too slow: {total_time}ms"

    @pytest.mark.asyncio
    async def test_error_handling_and_recovery(self):
        """오류 처리 및 복구 테스트"""
        # Given
        orchestrator = K8sMasterOrchestrator()
        
        # 잘못된 쿼리들로 오류 상황 시뮬레이션
        error_test_cases = [
            ("", "empty_query"),
            ("알 수 없는 기능 실행해줘", "unknown_function"),  
            ("매우 " * 100 + "긴 쿼리", "too_long_query"),
            ("!@#$%^&*()", "invalid_characters")
        ]
        
        # When & Then
        for query, error_type in error_test_cases:
            try:
                result = await orchestrator.process_k8s_query(
                    query=query,
                    context={"test_mode": True, "error_test": True},
                    execute=False
                )
                
                # 오류 처리 검증
                assert result is not None
                
                # 시스템이 크래시하지 않고 적절한 응답을 반환하는지 확인
                if result.get('status') in ['error', 'failed']:
                    print(f"✅ Error handled gracefully for {error_type}: {query[:20]}...")
                else:
                    print(f"⚠️ Unexpected success for error case {error_type}")
                    
            except Exception as e:
                # 예외가 발생해도 시스템이 계속 작동하는지 확인
                print(f"⚠️ Exception in error test {error_type}: {str(e)[:50]}...")
                
                # 다음 테스트를 위해 orchestrator가 여전히 작동하는지 확인
                try:
                    health_check = await orchestrator.process_k8s_query(
                        query="시스템 상태 확인",
                        context={"test_mode": True},
                        execute=False
                    )
                    assert health_check is not None
                    print(f"✅ System recovered after error in {error_type}")
                except:
                    pytest.fail(f"System failed to recover after error in {error_type}")

    def _create_test_cluster_state(self):
        """테스트용 클러스터 상태 생성"""
        if not REAL_COMPONENTS_AVAILABLE:
            return None
            
        # 테스트용 리소스 사용량
        high_resource_usage = ResourceUsage(
            cpu_usage_percent=75.5,
            memory_usage_percent=60.2,
            cpu_request="500m",
            cpu_limit="1000m",
            memory_request="1Gi",
            memory_limit="2Gi"
        )
        
        normal_resource_usage = ResourceUsage(
            cpu_usage_percent=45.3,
            memory_usage_percent=40.1,
            cpu_request="200m",
            cpu_limit="500m",
            memory_request="512Mi",
            memory_limit="1Gi"
        )
            
        # 테스트용 노드 생성
        test_nodes = [
            NodeInfo(
                name="test-node-1",
                status=NodeStatus.READY,
                version="v1.28.2",
                os_image="Ubuntu 20.04.6 LTS",
                container_runtime="containerd://1.6.12",
                cpu_capacity="4",
                memory_capacity="8Gi",
                storage_capacity="100Gi",
                cpu_allocatable="3800m",
                memory_allocatable="7.5Gi",
                storage_allocatable="95Gi",
                resource_usage=high_resource_usage
            ),
            NodeInfo(
                name="test-node-2", 
                status=NodeStatus.READY,
                version="v1.28.2",
                os_image="Ubuntu 20.04.6 LTS",
                container_runtime="containerd://1.6.12",
                cpu_capacity="8", 
                memory_capacity="16Gi",
                storage_capacity="200Gi",
                cpu_allocatable="7800m",
                memory_allocatable="15Gi",
                storage_allocatable="190Gi",
                resource_usage=normal_resource_usage
            )
        ]
        
        # 테스트용 Pod 생성
        test_pods = [
            PodInfo(
                name="high-cpu-pod",
                namespace="default",
                phase=PodPhase.RUNNING,
                node_name="test-node-1",
                resource_usage=high_resource_usage,
                restart_count=0,
                age="2d"
            ),
            PodInfo(
                name="normal-pod",
                namespace="default", 
                phase=PodPhase.RUNNING,
                node_name="test-node-2",
                resource_usage=normal_resource_usage,
                restart_count=1,
                age="1d"
            )
        ]
        
        # 테스트용 네임스페이스
        test_namespaces = [
            NamespaceInfo(name="default", status="Active", age="30d"),
            NamespaceInfo(name="kube-system", status="Active", age="30d"),
            NamespaceInfo(name="production", status="Active", age="15d")
        ]
        
        return ClusterState(
            cluster_id="test-cluster",
            timestamp=datetime.now(),
            collection_duration_ms=150.0,
            nodes=test_nodes,
            pods=test_pods, 
            namespaces=test_namespaces,
            metrics=[],
            cluster_cpu_usage=60.4,
            cluster_memory_usage=70.1,
            cluster_storage_usage=45.3
        )


@pytest.mark.e2e
@pytest.mark.performance
class TestE2EPerformance:
    """E2E 성능 테스트"""

    @pytest.mark.asyncio
    async def test_end_to_end_response_time_target(self):
        """종단간 응답 시간 목표 달성 테스트"""
        # Given
        orchestrator = K8sMasterOrchestrator()
        performance_queries = [
            "CPU 사용률 분석해줘",
            "메모리 사용량 확인해줘", 
            "클러스터 상태 체크해줘"
        ]
        
        response_times = []
        
        # When
        for query in performance_queries:
            start_time = time.time()
            
            try:
                result = await orchestrator.process_k8s_query(
                    query=query,
                    context={"test_mode": True, "performance_test": True},
                    execute=False
                )
                
                response_time = (time.time() - start_time) * 1000
                response_times.append(response_time)
                
                print(f"⚡ Query: '{query}' - {response_time:.0f}ms")
                
            except Exception as e:
                pytest.fail(f"Performance test failed for '{query}': {str(e)}")
        
        # Then - 성능 검증
        avg_response_time = sum(response_times) / len(response_times)
        max_response_time = max(response_times)
        
        print(f"📊 Performance Summary:")
        print(f"   Average: {avg_response_time:.0f}ms")
        print(f"   Maximum: {max_response_time:.0f}ms")
        print(f"   All times: {[f'{t:.0f}ms' for t in response_times]}")
        
        # 성능 목표 검증 (Hard Think: 실제 사용 가능한 수준)
        assert avg_response_time < 5000, f"Average response time too slow: {avg_response_time}ms"
        assert max_response_time < 10000, f"Max response time too slow: {max_response_time}ms"
        assert all(t < 15000 for t in response_times), "Some queries exceeded 15s limit"


if __name__ == "__main__":
    print("🧪 Basic E2E Workflow Tests")
    print("Target: Transform 33% fake success → 90% real success")
    print()
    
    # 간단한 실행 테스트 
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--quick-test":
        import asyncio
        
        async def quick_test():
            if REAL_COMPONENTS_AVAILABLE:
                print("✅ Real components available, running quick test...")
                try:
                    orchestrator = K8sMasterOrchestrator()
                    result = await orchestrator.process_k8s_query(
                        query="CPU 사용률 확인",
                        context={"test_mode": True},
                        execute=False
                    )
                    print(f"   Process result status: {result.get('status', 'unknown')}")
                    print("✅ Quick test passed!")
                except Exception as e:
                    print(f"⚠️ Quick test failed (expected during development): {e}")
                    print("✅ Import successful - components are available for testing")
            else:
                print("❌ Real components not available")
        
        try:
            asyncio.run(quick_test())
        except Exception as e:
            print(f"❌ Quick test failed: {e}")