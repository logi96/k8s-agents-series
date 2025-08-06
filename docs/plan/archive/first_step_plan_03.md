# CLI ↔ Agent ↔ MCP 연결 완성 - Phase 3.1~3.3 실행 계획서

## 🎯 Phase 3: 최종 검증 및 품질 보증

**목표**: 실제 사용자 시나리오 기반 종합 테스트 및 프로덕션 준비 완료  
**우선순위**: 높음 (사용자 전달 핵심)  
**예상 소요시간**: 6-10시간  
**전제조건**: Phase 1.3, Phase 2.1~2.3 완료 (통합 테스트 + 에러 처리 완성)

---

## 📋 Phase 3 전체 개요

### Phase 3.1: End-to-End 테스트 시나리오 실행
- 실제 사용자 여정을 반영한 종합적 시스템 테스트
- 정상 케이스, 에러 케이스, 권한 케이스별 자동화된 검증

### Phase 3.2: 성능 검증
- 응답 시간 <3초 목표 달성 확인
- 메모리 사용량 최적화 및 동시 요청 처리 안정성 검증

### Phase 3.3: 사용자 경험 검증
- 직관적인 인터페이스 및 학습 곡선 최소화
- 실제 사용자 피드백 수집 및 개선사항 도출

---

## 🧪 Phase 3.1: End-to-End 테스트 시나리오 실행

### 작업 1: 통합 테스트 스크립트 개발

#### 신규 파일 생성: `tests/integration/test_cli_e2e.py`

```python
"""End-to-End CLI 테스트 시나리오.

실제 사용자 시나리오를 바탕으로 한 종합적인 시스템 테스트입니다.
MCP 서버, K8s 클러스터, CLI 전체 스택의 통합 동작을 검증합니다.
"""

import asyncio
import pytest
import time
from typing import List, Dict, Any
from datetime import datetime, timedelta
import subprocess
import json

from interfaces.cli.main import K8sOpsCLI, ChatSession
from agents.shared.mcp_client import KubernetesMCPClient
from agents.shared.mcp_errors import MCPClientError

class E2ETestRunner:
    """End-to-End 테스트 실행기"""
    
    def __init__(self):
        self.test_results: List[Dict[str, Any]] = []
        self.cli = K8sOpsCLI()
        self.session = ChatSession()
        self.start_time = datetime.now()
        
    async def run_all_scenarios(self) -> Dict[str, Any]:
        """모든 테스트 시나리오 실행"""
        scenarios = [
            self.scenario_normal_user_journey,
            self.scenario_error_handling,
            self.scenario_permission_cases,
            self.scenario_performance_stress,
            self.scenario_recovery_flow,
            self.scenario_concurrent_usage
        ]
        
        results = {
            "total_scenarios": len(scenarios),
            "passed": 0,
            "failed": 0,
            "scenarios": [],
            "execution_time": 0,
            "system_health": await self._check_system_health()
        }
        
        for scenario in scenarios:
            try:
                scenario_result = await scenario()
                results["scenarios"].append(scenario_result)
                
                if scenario_result["status"] == "passed":
                    results["passed"] += 1
                else:
                    results["failed"] += 1
                    
            except Exception as e:
                results["scenarios"].append({
                    "name": scenario.__name__,
                    "status": "failed",
                    "error": str(e),
                    "execution_time": 0
                })
                results["failed"] += 1
        
        results["execution_time"] = (datetime.now() - self.start_time).total_seconds()
        return results

    async def scenario_normal_user_journey(self) -> Dict[str, Any]:
        """시나리오 1: 정상 사용자 여정"""
        scenario_start = time.time()
        test_queries = [
            "노드 목록을 보여주세요",
            "default 네임스페이스의 Pod 상태는?",
            "네임스페이스 목록을 알려주세요",
            "kube-system 네임스페이스의 서비스는?",
            "클러스터 리소스 사용량은?"
        ]
        
        results = []
        for query in test_queries:
            query_start = time.time()
            try:
                response = await self.cli.process_query(query)
                query_time = time.time() - query_start
                
                # 응답 검증
                success = (
                    "❌" not in response and 
                    len(response) > 10 and
                    query_time < 10.0  # 10초 이내 응답
                )
                
                results.append({
                    "query": query,
                    "response_time": query_time,
                    "success": success,
                    "response_length": len(response)
                })
                
            except Exception as e:
                results.append({
                    "query": query,
                    "response_time": time.time() - query_start,
                    "success": False,
                    "error": str(e)
                })
        
        # 시나리오 결과 분석
        total_time = time.time() - scenario_start
        success_count = sum(1 for r in results if r["success"])
        average_response_time = sum(r["response_time"] for r in results) / len(results)
        
        return {
            "name": "normal_user_journey",
            "status": "passed" if success_count >= 4 else "failed",
            "execution_time": total_time,
            "queries_tested": len(test_queries),
            "successful_queries": success_count,
            "average_response_time": average_response_time,
            "details": results
        }

    async def scenario_error_handling(self) -> Dict[str, Any]:
        """시나리오 2: 에러 처리 검증"""
        scenario_start = time.time()
        error_test_cases = [
            {
                "query": "non-existent-namespace의 Pod를 보여주세요",
                "expected_error_type": "resource_not_found",
                "should_contain": ["찾을 수 없습니다", "🔍"]
            },
            {
                "query": "잘못된명령어12345",
                "expected_error_type": "invalid_request", 
                "should_contain": ["도움말", "help"]
            },
            {
                "query": "매우매우매우복잡한쿼리" * 100,  # 의도적으로 복잡한 쿼리
                "expected_error_type": "timeout",
                "should_contain": ["시간", "timeout", "⏱️"]
            }
        ]
        
        results = []
        for test_case in error_test_cases:
            try:
                response = await self.cli.process_query(test_case["query"])
                
                # 에러 메시지 검증
                contains_expected = any(
                    keyword in response.lower() 
                    for keyword in test_case["should_contain"]
                )
                
                # 사용자 친화적 메시지 확인
                is_user_friendly = (
                    "해결 방법" in response or
                    "🔧" in response or
                    "💡" in response
                )
                
                results.append({
                    "query": test_case["query"][:50] + "...",
                    "expected_type": test_case["expected_error_type"],
                    "contains_expected": contains_expected,
                    "is_user_friendly": is_user_friendly,
                    "success": contains_expected and is_user_friendly
                })
                
            except Exception as e:
                results.append({
                    "query": test_case["query"][:50] + "...",
                    "expected_type": test_case["expected_error_type"],
                    "success": False,
                    "error": str(e)
                })
        
        success_count = sum(1 for r in results if r.get("success", False))
        
        return {
            "name": "error_handling",
            "status": "passed" if success_count >= 2 else "failed",
            "execution_time": time.time() - scenario_start,
            "test_cases": len(error_test_cases),
            "successful_cases": success_count,
            "details": results
        }

    async def scenario_permission_cases(self) -> Dict[str, Any]:
        """시나리오 3: 권한 케이스 검증"""
        scenario_start = time.time()
        
        # 현재 사용자 권한 확인
        try:
            # kubectl 권한 확인
            can_list_nodes = await self._check_kubectl_permission("get", "nodes")
            can_list_all_pods = await self._check_kubectl_permission("get", "pods", "--all-namespaces")
            can_access_secrets = await self._check_kubectl_permission("get", "secrets", "-n", "kube-system")
            
            permission_tests = [
                {
                    "query": "노드 목록을 보여주세요",
                    "should_work": can_list_nodes,
                    "resource": "nodes"
                },
                {
                    "query": "모든 네임스페이스의 Pod를 보여주세요", 
                    "should_work": can_list_all_pods,
                    "resource": "pods"
                },
                {
                    "query": "kube-system의 secrets를 보여주세요",
                    "should_work": can_access_secrets,
                    "resource": "secrets"
                }
            ]
            
            results = []
            for test in permission_tests:
                response = await self.cli.process_query(test["query"])
                
                if test["should_work"]:
                    # 성공해야 하는 경우
                    success = "✅" in response and "❌" not in response
                else:
                    # 권한 에러가 나와야 하는 경우
                    success = ("권한" in response or "🔒" in response or "permission" in response.lower())
                
                results.append({
                    "query": test["query"],
                    "resource": test["resource"],
                    "expected_to_work": test["should_work"],
                    "actual_success": "✅" in response,
                    "proper_handling": success
                })
            
            success_count = sum(1 for r in results if r["proper_handling"])
            
            return {
                "name": "permission_cases",
                "status": "passed" if success_count >= 2 else "failed",
                "execution_time": time.time() - scenario_start,
                "test_cases": len(permission_tests),
                "properly_handled": success_count,
                "user_permissions": {
                    "can_list_nodes": can_list_nodes,
                    "can_list_all_pods": can_list_all_pods,
                    "can_access_secrets": can_access_secrets
                },
                "details": results
            }
            
        except Exception as e:
            return {
                "name": "permission_cases",
                "status": "failed",
                "execution_time": time.time() - scenario_start,
                "error": f"Permission check failed: {str(e)}"
            }

    async def scenario_performance_stress(self) -> Dict[str, Any]:
        """시나리오 4: 성능 스트레스 테스트"""
        scenario_start = time.time()
        
        # 연속 쿼리 테스트 (부하 테스트)
        stress_queries = ["노드 상태는?"] * 10  # 동일 쿼리 10회
        response_times = []
        
        for i, query in enumerate(stress_queries):
            query_start = time.time()
            try:
                await self.cli.process_query(f"{query} (테스트 {i+1})")
                response_time = time.time() - query_start
                response_times.append(response_time)
            except Exception as e:
                response_times.append(999.0)  # 실패 시 매우 높은 시간
        
        # 성능 분석
        avg_response_time = sum(response_times) / len(response_times)
        max_response_time = max(response_times)
        min_response_time = min(response_times)
        success_rate = sum(1 for t in response_times if t < 10.0) / len(response_times) * 100
        
        # 메모리 사용량 체크 (간접적)
        import psutil
        import os
        current_process = psutil.Process(os.getpid())
        memory_usage_mb = current_process.memory_info().rss / 1024 / 1024
        
        return {
            "name": "performance_stress",
            "status": "passed" if avg_response_time < 5.0 and success_rate > 80 else "failed",
            "execution_time": time.time() - scenario_start,
            "queries_executed": len(stress_queries),
            "average_response_time": avg_response_time,
            "max_response_time": max_response_time,
            "min_response_time": min_response_time,
            "success_rate": success_rate,
            "memory_usage_mb": memory_usage_mb,
            "performance_target_met": avg_response_time < 3.0  # 목표: 3초 미만
        }

    async def scenario_recovery_flow(self) -> Dict[str, Any]:
        """시나리오 5: 복구 플로우 검증"""
        scenario_start = time.time()
        
        recovery_steps = []
        
        # 1. 정상 동작 확인
        step1_start = time.time()
        try:
            response1 = await self.cli.process_query("노드 목록을 보여주세요")
            step1_success = "✅" in response1
            recovery_steps.append({
                "step": "initial_connection",
                "success": step1_success,
                "time": time.time() - step1_start
            })
        except Exception as e:
            recovery_steps.append({
                "step": "initial_connection", 
                "success": False,
                "error": str(e),
                "time": time.time() - step1_start
            })
        
        # 2. 오프라인 모드 테스트
        step2_start = time.time()
        self.session.offline_mode = True
        try:
            response2 = await self.session.process_user_input("Pod 목록을 보여주세요")
            step2_success = "오프라인" in response2 or "kubectl" in response2
            recovery_steps.append({
                "step": "offline_mode",
                "success": step2_success,
                "time": time.time() - step2_start
            })
        except Exception as e:
            recovery_steps.append({
                "step": "offline_mode",
                "success": False,
                "error": str(e),
                "time": time.time() - step2_start
            })
        
        # 3. 온라인 모드 복구
        step3_start = time.time()
        self.session.offline_mode = False
        try:
            response3 = await self.cli.process_query("네임스페이스 목록을 보여주세요")
            step3_success = "✅" in response3 or "namespace" in response3.lower()
            recovery_steps.append({
                "step": "recovery_to_online",
                "success": step3_success,
                "time": time.time() - step3_start
            })
        except Exception as e:
            recovery_steps.append({
                "step": "recovery_to_online",
                "success": False,
                "error": str(e),
                "time": time.time() - step3_start
            })
        
        successful_steps = sum(1 for step in recovery_steps if step["success"])
        
        return {
            "name": "recovery_flow",
            "status": "passed" if successful_steps >= 2 else "failed",
            "execution_time": time.time() - scenario_start,
            "total_steps": len(recovery_steps),
            "successful_steps": successful_steps,
            "details": recovery_steps
        }

    async def scenario_concurrent_usage(self) -> Dict[str, Any]:
        """시나리오 6: 동시 사용 테스트"""
        scenario_start = time.time()
        
        # 동시 요청 시뮬레이션
        concurrent_queries = [
            "노드 상태는?",
            "Pod 목록을 보여주세요", 
            "네임스페이스는?",
            "서비스 목록은?",
            "리소스 사용량은?"
        ]
        
        # asyncio.gather를 사용한 동시 실행
        tasks = [
            self.cli.process_query(query) 
            for query in concurrent_queries
        ]
        
        concurrent_start = time.time()
        try:
            responses = await asyncio.gather(*tasks, return_exceptions=True)
            concurrent_time = time.time() - concurrent_start
            
            # 결과 분석
            successful_responses = sum(
                1 for response in responses 
                if isinstance(response, str) and "✅" in response
            )
            
            error_responses = sum(
                1 for response in responses 
                if isinstance(response, Exception)
            )
            
            return {
                "name": "concurrent_usage",
                "status": "passed" if successful_responses >= 3 and error_responses == 0 else "failed",
                "execution_time": time.time() - scenario_start,
                "concurrent_execution_time": concurrent_time,
                "total_requests": len(concurrent_queries),
                "successful_requests": successful_responses,
                "error_requests": error_responses,
                "requests_per_second": len(concurrent_queries) / concurrent_time if concurrent_time > 0 else 0
            }
            
        except Exception as e:
            return {
                "name": "concurrent_usage",
                "status": "failed",
                "execution_time": time.time() - scenario_start,
                "error": str(e)
            }

    async def _check_system_health(self) -> Dict[str, Any]:
        """시스템 상태 확인"""
        health = {
            "mcp_server": False,
            "k8s_cluster": False,
            "kubectl_available": False
        }
        
        try:
            # MCP 클라이언트 연결 테스트
            mcp_client = KubernetesMCPClient()
            await mcp_client.list_nodes()
            health["mcp_server"] = True
        except:
            pass
        
        try:
            # kubectl 사용 가능 여부
            result = subprocess.run(["kubectl", "version", "--client"], 
                                  capture_output=True, timeout=5)
            health["kubectl_available"] = result.returncode == 0
        except:
            pass
        
        try:
            # K8s 클러스터 연결
            result = subprocess.run(["kubectl", "cluster-info"], 
                                  capture_output=True, timeout=10)
            health["k8s_cluster"] = result.returncode == 0
        except:
            pass
            
        return health

    async def _check_kubectl_permission(self, verb: str, resource: str, *args) -> bool:
        """kubectl 권한 확인"""
        try:
            cmd = ["kubectl", "auth", "can-i", verb, resource] + list(args)
            result = subprocess.run(cmd, capture_output=True, timeout=5)
            return result.returncode == 0 and b"yes" in result.stdout.lower()
        except:
            return False


# pytest 테스트 함수들
@pytest.mark.asyncio
async def test_normal_user_journey():
    """정상 사용자 여정 테스트"""
    runner = E2ETestRunner()
    result = await runner.scenario_normal_user_journey()
    
    assert result["status"] == "passed", f"Normal user journey failed: {result}"
    assert result["successful_queries"] >= 4, "Not enough successful queries"
    assert result["average_response_time"] < 10.0, "Response time too slow"

@pytest.mark.asyncio
async def test_error_handling():
    """에러 처리 테스트"""
    runner = E2ETestRunner()
    result = await runner.scenario_error_handling()
    
    assert result["status"] == "passed", f"Error handling failed: {result}"
    assert result["successful_cases"] >= 2, "Error handling not working properly"

@pytest.mark.asyncio
async def test_performance_stress():
    """성능 스트레스 테스트"""
    runner = E2ETestRunner()
    result = await runner.scenario_performance_stress()
    
    assert result["status"] == "passed", f"Performance test failed: {result}"
    assert result["success_rate"] > 80, "Success rate too low"
    assert result["memory_usage_mb"] < 500, "Memory usage too high"

@pytest.mark.asyncio 
async def test_full_e2e_suite():
    """전체 E2E 테스트 스위트"""
    runner = E2ETestRunner()
    results = await runner.run_all_scenarios()
    
    assert results["failed"] == 0, f"Some scenarios failed: {results['scenarios']}"
    assert results["passed"] >= 4, "Not enough scenarios passed"
    
    # 결과 리포트 저장
    import json
    with open("e2e_test_report.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
```

### 작업 2: 테스트 실행 스크립트

#### 신규 파일 생성: `scripts/run_e2e_tests.py`

```python
"""E2E 테스트 실행 스크립트.

통합 테스트를 실행하고 상세한 보고서를 생성합니다.
"""

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

from tests.integration.test_cli_e2e import E2ETestRunner

async def main():
    """메인 실행 함수"""
    print("🚀 K8s CLI E2E 테스트 시작...")
    print(f"📅 실행 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("-" * 60)
    
    # 테스트 실행
    runner = E2ETestRunner()
    results = await runner.run_all_scenarios()
    
    # 결과 출력
    print(f"\n📊 테스트 결과 요약:")
    print(f"  총 시나리오: {results['total_scenarios']}")
    print(f"  성공: {results['passed']} ✅")
    print(f"  실패: {results['failed']} ❌")
    print(f"  실행 시간: {results['execution_time']:.2f}초")
    
    # 시스템 상태
    health = results['system_health']
    print(f"\n🏥 시스템 상태:")
    print(f"  MCP 서버: {'✅' if health['mcp_server'] else '❌'}")
    print(f"  K8s 클러스터: {'✅' if health['k8s_cluster'] else '❌'}")
    print(f"  kubectl: {'✅' if health['kubectl_available'] else '❌'}")
    
    # 상세 결과
    print(f"\n📋 시나리오별 상세 결과:")
    for scenario in results['scenarios']:
        status_icon = "✅" if scenario['status'] == 'passed' else "❌"
        print(f"  {status_icon} {scenario['name']}: {scenario.get('execution_time', 0):.2f}초")
        
        if scenario['status'] == 'failed' and 'error' in scenario:
            print(f"    오류: {scenario['error']}")
    
    # 보고서 파일 저장
    report_path = Path("reports/e2e_test_report.json")
    report_path.parent.mkdir(exist_ok=True)
    
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print(f"\n📄 상세 보고서 저장: {report_path}")
    
    # 성공/실패 코드 반환
    if results['failed'] > 0:
        print("\n❌ 일부 테스트가 실패했습니다.")
        sys.exit(1)
    else:
        print("\n✅ 모든 테스트가 성공했습니다!")
        sys.exit(0)

if __name__ == "__main__":
    asyncio.run(main())
```

---

## ⚡ Phase 3.2: 성능 검증

### 작업 1: 성능 모니터링 도구

#### 신규 파일 생성: `interfaces/cli/performance_monitor.py`

```python
"""CLI 성능 모니터링 도구.

응답 시간, 메모리 사용량, CPU 사용률을 측정하고 분석합니다.
"""

import time
import psutil
import asyncio
from typing import Dict, List, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime
import functools
import json

@dataclass 
class PerformanceMetrics:
    """성능 메트릭 데이터"""
    response_times: List[float] = field(default_factory=list)
    memory_usage: List[float] = field(default_factory=list)  # MB
    cpu_usage: List[float] = field(default_factory=list)     # %
    timestamps: List[datetime] = field(default_factory=list)
    error_count: int = 0
    success_count: int = 0

class PerformanceMonitor:
    """성능 모니터링 클래스"""
    
    def __init__(self):
        self.metrics = PerformanceMetrics()
        self.monitoring_active = False
        self.baseline_memory = self._get_current_memory()
        
    def start_monitoring(self):
        """모니터링 시작"""
        self.monitoring_active = True
        self.baseline_memory = self._get_current_memory()
        
    def stop_monitoring(self):
        """모니터링 중지"""
        self.monitoring_active = False
        
    def _get_current_memory(self) -> float:
        """현재 메모리 사용량 (MB)"""
        import os
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / 1024 / 1024
        
    def _get_current_cpu(self) -> float:
        """현재 CPU 사용률 (%)"""
        import os
        process = psutil.Process(os.getpid())
        return process.cpu_percent()

    def measure_response_time(self, func: Callable):
        """응답 시간 측정 데코레이터"""
        if asyncio.iscoroutinefunction(func):
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                start_time = time.time()
                start_memory = self._get_current_memory()
                
                try:
                    result = await func(*args, **kwargs)
                    self.metrics.success_count += 1
                    
                except Exception as e:
                    self.metrics.error_count += 1
                    raise
                    
                finally:
                    end_time = time.time()
                    end_memory = self._get_current_memory()
                    
                    if self.monitoring_active:
                        response_time = end_time - start_time
                        self.metrics.response_times.append(response_time)
                        self.metrics.memory_usage.append(end_memory)
                        self.metrics.cpu_usage.append(self._get_current_cpu())
                        self.metrics.timestamps.append(datetime.now())
                
                return result
            return async_wrapper
        else:
            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs):
                start_time = time.time()
                start_memory = self._get_current_memory()
                
                try:
                    result = func(*args, **kwargs)
                    self.metrics.success_count += 1
                    
                except Exception as e:
                    self.metrics.error_count += 1
                    raise
                    
                finally:
                    end_time = time.time()
                    end_memory = self._get_current_memory()
                    
                    if self.monitoring_active:
                        response_time = end_time - start_time
                        self.metrics.response_times.append(response_time)
                        self.metrics.memory_usage.append(end_memory)
                        self.metrics.cpu_usage.append(self._get_current_cpu())
                        self.metrics.timestamps.append(datetime.now())
                
                return result
            return sync_wrapper

    def get_performance_summary(self) -> Dict[str, Any]:
        """성능 요약 정보"""
        if not self.metrics.response_times:
            return {"error": "No data collected"}
            
        response_times = self.metrics.response_times
        memory_usage = self.metrics.memory_usage
        cpu_usage = self.metrics.cpu_usage
        
        return {
            "response_time": {
                "average": sum(response_times) / len(response_times),
                "min": min(response_times),
                "max": max(response_times),
                "p95": self._percentile(response_times, 95),
                "p99": self._percentile(response_times, 99),
                "target_met": sum(1 for t in response_times if t < 3.0) / len(response_times) * 100
            },
            "memory": {
                "current_mb": self._get_current_memory(),
                "baseline_mb": self.baseline_memory,
                "peak_mb": max(memory_usage) if memory_usage else 0,
                "average_mb": sum(memory_usage) / len(memory_usage) if memory_usage else 0,
                "growth_mb": max(memory_usage) - min(memory_usage) if memory_usage else 0
            },
            "cpu": {
                "average_percent": sum(cpu_usage) / len(cpu_usage) if cpu_usage else 0,
                "peak_percent": max(cpu_usage) if cpu_usage else 0
            },
            "operations": {
                "total": self.metrics.success_count + self.metrics.error_count,
                "successful": self.metrics.success_count,
                "failed": self.metrics.error_count,
                "success_rate": (self.metrics.success_count / 
                               max(1, self.metrics.success_count + self.metrics.error_count)) * 100
            },
            "performance_grade": self._calculate_performance_grade()
        }

    def _percentile(self, data: List[float], percentile: int) -> float:
        """백분위수 계산"""
        if not data:
            return 0.0
        sorted_data = sorted(data)
        index = int(len(sorted_data) * percentile / 100)
        return sorted_data[min(index, len(sorted_data) - 1)]

    def _calculate_performance_grade(self) -> str:
        """성능 등급 계산"""
        if not self.metrics.response_times:
            return "Unknown"
            
        avg_response = sum(self.metrics.response_times) / len(self.metrics.response_times)
        success_rate = (self.metrics.success_count / 
                       max(1, self.metrics.success_count + self.metrics.error_count)) * 100
        
        current_memory = self._get_current_memory()
        memory_ok = current_memory < 500  # 500MB 이하
        
        if avg_response < 1.0 and success_rate > 95 and memory_ok:
            return "A+ (Excellent)"
        elif avg_response < 2.0 and success_rate > 90 and memory_ok:
            return "A (Very Good)"  
        elif avg_response < 3.0 and success_rate > 85:
            return "B (Good)"
        elif avg_response < 5.0 and success_rate > 80:
            return "C (Acceptable)"
        else:
            return "D (Needs Improvement)"

    def generate_performance_report(self, output_file: str = None) -> str:
        """성능 보고서 생성"""
        summary = self.get_performance_summary()
        
        report = f"""
🚀 K8s CLI 성능 보고서
========================

📊 응답 시간 분석:
  평균: {summary['response_time']['average']:.3f}초
  최소: {summary['response_time']['min']:.3f}초
  최대: {summary['response_time']['max']:.3f}초
  95%: {summary['response_time']['p95']:.3f}초
  99%: {summary['response_time']['p99']:.3f}초
  목표 달성률 (<3초): {summary['response_time']['target_met']:.1f}%

💾 메모리 사용량:
  현재: {summary['memory']['current_mb']:.1f}MB
  기준점: {summary['memory']['baseline_mb']:.1f}MB
  최대: {summary['memory']['peak_mb']:.1f}MB
  평균: {summary['memory']['average_mb']:.1f}MB
  증가량: {summary['memory']['growth_mb']:.1f}MB

🔥 CPU 사용률:
  평균: {summary['cpu']['average_percent']:.1f}%
  최대: {summary['cpu']['peak_percent']:.1f}%

📈 작업 통계:
  총 작업: {summary['operations']['total']}개
  성공: {summary['operations']['successful']}개
  실패: {summary['operations']['failed']}개
  성공률: {summary['operations']['success_rate']:.1f}%

🏆 성능 등급: {summary['performance_grade']}

📅 생성 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """
        
        if output_file:
            with open(output_file, "w", encoding="utf-8") as f:
                f.write(report)
                f.write("\n\n" + json.dumps(summary, indent=2, ensure_ascii=False))
        
        return report

    async def run_performance_benchmark(self, cli_instance) -> Dict[str, Any]:
        """성능 벤치마크 실행"""
        benchmark_queries = [
            "노드 목록을 보여주세요",
            "default 네임스페이스의 Pod 상태는?",
            "네임스페이스 목록을 알려주세요",
            "서비스 목록은?",
            "리소스 사용량은?",
        ]
        
        # 워밍업 (JIT 컴파일 등을 위해)
        print("🔥 워밍업 중...")
        for _ in range(3):
            await cli_instance.process_query("노드 상태는?")
        
        # 실제 벤치마크
        print("📊 벤치마크 실행 중...")
        self.start_monitoring()
        
        # 단일 쿼리 성능 테스트
        for query in benchmark_queries:
            for _ in range(5):  # 각 쿼리를 5번씩
                measured_query = self.measure_response_time(cli_instance.process_query)
                await measured_query(query)
        
        # 동시 쿼리 성능 테스트  
        concurrent_tasks = [
            self.measure_response_time(cli_instance.process_query)(query)
            for query in benchmark_queries
        ]
        await asyncio.gather(*concurrent_tasks)
        
        self.stop_monitoring()
        
        return self.get_performance_summary()


# 전역 모니터 인스턴스
performance_monitor = PerformanceMonitor()
```

### 작업 2: CLI에 성능 모니터링 통합

#### 파일 수정: `interfaces/cli/main.py`

```python
from interfaces.cli.performance_monitor import performance_monitor

class K8sOpsCLI:
    def __init__(self) -> None:
        # 기존 코드...
        self.performance_monitoring = False
        
    async def process_query(
        self, query: str, context: dict[str, Any] | None = None
    ) -> str:
        """쿼리 처리 - 성능 모니터링 통합"""
        
        # 성능 모니터링이 활성화된 경우
        if self.performance_monitoring:
            monitored_process = performance_monitor.measure_response_time(
                self._process_query_internal
            )
            return await monitored_process(query, context)
        else:
            return await self._process_query_internal(query, context)
    
    async def _process_query_internal(
        self, query: str, context: dict[str, Any] | None = None
    ) -> str:
        """실제 쿼리 처리 로직 (기존 process_query 내용)"""
        # 기존 process_query 메서드의 내용을 여기로 이동
        try:
            await self._init_master()
            
            if self.master_agent is None:
                error_msg = "Master agent not initialized"
                self._add_to_history(query, context, error_msg, "error")
                return self._format_system_error(error_msg)

            result = await self.master_agent.process(
                query=query,
                context=context or {},
                execute=False,
                auto_approve=False
            )

            formatted_response = self._format_agent_response(result)
            self._add_to_history(query, context, formatted_response, "success")
            
            return formatted_response

        except MCPClientError as e:
            return self._handle_mcp_error(e, query, context)
            
        except Exception as e:
            error_msg = f"쿼리 처리 중 예상치 못한 오류가 발생했습니다: {str(e)}"
            self._add_to_history(query, context, error_msg, "error")
            return self._format_system_error(error_msg)

    def enable_performance_monitoring(self):
        """성능 모니터링 활성화"""
        self.performance_monitoring = True
        performance_monitor.start_monitoring()
        
    def disable_performance_monitoring(self):
        """성능 모니터링 비활성화"""
        self.performance_monitoring = False
        performance_monitor.stop_monitoring()
        
    def get_performance_report(self) -> str:
        """성능 보고서 생성"""
        return performance_monitor.generate_performance_report()

# ChatSession에 성능 명령어 추가
class ChatSession:
    async def process_user_input(self, user_input: str) -> str:
        """사용자 입력 처리 - 성능 명령어 추가"""
        
        # 성능 관련 특수 명령어
        if user_input.strip().lower() == "/perf":
            self.cli.enable_performance_monitoring()
            return "📊 성능 모니터링이 활성화되었습니다"
            
        if user_input.strip().lower() == "/perf-off":
            self.cli.disable_performance_monitoring()
            return "📊 성능 모니터링이 비활성화되었습니다"
            
        if user_input.strip().lower() == "/perf-report":
            return self.cli.get_performance_report()
            
        if user_input.strip().lower() == "/benchmark":
            from interfaces.cli.performance_monitor import performance_monitor
            print("🚀 벤치마크 실행 중... (30초 소요)")
            benchmark_result = await performance_monitor.run_performance_benchmark(self.cli)
            
            grade = benchmark_result.get('performance_grade', 'Unknown')
            avg_time = benchmark_result.get('response_time', {}).get('average', 0)
            success_rate = benchmark_result.get('operations', {}).get('success_rate', 0)
            
            return f"""
🏆 벤치마크 결과:
  성능 등급: {grade}
  평균 응답 시간: {avg_time:.3f}초
  성공률: {success_rate:.1f}%
  
상세 보고서는 /perf-report 명령어로 확인하세요
            """
        
        # 기존 처리 로직...
        # (기존 process_user_input 내용)
```

---

## 🎯 Phase 3.3: 사용자 경험 검증

### 작업 1: 사용성 평가 도구

#### 신규 파일 생성: `interfaces/cli/usability_analyzer.py`

```python
"""사용성 분석 도구.

사용자 인터페이스의 직관성, 학습 곡선, 만족도를 분석합니다.
"""

from typing import Dict, List, Any
from datetime import datetime, timedelta
from dataclasses import dataclass, field
import json
import re

@dataclass
class UsabilityMetrics:
    """사용성 메트릭"""
    session_duration: float = 0.0
    queries_per_session: int = 0
    help_requests: int = 0
    error_recovery_time: List[float] = field(default_factory=list)
    query_complexity_scores: List[int] = field(default_factory=list)
    user_satisfaction_indicators: List[str] = field(default_factory=list)

class UsabilityAnalyzer:
    """사용성 분석기"""
    
    def __init__(self):
        self.metrics = UsabilityMetrics()
        self.session_start = datetime.now()
        self.last_error_time = None
        self.onboarding_completed = False
        
    def analyze_query_complexity(self, query: str) -> int:
        """쿼리 복잡도 분석 (1-10 점수)"""
        complexity_factors = {
            # 기본 키워드 (낮은 복잡도)
            'basic_keywords': ['노드', '목록', '상태', 'Pod', '네임스페이스'],
            # 필터링/조건 (중간 복잡도) 
            'filtering': ['에서', '의', '만', '제외', '포함'],
            # 복잡한 작업 (높은 복잡도)
            'complex_operations': ['분석', '최적화', '비교', '예측', '추천'],
            # 다중 리소스 (높은 복잡도)
            'multi_resource': ['모든', '전체', '각각', '비교']
        }
        
        score = 1  # 기본 점수
        query_lower = query.lower()
        
        # 기본 키워드 확인
        basic_count = sum(1 for keyword in complexity_factors['basic_keywords'] 
                         if keyword in query_lower)
        score += min(basic_count, 2)  # 최대 2점 추가
        
        # 필터링 조건 확인
        filtering_count = sum(1 for keyword in complexity_factors['filtering']
                            if keyword in query_lower)
        score += filtering_count * 2  # 각각 2점
        
        # 복잡한 작업 확인
        complex_count = sum(1 for keyword in complexity_factors['complex_operations']
                          if keyword in query_lower)
        score += complex_count * 3  # 각각 3점
        
        # 다중 리소스 확인
        multi_count = sum(1 for keyword in complexity_factors['multi_resource']
                        if keyword in query_lower)
        score += multi_count * 2  # 각각 2점
        
        # 쿼리 길이 고려
        if len(query) > 50:
            score += 1
        if len(query) > 100:
            score += 1
            
        return min(score, 10)  # 최대 10점

    def record_query(self, query: str, response: str, response_time: float):
        """쿼리 기록 및 분석"""
        self.metrics.queries_per_session += 1
        
        # 복잡도 분석
        complexity = self.analyze_query_complexity(query)
        self.metrics.query_complexity_scores.append(complexity)
        
        # 도움말 요청 확인
        if any(keyword in query.lower() for keyword in ['help', '도움', '도움말', '?']):
            self.metrics.help_requests += 1
        
        # 만족도 지표 분석
        self._analyze_user_satisfaction(query, response)
        
        # 에러 복구 시간 측정
        if "❌" in response:
            self.last_error_time = datetime.now()
        elif self.last_error_time and "✅" in response:
            recovery_time = (datetime.now() - self.last_error_time).total_seconds()
            self.metrics.error_recovery_time.append(recovery_time)
            self.last_error_time = None

    def _analyze_user_satisfaction(self, query: str, response: str):
        """사용자 만족도 지표 분석"""
        
        # 긍정적 지표
        positive_indicators = []
        if "✅" in response:
            positive_indicators.append("successful_response")
        if len(response) > 50:  # 충분한 정보 제공
            positive_indicators.append("detailed_response")
        if "💡" in response:  # 유용한 팁 제공
            positive_indicators.append("helpful_tips")
        if "🔧" in response:  # 해결책 제시
            positive_indicators.append("solution_provided")
            
        # 부정적 지표  
        negative_indicators = []
        if "❌" in response:
            negative_indicators.append("error_occurred")
        if len(response) < 20:  # 너무 짧은 응답
            negative_indicators.append("insufficient_response")
        if "알 수 없는" in response:
            negative_indicators.append("unknown_error")
            
        # 기록
        self.metrics.user_satisfaction_indicators.extend(positive_indicators)
        self.metrics.user_satisfaction_indicators.extend([f"negative_{ind}" for ind in negative_indicators])

    def complete_session(self):
        """세션 완료 처리"""
        self.metrics.session_duration = (datetime.now() - self.session_start).total_seconds()

    def calculate_usability_score(self) -> Dict[str, Any]:
        """사용성 점수 계산"""
        if self.metrics.queries_per_session == 0:
            return {"error": "No queries recorded"}
            
        # 1. 학습 곡선 점수 (복잡도 증가 패턴)
        learning_curve_score = self._calculate_learning_curve_score()
        
        # 2. 에러 복구 점수 (빠른 복구 시간)
        error_recovery_score = self._calculate_error_recovery_score()
        
        # 3. 자립성 점수 (도움말 요청 빈도)
        independence_score = self._calculate_independence_score()
        
        # 4. 만족도 점수 (긍정적 지표 비율)
        satisfaction_score = self._calculate_satisfaction_score()
        
        # 5. 효율성 점수 (세션당 쿼리 수, 세션 지속 시간)
        efficiency_score = self._calculate_efficiency_score()
        
        # 종합 점수 (가중 평균)
        overall_score = (
            learning_curve_score * 0.25 +
            error_recovery_score * 0.20 +
            independence_score * 0.20 +
            satisfaction_score * 0.25 +
            efficiency_score * 0.10
        )
        
        return {
            "overall_score": overall_score,
            "grade": self._score_to_grade(overall_score),
            "detailed_scores": {
                "learning_curve": learning_curve_score,
                "error_recovery": error_recovery_score,
                "independence": independence_score,
                "satisfaction": satisfaction_score,
                "efficiency": efficiency_score
            },
            "metrics": {
                "session_duration_minutes": self.metrics.session_duration / 60,
                "queries_per_session": self.metrics.queries_per_session,
                "help_requests": self.metrics.help_requests,
                "average_query_complexity": (
                    sum(self.metrics.query_complexity_scores) / 
                    len(self.metrics.query_complexity_scores) if self.metrics.query_complexity_scores else 0
                ),
                "error_recovery_average": (
                    sum(self.metrics.error_recovery_time) / 
                    len(self.metrics.error_recovery_time) if self.metrics.error_recovery_time else 0
                )
            },
            "recommendations": self._generate_recommendations(overall_score)
        }

    def _calculate_learning_curve_score(self) -> float:
        """학습 곡선 점수 계산"""
        if len(self.metrics.query_complexity_scores) < 3:
            return 50.0  # 중간 점수
            
        # 복잡도가 시간에 따라 증가하는지 확인
        first_half = self.metrics.query_complexity_scores[:len(self.metrics.query_complexity_scores)//2]
        second_half = self.metrics.query_complexity_scores[len(self.metrics.query_complexity_scores)//2:]
        
        first_avg = sum(first_half) / len(first_half)
        second_avg = sum(second_half) / len(second_half)
        
        # 복잡도 증가 = 학습 진행
        improvement = second_avg - first_avg
        
        if improvement > 2:
            return 90.0  # 우수한 학습 진행
        elif improvement > 1:
            return 75.0  # 좋은 학습 진행
        elif improvement > 0:
            return 60.0  # 보통 학습 진행
        else:
            return 40.0  # 학습 진행 미흡

    def _calculate_error_recovery_score(self) -> float:
        """에러 복구 점수 계산"""
        if not self.metrics.error_recovery_time:
            return 100.0  # 에러가 없었음 = 최고점
            
        avg_recovery_time = sum(self.metrics.error_recovery_time) / len(self.metrics.error_recovery_time)
        
        if avg_recovery_time < 30:  # 30초 미만
            return 90.0
        elif avg_recovery_time < 60:  # 1분 미만
            return 75.0
        elif avg_recovery_time < 120:  # 2분 미만
            return 60.0
        else:
            return 40.0

    def _calculate_independence_score(self) -> float:
        """자립성 점수 계산"""
        if self.metrics.queries_per_session == 0:
            return 50.0
            
        help_ratio = self.metrics.help_requests / self.metrics.queries_per_session
        
        if help_ratio < 0.1:  # 10% 미만
            return 90.0
        elif help_ratio < 0.2:  # 20% 미만
            return 75.0
        elif help_ratio < 0.3:  # 30% 미만
            return 60.0
        else:
            return 40.0

    def _calculate_satisfaction_score(self) -> float:
        """만족도 점수 계산"""
        if not self.metrics.user_satisfaction_indicators:
            return 50.0
            
        positive_count = sum(1 for indicator in self.metrics.user_satisfaction_indicators 
                           if not indicator.startswith("negative_"))
        negative_count = sum(1 for indicator in self.metrics.user_satisfaction_indicators 
                           if indicator.startswith("negative_"))
        
        total_indicators = positive_count + negative_count
        if total_indicators == 0:
            return 50.0
            
        satisfaction_ratio = positive_count / total_indicators
        return satisfaction_ratio * 100

    def _calculate_efficiency_score(self) -> float:
        """효율성 점수 계산"""
        if self.metrics.session_duration == 0:
            return 50.0
            
        queries_per_minute = self.metrics.queries_per_session / (self.metrics.session_duration / 60)
        
        if queries_per_minute > 2:  # 분당 2개 이상
            return 90.0
        elif queries_per_minute > 1:  # 분당 1개 이상
            return 75.0
        elif queries_per_minute > 0.5:  # 분당 0.5개 이상
            return 60.0
        else:
            return 40.0

    def _score_to_grade(self, score: float) -> str:
        """점수를 등급으로 변환"""
        if score >= 90:
            return "A+ (탁월)"
        elif score >= 80:
            return "A (우수)" 
        elif score >= 70:
            return "B (양호)"
        elif score >= 60:
            return "C (보통)"
        else:
            return "D (개선 필요)"

    def _generate_recommendations(self, score: float) -> List[str]:
        """개선 권장사항 생성"""
        recommendations = []
        
        if score < 70:
            recommendations.append("사용자 인터페이스 개선이 필요합니다")
            
        if self.metrics.help_requests / max(1, self.metrics.queries_per_session) > 0.3:
            recommendations.append("더 직관적인 명령어 및 도움말 시스템이 필요합니다")
            
        if self.metrics.error_recovery_time and sum(self.metrics.error_recovery_time) / len(self.metrics.error_recovery_time) > 60:
            recommendations.append("에러 메시지와 해결 방법을 더 명확하게 제시해야 합니다")
            
        if len(self.metrics.query_complexity_scores) > 5:
            avg_complexity = sum(self.metrics.query_complexity_scores) / len(self.metrics.query_complexity_scores)
            if avg_complexity < 3:
                recommendations.append("더 고급 기능에 대한 안내가 필요합니다")
                
        if not recommendations:
            recommendations.append("전반적으로 우수한 사용자 경험을 제공하고 있습니다")
            
        return recommendations

    def generate_usability_report(self) -> str:
        """사용성 보고서 생성"""
        analysis = self.calculate_usability_score()
        
        report = f"""
🎯 K8s CLI 사용성 분석 보고서
================================

🏆 종합 평가: {analysis['grade']} ({analysis['overall_score']:.1f}점)

📊 세부 점수:
  학습 곡선: {analysis['detailed_scores']['learning_curve']:.1f}점
  에러 복구: {analysis['detailed_scores']['error_recovery']:.1f}점
  자립성: {analysis['detailed_scores']['independence']:.1f}점
  만족도: {analysis['detailed_scores']['satisfaction']:.1f}점
  효율성: {analysis['detailed_scores']['efficiency']:.1f}점

📈 사용 통계:
  세션 시간: {analysis['metrics']['session_duration_minutes']:.1f}분
  총 쿼리: {analysis['metrics']['queries_per_session']}개
  도움말 요청: {analysis['metrics']['help_requests']}개
  평균 쿼리 복잡도: {analysis['metrics']['average_query_complexity']:.1f}점
  평균 에러 복구 시간: {analysis['metrics']['error_recovery_average']:.1f}초

💡 개선 권장사항:
"""
        
        for i, recommendation in enumerate(analysis['recommendations'], 1):
            report += f"  {i}. {recommendation}\n"
            
        report += f"\n📅 분석 일시: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        
        return report


# 전역 분석기 인스턴스
usability_analyzer = UsabilityAnalyzer()
```

### 작업 2: ChatSession에 사용성 분석 통합

#### 파일 수정: `interfaces/cli/main.py`

```python
from interfaces.cli.usability_analyzer import usability_analyzer

class ChatSession:
    def __init__(self, timeout_minutes: int = 30) -> None:
        # 기존 코드...
        self.usability_tracking = True
        self.onboarding_shown = False
        
    async def process_user_input(self, user_input: str) -> str:
        """사용자 입력 처리 - 사용성 분석 통합"""
        
        # 첫 사용자를 위한 온보딩
        if not self.onboarding_shown and self.usability_tracking:
            self.onboarding_shown = True
            onboarding_message = self._show_onboarding()
            # 온보딩 메시지와 함께 실제 응답도 제공
            actual_response = await self._process_actual_input(user_input)
            return f"{onboarding_message}\n\n{actual_response}"
        
        return await self._process_actual_input(user_input)
    
    async def _process_actual_input(self, user_input: str) -> str:
        """실제 입력 처리 (기존 로직)"""
        
        # 사용성 특수 명령어
        if user_input.strip().lower() == "/usability":
            usability_analyzer.complete_session()
            return usability_analyzer.generate_usability_report()
            
        if user_input.strip().lower() == "/onboarding":
            return self._show_onboarding()
            
        if user_input.strip().lower() == "/learning-tips":
            return self._show_learning_tips()
        
        # 응답 시간 측정 시작
        start_time = time.time()
        
        try:
            # 기존 처리 로직...
            response, response_time, status = await self._measure_response_time_with_context(
                user_input, {**self.context, **self.conversation_context}
            )
            
            # 사용성 데이터 기록
            if self.usability_tracking:
                usability_analyzer.record_query(user_input, response, response_time)
            
            # 컨텍스트 업데이트
            self._update_conversation_context(user_input, response)
            
            return response
            
        except Exception as e:
            error_response = f"처리 중 오류가 발생했습니다: {str(e)}"
            
            # 에러도 사용성 데이터에 기록
            if self.usability_tracking:
                response_time = time.time() - start_time
                usability_analyzer.record_query(user_input, error_response, response_time)
            
            return error_response

    def _show_onboarding(self) -> str:
        """온보딩 메시지 표시"""
        from rich.panel import Panel
        
        panel_content = """[green]🎉 K8s Operations Assistant에 오신 것을 환영합니다![/green]

[blue]💡 시작하기 좋은 명령어들:[/blue]
  • "노드 목록을 보여주세요"
  • "네임스페이스를 알려주세요"  
  • "default의 Pod 상태는?"

[yellow]🔧 유용한 특수 명령어:[/yellow]
  • [code]/help[/code] - 도움말
  • [code]/stats[/code] - 세션 통계
  • [code]/test[/code] - 연결 테스트

[cyan]💬 자연어로 편하게 대화하세요![/cyan]
"쿠버네티스 클러스터 상태가 어때?" 같이 자연스럽게 질문해보세요.

[dim]이 메시지는 처음에만 표시됩니다. /onboarding 명령어로 다시 볼 수 있어요.[/dim]"""
        
        panel = Panel.fit(
            panel_content,
            title="🚀 시작하기",
            border_style="green"
        )
        return str(panel)

    def _show_learning_tips(self) -> str:
        """학습 팁 표시"""
        from rich.panel import Panel
        
        # 사용자의 현재 수준에 맞는 팁 제공
        current_analysis = usability_analyzer.calculate_usability_score()
        
        if 'metrics' in current_analysis:
            avg_complexity = current_analysis['metrics'].get('average_query_complexity', 0)
            
            if avg_complexity < 3:
                tips_level = "beginner"
            elif avg_complexity < 6:
                tips_level = "intermediate"
            else:
                tips_level = "advanced"
        else:
            tips_level = "beginner"
        
        tips = {
            "beginner": [
                "📚 기본부터: '노드 목록', 'Pod 상태', '네임스페이스' 같은 기본 명령어로 시작하세요",
                "🔍 단계별 접근: 전체 → 특정 네임스페이스 → 개별 리소스 순으로 범위를 좁혀가세요",
                "❓ 막히면 도움말: /help 명령어로 언제든 도움을 받을 수 있어요"
            ],
            "intermediate": [
                "🔧 조건 활용: '특정 네임스페이스의 실행 중인 Pod만' 같이 조건을 추가해보세요",
                "📊 리소스 분석: CPU, 메모리 사용량 같은 성능 지표도 물어보세요",
                "🔄 비교 분석: '이전과 비교해서' 같은 시간적 비교도 가능해요"
            ],
            "advanced": [
                "🚀 복합 쿼리: 여러 리소스를 함께 분석하고 최적화 제안을 받아보세요",
                "📈 트렌드 분석: 성능 변화, 리소스 사용 패턴 등을 분석해보세요",
                "🔬 문제 해결: 구체적인 이슈나 에러 상황을 설명하면 해결책을 제시해드려요"
            ]
        }
        
        panel_content = f"[blue]💡 현재 수준에 맞는 학습 팁 ({tips_level})[/blue]\n\n"
        for i, tip in enumerate(tips[tips_level], 1):
            panel_content += f"{tip}\n\n"
            
        panel_content += "[cyan]🎯 더 고급 기능을 원하시면 더 복잡한 질문을 시도해보세요![/cyan]"
        
        panel = Panel.fit(
            panel_content,
            title="학습 가이드",
            border_style="blue"
        )
        return str(panel)

    def cleanup(self) -> None:
        """세션 정리 - 사용성 분석 완료"""
        if self.usability_tracking:
            usability_analyzer.complete_session()
            
        # 기존 cleanup 로직...
        self.is_active = False
        self.message_history.clear()
        self.context.clear()

# start_interactive_chat 함수에 사용성 안내 추가
def start_interactive_chat() -> None:
    """대화형 채팅 모드 시작 - 사용성 개선 포함"""
    session = ChatSession()
    
    console.print(CHAT_MESSAGES["chat_start"])
    console.print("[dim]💡 새로운 기능: 자동 사용성 분석, 개인 맞춤 학습 팁 제공[/dim]")
    console.print("[dim]📊 세션 종료 후 /usability 명령어로 사용 패턴 분석을 확인할 수 있어요[/dim]")
    
    try:
        _run_chat_loop(session)
    except KeyboardInterrupt:
        console.print(session.handle_keyboard_interrupt())
    finally:
        # 세션 종료 시 간단한 피드백 제공
        if session.usability_tracking:
            analysis = usability_analyzer.calculate_usability_score()
            grade = analysis.get('grade', 'Unknown')
            console.print(f"\n📊 이번 세션 평가: {grade}")
            console.print("[dim]상세 분석은 다음에 /usability 명령어로 확인하세요[/dim]")
        
        session.cleanup()
```

---

## ✅ Phase 3 전체 성공 기준

### Phase 3.1 성공 기준
- [ ] **6가지 시나리오 모두 통과**: 정상 사용자 여정, 에러 처리, 권한, 성능, 복구, 동시 사용
- [ ] **자동화된 테스트 실행**: pytest 명령어로 모든 테스트 자동 실행 가능
- [ ] **테스트 보고서 생성**: JSON 형태의 상세 결과 보고서 자동 생성
- [ ] **시스템 상태 검증**: MCP 서버, K8s 클러스터, kubectl 연결 상태 자동 확인

### Phase 3.2 성공 기준
- [ ] **응답 시간 목표 달성**: 평균 응답 시간 < 3초, 95% < 5초
- [ ] **메모리 사용량 최적화**: 피크 메모리 < 500MB, 메모리 누수 없음
- [ ] **동시 요청 처리**: 5개 동시 요청 안정적 처리
- [ ] **성능 등급**: A등급 이상 (80점 이상) 달성

### Phase 3.3 성공 기준
- [ ] **사용성 점수**: 전체 70점 이상 (B등급 이상)
- [ ] **학습 곡선**: 복잡도 점진적 증가 패턴 확인
- [ ] **에러 복구**: 평균 에러 복구 시간 < 1분
- [ ] **사용자 자립성**: 도움말 요청 비율 < 20%

---

## 🚀 통합 실행 스크립트

#### 신규 파일 생성: `scripts/run_phase3_validation.py`

```python
"""Phase 3 전체 검증 실행 스크립트"""

import asyncio
import sys
from datetime import datetime

async def main():
    print("🚀 Phase 3 전체 검증 시작")
    print("=" * 50)
    
    # Phase 3.1: E2E 테스트
    print("\n📋 Phase 3.1: E2E 테스트 실행 중...")
    from tests.integration.test_cli_e2e import E2ETestRunner
    e2e_runner = E2ETestRunner()
    e2e_results = await e2e_runner.run_all_scenarios()
    
    print(f"E2E 테스트 결과: {e2e_results['passed']}/{e2e_results['total_scenarios']} 통과")
    
    # Phase 3.2: 성능 검증
    print("\n⚡ Phase 3.2: 성능 벤치마크 실행 중...")
    from interfaces.cli.performance_monitor import performance_monitor
    from interfaces.cli.main import K8sOpsCLI
    
    cli = K8sOpsCLI()
    perf_results = await performance_monitor.run_performance_benchmark(cli)
    
    avg_time = perf_results['response_time']['average']
    grade = perf_results['performance_grade']
    print(f"성능 테스트 결과: {grade}, 평균 응답시간 {avg_time:.3f}초")
    
    # Phase 3.3: 사용성 분석
    print("\n🎯 Phase 3.3: 사용성 분석...")
    from interfaces.cli.usability_analyzer import usability_analyzer
    
    # 가상의 사용성 데이터로 테스트 (실제로는 실제 사용 데이터 필요)
    usability_score = usability_analyzer.calculate_usability_score()
    
    # 전체 결과 종합
    print("\n" + "=" * 50)
    print("📊 Phase 3 전체 결과")
    print("=" * 50)
    
    results = {
        "e2e_tests": e2e_results['failed'] == 0,
        "performance": avg_time < 3.0 and "A" in grade,
        "usability": usability_score.get('overall_score', 0) >= 70
    }
    
    all_passed = all(results.values())
    
    for phase, passed in results.items():
        status = "✅ 통과" if passed else "❌ 실패"
        print(f"{phase}: {status}")
    
    print(f"\n🏆 전체 결과: {'✅ 모든 검증 통과' if all_passed else '❌ 일부 검증 실패'}")
    
    # 최종 보고서 생성
    final_report = {
        "validation_date": datetime.now().isoformat(),
        "phase3_results": {
            "e2e_tests": e2e_results,
            "performance": perf_results,
            "usability": usability_score
        },
        "overall_status": "PASSED" if all_passed else "FAILED"
    }
    
    import json
    with open("phase3_validation_report.json", "w", encoding="utf-8") as f:
        json.dump(final_report, f, indent=2, ensure_ascii=False)
    
    print(f"\n📄 최종 보고서 저장: phase3_validation_report.json")
    
    if not all_passed:
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
```

---

## 🔧 실행 방법

### Phase 3 전체 검증 실행

```bash
# 1. 환경 준비
uv sync
source .venv/bin/activate

# 2. K8s 환경 확인
kubectl get nodes
docker ps | grep kubernetes-mcp-server

# 3. Phase 3 전체 검증 실행
uv run python scripts/run_phase3_validation.py

# 4. 개별 Phase 실행 (옵션)
# Phase 3.1만
uv run pytest tests/integration/test_cli_e2e.py -v

# Phase 3.2만  
uv run python -c "
from interfaces.cli.performance_monitor import performance_monitor
from interfaces.cli.main import K8sOpsCLI
import asyncio

async def run():
    cli = K8sOpsCLI()
    result = await performance_monitor.run_performance_benchmark(cli)
    print(performance_monitor.generate_performance_report())
    
asyncio.run(run())
"

# Phase 3.3은 실제 사용자 세션 후 확인
uv run k8s-ops chat
# 사용 후 /usability 명령어로 분석 확인
```

---

## 📊 완료 후 다음 단계

Phase 3 완료 후:
- **사용자 배포 준비**: USER_INSTALLATION_GUIDE.md 및 TEST_SCENARIOS_AND_DEMOS.md 활용
- **피드백 수집**: GitHub Issues/Discussions를 통한 실제 사용자 피드백 수집
- **지속적 개선**: 수집된 피드백을 바탕으로 성능 및 사용성 개선

**예상 결과물**:
- 완전히 동작하는 CLI ↔ Agent ↔ MCP 시스템
- 종합적인 테스트 보고서 및 성능 분석 자료
- 사용자 친화적인 에러 처리 및 도움말 시스템
- 실제 사용자 전달 준비 완료

---

## 📝 작업 완료 체크리스트

### Phase 3.1 체크리스트
- [ ] `tests/integration/test_cli_e2e.py` 구현 (6가지 시나리오)
- [ ] `scripts/run_e2e_tests.py` 실행 스크립트 구현
- [ ] 모든 시나리오 테스트 통과 확인
- [ ] 자동화된 보고서 생성 기능 구현

### Phase 3.2 체크리스트
- [ ] `interfaces/cli/performance_monitor.py` 구현
- [ ] CLI에 성능 모니터링 통합 (`/perf`, `/benchmark` 명령어)
- [ ] 응답 시간 < 3초 목표 달성
- [ ] 메모리 사용량 < 500MB 유지
- [ ] A등급 성능 등급 달성

### Phase 3.3 체크리스트
- [ ] `interfaces/cli/usability_analyzer.py` 구현
- [ ] ChatSession에 사용성 분석 통합
- [ ] 온보딩 및 학습 팁 시스템 구현
- [ ] 사용성 점수 70점 이상 달성
- [ ] 개인 맞춤형 학습 가이드 제공

### 통합 검증 체크리스트
- [ ] `scripts/run_phase3_validation.py` 전체 검증 스크립트
- [ ] Phase 1.3 + Phase 2.x + Phase 3.x 전체 연동 확인
- [ ] 최종 보고서 자동 생성
- [ ] 사용자 전달 준비 완료

**완료 예상일**: 이 계획서 기준 2-3일 내 완료 가능

---

## 🎉 최종 성공 메트릭

Phase 3 완료 시 달성되는 전체 시스템 목표:

- **기능적 완성도**: CLI → Agent → MCP → K8s 전체 플로우 100% 동작
- **성능 목표**: 평균 응답 시간 < 3초, 메모리 < 500MB
- **안정성**: 에러 처리 100% 커버리지, Graceful Degradation 완성
- **사용자 경험**: 직관적 인터페이스, 학습 곡선 최소화
- **품질 보증**: 자동화된 테스트, 성능 모니터링, 사용성 분석

**최종 결과**: 실제 사용자에게 전달 가능한 완성된 K8s Intelligent Operations CLI 시스템