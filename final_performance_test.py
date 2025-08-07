#!/usr/bin/env python3
"""최종 성능 벤치마크 테스트

API 응답시간, 동시 요청 처리, 메모리 사용량 등을 측정하여
프로덕션 배포 준비 상태를 최종 확인합니다.
"""

import asyncio
import time
import statistics
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Any
import psutil
import os

from fastapi.testclient import TestClient


def measure_system_resources():
    """시스템 리소스 사용량 측정"""
    return {
        "cpu_percent": psutil.cpu_percent(interval=1),
        "memory_percent": psutil.virtual_memory().percent,
        "disk_percent": psutil.disk_usage('/').percent,
        "process_memory": psutil.Process(os.getpid()).memory_info().rss / 1024 / 1024  # MB
    }


def run_performance_benchmark():
    """종합 성능 벤치마크 실행"""
    print("🚀 K8s API 최종 성능 벤치마크 시작")
    print("=" * 60)
    
    try:
        from interfaces.api.main import app
        client = TestClient(app)
        
        # 기본 시스템 리소스 측정
        print("\n📊 시스템 리소스 초기 상태")
        print("-" * 40)
        initial_resources = measure_system_resources()
        print(f"CPU 사용률: {initial_resources['cpu_percent']:.1f}%")
        print(f"메모리 사용률: {initial_resources['memory_percent']:.1f}%") 
        print(f"프로세스 메모리: {initial_resources['process_memory']:.1f}MB")
        
        results = {}
        
        # 1. 기본 API 응답시간 벤치마크
        print(f"\n⚡ 1. 기본 API 응답시간 측정 (n=20)")
        print("-" * 40)
        
        endpoints = [
            ("/api/health", "헬스체크"),
            ("/api/info", "API 정보"),
            ("/", "루트 페이지")
        ]
        
        for endpoint, name in endpoints:
            response_times = []
            
            for _ in range(20):
                start_time = time.time()
                response = client.get(endpoint)
                duration = time.time() - start_time
                response_times.append(duration)
                
                if response.status_code != 200:
                    print(f"⚠️ {name}: HTTP {response.status_code}")
            
            avg_time = statistics.mean(response_times)
            median_time = statistics.median(response_times)
            p95_time = statistics.quantiles(response_times, n=20)[18] if len(response_times) >= 20 else max(response_times)
            
            print(f"✅ {name}:")
            print(f"   평균: {avg_time:.3f}s | 중간값: {median_time:.3f}s | P95: {p95_time:.3f}s")
            
            results[endpoint] = {
                "avg": avg_time,
                "median": median_time, 
                "p95": p95_time,
                "samples": len(response_times)
            }
        
        # 2. 동시 요청 처리 테스트
        print(f"\n🔄 2. 동시 요청 처리 테스트 (n=10)")
        print("-" * 40)
        
        def make_concurrent_request(request_id):
            start_time = time.time()
            try:
                response = client.get("/api/health")
                duration = time.time() - start_time
                return {
                    "id": request_id,
                    "success": response.status_code == 200,
                    "duration": duration,
                    "status_code": response.status_code
                }
            except Exception as e:
                return {
                    "id": request_id,
                    "success": False,
                    "duration": time.time() - start_time,
                    "error": str(e)
                }
        
        concurrent_start = time.time()
        
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(make_concurrent_request, i) for i in range(10)]
            concurrent_results = [f.result() for f in as_completed(futures)]
        
        concurrent_duration = time.time() - concurrent_start
        successful_requests = sum(1 for r in concurrent_results if r["success"])
        success_rate = (successful_requests / len(concurrent_results)) * 100
        avg_concurrent_time = statistics.mean([r["duration"] for r in concurrent_results])
        
        print(f"✅ 동시 요청 결과:")
        print(f"   성공률: {success_rate:.1f}% ({successful_requests}/{len(concurrent_results)})")
        print(f"   전체 시간: {concurrent_duration:.3f}s")
        print(f"   평균 응답시간: {avg_concurrent_time:.3f}s")
        
        results["concurrent"] = {
            "success_rate": success_rate,
            "total_duration": concurrent_duration,
            "avg_response_time": avg_concurrent_time,
            "successful_requests": successful_requests
        }
        
        # 3. 쿼리 API 성능 테스트  
        print(f"\n🔍 3. 쿼리 API 성능 측정 (n=3)")
        print("-" * 40)
        
        query_tests = [
            {"query": "간단한 상태 확인", "timeout": 30},
            {"query": "클러스터 리소스 조회", "timeout": 30},
            {"query": "빠른 진단", "timeout": 30}
        ]
        
        query_times = []
        
        for i, test in enumerate(query_tests, 1):
            start_time = time.time()
            try:
                response = client.post("/api/query", json={
                    "query": test["query"],
                    "execute": False,
                    "timeout": test["timeout"]
                })
                duration = time.time() - start_time
                query_times.append(duration)
                
                status = "✅ 성공" if response.status_code == 200 else "⚠️ 처리중"
                print(f"{status} 쿼리 {i}: {duration:.2f}s (HTTP {response.status_code})")
                
                if response.status_code == 200:
                    data = response.json()
                    print(f"   🤖 에이전트: {data.get('agent_name')}")
                    print(f"   📊 상태: {data.get('status')}")
                
            except Exception as e:
                print(f"❌ 쿼리 {i} 실패: {str(e)}")
                
        if query_times:
            avg_query_time = statistics.mean(query_times)
            print(f"\n📈 쿼리 평균 응답시간: {avg_query_time:.2f}s")
            results["query"] = {"avg_time": avg_query_time, "samples": len(query_times)}
        
        # 4. 최종 시스템 리소스 측정
        print(f"\n📊 시스템 리소스 최종 상태")
        print("-" * 40)
        
        final_resources = measure_system_resources()
        print(f"CPU 사용률: {final_resources['cpu_percent']:.1f}%")
        print(f"메모리 사용률: {final_resources['memory_percent']:.1f}%")
        print(f"프로세스 메모리: {final_resources['process_memory']:.1f}MB")
        
        memory_delta = final_resources['process_memory'] - initial_resources['process_memory']
        print(f"메모리 증가: {memory_delta:+.1f}MB")
        
        results["resources"] = {
            "initial": initial_resources,
            "final": final_resources,
            "memory_delta": memory_delta
        }
        
        # 5. 종합 평가
        print(f"\n🎯 종합 성능 평가")
        print("=" * 60)
        
        # SLA 기준 평가
        basic_api_sla = all(results[ep]["avg"] < 1.0 for ep in ["/api/health", "/api/info"])
        concurrent_sla = results["concurrent"]["success_rate"] >= 95.0
        memory_sla = final_resources["memory_percent"] < 90.0
        
        print(f"{'✅' if basic_api_sla else '❌'} 기본 API SLA: {'통과' if basic_api_sla else '미달'} (평균 <1초)")
        print(f"{'✅' if concurrent_sla else '❌'} 동시 처리 SLA: {'통과' if concurrent_sla else '미달'} (성공률 ≥95%)")
        print(f"{'✅' if memory_sla else '❌'} 메모리 SLA: {'통과' if memory_sla else '미달'} (사용률 <90%)")
        
        overall_sla = basic_api_sla and concurrent_sla and memory_sla
        print(f"\n🏆 전체 SLA 평가: {'✅ PASS' if overall_sla else '❌ FAIL'}")
        
        # 권장사항
        print(f"\n💡 성능 최적화 권장사항")
        print("-" * 40)
        
        recommendations = []
        
        if not basic_api_sla:
            recommendations.append("기본 API 응답시간 최적화 필요")
            
        if not concurrent_sla:
            recommendations.append("동시 요청 처리 성능 개선 필요")
            
        if not memory_sla:
            recommendations.append("메모리 사용량 최적화 필요")
            
        if final_resources["memory_percent"] > 80:
            recommendations.append("메모리 사용률이 높음 - 가비지 컬렉션 튜닝 권장")
            
        if memory_delta > 50:
            recommendations.append("메모리 누수 가능성 확인 필요")
            
        if not recommendations:
            recommendations.append("✅ 모든 성능 지표가 양호합니다!")
        
        for rec in recommendations:
            print(f"  • {rec}")
        
        # 프로덕션 준비도 평가
        print(f"\n🚀 프로덕션 배포 준비도")
        print("-" * 40)
        
        readiness_score = 0
        total_criteria = 5
        
        if basic_api_sla:
            readiness_score += 1
            print("✅ 기본 API 성능: 준비됨")
        else:
            print("❌ 기본 API 성능: 최적화 필요")
            
        if concurrent_sla:
            readiness_score += 1
            print("✅ 동시 처리 성능: 준비됨")
        else:
            print("❌ 동시 처리 성능: 개선 필요")
            
        if results.get("query", {}).get("avg_time", 999) < 60:
            readiness_score += 1
            print("✅ 쿼리 처리 성능: 준비됨")
        else:
            print("⚠️ 쿼리 처리 성능: 최적화 권장")
            
        if memory_sla:
            readiness_score += 1
            print("✅ 메모리 관리: 준비됨")
        else:
            print("❌ 메모리 관리: 최적화 필요")
            
        if memory_delta < 20:
            readiness_score += 1
            print("✅ 메모리 안정성: 준비됨")
        else:
            print("⚠️ 메모리 안정성: 모니터링 필요")
        
        readiness_percentage = (readiness_score / total_criteria) * 100
        
        print(f"\n📊 전체 준비도: {readiness_percentage:.0f}% ({readiness_score}/{total_criteria})")
        
        if readiness_percentage >= 80:
            print("🚀 프로덕션 배포 권장: 준비 완료!")
        elif readiness_percentage >= 60:
            print("⚠️ 프로덕션 배포 주의: 일부 최적화 후 배포")
        else:
            print("❌ 프로덕션 배포 지연: 성능 개선 후 재평가")
        
        return {
            "overall_sla_pass": overall_sla,
            "readiness_score": readiness_score,
            "readiness_percentage": readiness_percentage,
            "results": results
        }
        
    except Exception as e:
        print(f"\n💥 성능 테스트 실행 오류: {e}")
        return {"success": False, "error": str(e)}


if __name__ == "__main__":
    benchmark_results = run_performance_benchmark()
    
    # 종료 코드 결정
    if benchmark_results.get("overall_sla_pass", False):
        exit(0)  # 성공
    else:
        exit(1)  # 개선 필요