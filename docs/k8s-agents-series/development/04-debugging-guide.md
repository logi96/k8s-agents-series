# K8s 지능형 운영 시스템 - 디버깅 가이드

> **K8s 지능형 운영 시스템** - 체계적인 문제 해결 및 디버깅 전략  
> 일반적인 문제부터 복잡한 시스템 이슈까지 완전한 문제 해결 가이드

## 📖 문서 네비게이션

- [환경 설정](01-environment-setup.md)
- [테스트 전략](02-testing-strategy.md)
- [배포 가이드](03-deployment-guide.md)
- **[디버깅 가이드](04-debugging-guide.md)** ← 현재 문서

---

## 1. 디버깅 전략 개요

### 1.1 문제 분류 체계

```yaml
문제 유형별 분류:

🔴 Critical (시스템 전체 장애):
  - MasterOrchestrator 완전 실패
  - 모든 MCP 서버 연결 불가
  - 클러스터 접근 권한 손실
  - 메모리/CPU 리소스 고갈

🟡 High (기능 제한):
  - 특정 Agent 실패
  - 일부 MCP 서버 장애
  - 성능 저하 (응답시간 >10초)
  - 한국어/영어 처리 오류

🟢 Medium (부분적 영향):
  - 간헐적 타임아웃
  - 캐시 미스히트
  - 로그 레벨 문제
  - UI/UX 이슈

🔵 Low (사용성 개선):
  - 응답 품질 향상 요청
  - 새로운 기능 요청
  - 성능 최적화 제안
```

### 1.2 디버깅 도구 체계

```yaml
디버깅 도구 스택:

로그 분석:
  - structlog: 구조화된 로깅
  - kubectl logs: Pod 로그 조회
  - stern: 멀티 Pod 로그 스트리밍
  - jq: JSON 로그 파싱

메트릭 모니터링:
  - Prometheus: 시스템 메트릭
  - Grafana: 시각화 대시보드
  - kubectl top: 리소스 사용량
  - htop/btop: 시스템 리소스

네트워크 디버깅:
  - kubectl port-forward: 로컬 접근
  - curl/httpie: API 테스트
  - netstat/ss: 네트워크 연결 확인
  - tcpdump: 패킷 캡처

애플리케이션 디버깅:
  - Python debugger (pdb/ipdb)
  - pytest: 단위 테스트
  - locust: 부하 테스트
  - memory_profiler: 메모리 프로파일링
```

---

## 2. 일반적인 문제 및 해결법

### 2.1 시작 및 연결 문제

#### MasterOrchestrator 시작 실패

```bash
# 문제 증상
Error: MasterOrchestrator failed to initialize
ImportError: No module named 'agents.master.orchestrator'

# 1. 모듈 경로 확인
export PYTHONPATH=$(pwd)
python -c "import sys; print('\n'.join(sys.path))"

# 2. 의존성 확인
uv run python -c "
try:
    from agents.master.orchestrator import MasterOrchestrator
    print('✅ MasterOrchestrator import successful')
except ImportError as e:
    print(f'❌ Import failed: {e}')
"

# 3. 설정 파일 확인
uv run python -c "
from shared.config import settings
print(f'Environment: {settings.env}')
print(f'Log Level: {settings.log_level}')
print(f'LLM Provider: {settings.llm_provider}')
"

# 해결 방법
# A. 환경 변수 재설정
export PYTHONPATH=$(pwd)
source .env

# B. 의존성 재설치
uv sync --dev

# C. 모듈 구조 검증
find . -name "*.py" -path "*/agents/master/*" | head -5
```

#### MCP 서버 연결 실패

```bash
# 문제 증상
ERROR: Failed to connect to MCP server kom-mcp-service:50051
ConnectionRefusedError: [Errno 111] Connection refused

# 디버깅 단계
# 1. MCP 서버 상태 확인
kubectl get pods -l app=kom-mcp -n k8s-ops-dev
kubectl logs -f deployment/kom-mcp -n k8s-ops-dev

# 2. 네트워크 연결 테스트
kubectl port-forward svc/kom-mcp-service 50051:50051 -n k8s-ops-dev &
nc -zv localhost 50051

# 3. 서비스 엔드포인트 확인
kubectl get endpoints kom-mcp-service -n k8s-ops-dev

# 4. DNS 해결 확인
kubectl run debug-pod --image=busybox --rm -it --restart=Never -- \
  nslookup kom-mcp-service.k8s-ops-dev.svc.cluster.local

# 해결 방법
# A. 개발 환경에서 Mock MCP 서버 시작
python scripts/mock_mcp_servers.py &

# B. MCP 서버 재배포
kubectl rollout restart deployment/kom-mcp -n k8s-ops-dev

# C. 서비스 재생성
kubectl delete svc kom-mcp-service -n k8s-ops-dev
kubectl apply -f deploy/kustomize/base/service.yaml
```

### 2.2 성능 관련 문제

#### 응답 시간 지연 (>10초)

```python
# 성능 프로파일링 코드
import cProfile
import pstats
from io import StringIO
from agents.master.orchestrator import MasterOrchestrator

async def profile_query_performance():
    """쿼리 성능 프로파일링"""
    
    orchestrator = MasterOrchestrator()
    
    # 프로파일러 시작
    profiler = cProfile.Profile()
    profiler.enable()
    
    try:
        # 테스트 쿼리 실행
        result = await orchestrator.process("프로덕션 환경 성능 분석해줘")
        
        profiler.disable()
        
        # 결과 분석
        s = StringIO()
        ps = pstats.Stats(profiler, stream=s)
        ps.sort_stats('cumulative')
        ps.print_stats(20)  # 상위 20개 함수
        
        print("Performance Profile:")
        print(s.getvalue())
        
        return result
        
    except Exception as e:
        profiler.disable()
        print(f"Profiling failed: {e}")
        raise

# 실행
import asyncio
asyncio.run(profile_query_performance())
```

```bash
# 시스템 리소스 모니터링
# 1. 메모리 사용량 확인
kubectl top pods -n k8s-ops-dev --sort-by=memory

# 2. CPU 사용률 확인
kubectl top pods -n k8s-ops-dev --sort-by=cpu

# 3. 상세 리소스 분석
kubectl describe pod <pod-name> -n k8s-ops-dev

# 4. 컨테이너 내부 프로세스 확인
kubectl exec -it <pod-name> -n k8s-ops-dev -- ps aux

# 해결 방법
# A. 리소스 제한 증가
# deploy/kustomize/overlays/dev/patches/resources-dev.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: k8s-ops-master
spec:
  template:
    spec:
      containers:
      - name: master
        resources:
          requests:
            memory: "1Gi"
            cpu: "1000m"
          limits:
            memory: "2Gi"
            cpu: "2000m"

# B. HPA 설정 (자동 스케일링)
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: k8s-ops-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: k8s-ops-master
  minReplicas: 1
  maxReplicas: 5
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

#### 메모리 누수 감지 및 해결

```python
# memory_debugging.py
import gc
import tracemalloc
import asyncio
from agents.master.orchestrator import MasterOrchestrator

class MemoryDebugger:
    """메모리 누수 디버깅 도구"""
    
    def __init__(self):
        self.snapshots = []
        
    async def trace_memory_usage(self, iterations=100):
        """메모리 사용량 추적"""
        
        # tracemalloc 시작
        tracemalloc.start()
        
        orchestrator = MasterOrchestrator()
        
        for i in range(iterations):
            # 쿼리 실행
            await orchestrator.process(f"테스트 쿼리 {i}")
            
            # 10회마다 스냅샷 저장
            if i % 10 == 0:
                snapshot = tracemalloc.take_snapshot()
                self.snapshots.append(snapshot)
                
                # 가비지 컬렉션 강제 실행
                gc.collect()
                
                print(f"Iteration {i}: Memory snapshot taken")
        
        # 메모리 증가 분석
        self.analyze_memory_growth()
    
    def analyze_memory_growth(self):
        """메모리 증가 패턴 분석"""
        
        if len(self.snapshots) < 2:
            print("Not enough snapshots for analysis")
            return
        
        # 첫 번째와 마지막 스냅샷 비교
        first = self.snapshots[0]
        last = self.snapshots[-1]
        
        top_stats = last.compare_to(first, 'lineno')
        
        print("Top 10 memory growth:")
        for index, stat in enumerate(top_stats[:10], 1):
            print(f"{index}. {stat}")
        
        # 전체 메모리 사용량 추이
        print("\nMemory usage trend:")
        for i, snapshot in enumerate(self.snapshots):
            current, peak = tracemalloc.get_traced_memory()
            print(f"Snapshot {i}: {current / 1024 / 1024:.1f} MB")

# 사용법
debugger = MemoryDebugger()
asyncio.run(debugger.trace_memory_usage(50))
```

### 2.3 에이전트 특정 문제

#### OpsAgent 실패

```python
# ops_agent_debug.py
import asyncio
from unittest.mock import Mock, AsyncMock
from agents.ops_agent.agent import OpsAgent

async def debug_ops_agent():
    """OpsAgent 디버깅"""
    
    # Mock MCP 클라이언트 생성
    mock_clients = {
        "kom": Mock(),
        "prometheus": Mock(),
        "fluentbit": Mock(),
        "kubernetes": Mock()
    }
    
    # 각 클라이언트의 call_tool 메소드 Mock 설정
    for client_name, client in mock_clients.items():
        client.call_tool = AsyncMock()
    
    # 테스트 데이터 설정
    mock_clients["kom"].call_tool.return_value = {
        "status": "success",
        "data": [
            {
                "pod_name": "test-pod",
                "cpu_usage_percent": 75,
                "memory_usage_percent": 60,
                "status": "Running"
            }
        ]
    }
    
    try:
        agent = OpsAgent(mock_clients)
        result = await agent.analyze_resource_usage("default")
        
        print("✅ OpsAgent test successful:")
        print(f"   Status: {result['status']}")
        print(f"   Data count: {len(result.get('data', []))}")
        
    except Exception as e:
        print(f"❌ OpsAgent test failed: {e}")
        import traceback
        traceback.print_exc()

# 실행
asyncio.run(debug_ops_agent())
```

#### SecurityAgent 스캔 실패

```bash
# Kubescape MCP 서버 디버깅
# 1. Kubescape 설치 확인
kubectl exec -it <ops-pod> -- kubescape version

# 2. 이미지 스캔 수동 테스트
kubectl exec -it <ops-pod> -- kubescape scan nginx:latest --format json

# 3. Kubescape MCP 서버 로그 확인
kubectl logs -f deployment/kubescape-mcp -n k8s-ops-dev

# 4. 네트워크 연결 테스트
kubectl exec -it <ops-pod> -- curl -v kubescape-mcp-service:50054/health

# 문제 해결
# A. Kubescape DB 업데이트
kubectl exec -it <kubescape-pod> -- kubescape download-db

# B. Kubescape MCP 서버 재시작
kubectl rollout restart deployment/kubescape-mcp -n k8s-ops-dev
```

---

## 3. 복잡한 시스템 문제 해결

### 3.1 멀티 에이전트 협력 문제

#### 에이전트 간 통신 실패

```python
# agent_communication_debug.py
import asyncio
import json
from agents.master.orchestrator import MasterOrchestrator

class AgentCommunicationDebugger:
    """에이전트 간 통신 디버깅"""
    
    def __init__(self):
        self.orchestrator = MasterOrchestrator()
        self.communication_log = []
    
    async def debug_multi_agent_query(self, user_query: str):
        """멀티 에이전트 쿼리 디버깅"""
        
        print(f"🔍 Debugging query: {user_query}")
        
        try:
            # 1. 태스크 분류 디버깅
            tasks = await self.orchestrator.classify_task(user_query)
            self.log_step("Task Classification", {
                "query": user_query,
                "classified_tasks": [task.value for task in tasks]
            })
            
            # 2. 에이전트 라우팅 디버깅
            results = await self.orchestrator.route_to_agent(tasks, user_query)
            self.log_step("Agent Routing", {
                "task_count": len(tasks),
                "result_count": len(results),
                "results": results
            })
            
            # 3. 결과 합성 디버깅
            final_result = self.orchestrator.synthesize_results(results)
            self.log_step("Result Synthesis", {
                "final_status": final_result.get("status"),
                "summary_count": len(final_result.get("summary", [])),
                "recommendation_count": len(final_result.get("recommendations", []))
            })
            
            return final_result
            
        except Exception as e:
            self.log_step("Error", {
                "error_type": type(e).__name__,
                "error_message": str(e)
            })
            raise
    
    def log_step(self, step_name: str, data: dict):
        """디버깅 스텝 로깅"""
        log_entry = {
            "step": step_name,
            "timestamp": asyncio.get_event_loop().time(),
            "data": data
        }
        self.communication_log.append(log_entry)
        print(f"📝 {step_name}: {json.dumps(data, indent=2, ensure_ascii=False)}")
    
    def export_debug_log(self, filename: str):
        """디버그 로그 내보내기"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.communication_log, f, indent=2, ensure_ascii=False)
        print(f"💾 Debug log exported to {filename}")

# 사용법
async def run_debug():
    debugger = AgentCommunicationDebugger()
    
    test_queries = [
        "성능과 보안을 모두 확인해줘",
        "높은 CPU 사용률과 메모리 누수 문제를 해결해줘",
        "비용 최적화와 배포 안정성을 향상시켜줘"
    ]
    
    for query in test_queries:
        try:
            result = await debugger.debug_multi_agent_query(query)
            print(f"✅ Query completed: {query}")
        except Exception as e:
            print(f"❌ Query failed: {query} - {e}")
        
        print("-" * 80)
    
    debugger.export_debug_log("debug_log.json")

asyncio.run(run_debug())
```

### 3.2 대규모 부하 상황 디버깅

#### 동시성 문제 디버깅

```python
# concurrency_debug.py
import asyncio
import time
import aiohttp
from concurrent.futures import ThreadPoolExecutor
from agents.master.orchestrator import MasterOrchestrator

class ConcurrencyDebugger:
    """동시성 문제 디버깅 도구"""
    
    def __init__(self):
        self.orchestrator = MasterOrchestrator()
        self.results = []
        self.errors = []
    
    async def simulate_concurrent_load(self, concurrent_users=50, queries_per_user=10):
        """동시 부하 시뮬레이션"""
        
        print(f"🚀 Starting load test: {concurrent_users} users, {queries_per_user} queries each")
        
        queries = [
            "CPU 사용률이 높은 Pod을 찾아줘",
            "메모리 부족 현상을 분석해줘",
            "네트워크 지연 문제를 확인해줘",
            "디스크 I/O 병목을 해결해줘",
            "보안 취약점을 스캔해줘"
        ]
        
        tasks = []
        start_time = time.time()
        
        # 동시 사용자 시뮬레이션
        for user_id in range(concurrent_users):
            task = self.simulate_user_session(user_id, queries, queries_per_user)
            tasks.append(task)
        
        # 모든 태스크 실행
        await asyncio.gather(*tasks, return_exceptions=True)
        
        total_time = time.time() - start_time
        
        # 결과 분석
        self.analyze_load_test_results(total_time, concurrent_users, queries_per_user)
    
    async def simulate_user_session(self, user_id: int, queries: list, query_count: int):
        """개별 사용자 세션 시뮬레이션"""
        
        user_results = []
        user_errors = []
        
        for i in range(query_count):
            query = queries[i % len(queries)]
            
            try:
                start_time = time.time()
                result = await self.orchestrator.process(f"[User{user_id}] {query}")
                response_time = time.time() - start_time
                
                user_results.append({
                    "user_id": user_id,
                    "query_id": i,
                    "query": query,
                    "response_time": response_time,
                    "status": "success"
                })
                
            except Exception as e:
                user_errors.append({
                    "user_id": user_id,
                    "query_id": i,
                    "query": query,
                    "error": str(e),
                    "status": "error"
                })
        
        self.results.extend(user_results)
        self.errors.extend(user_errors)
    
    def analyze_load_test_results(self, total_time: float, users: int, queries_per_user: int):
        """부하 테스트 결과 분석"""
        
        total_queries = users * queries_per_user
        successful_queries = len(self.results)
        failed_queries = len(self.errors)
        
        if successful_queries > 0:
            response_times = [r["response_time"] for r in self.results]
            avg_response_time = sum(response_times) / len(response_times)
            max_response_time = max(response_times)
            min_response_time = min(response_times)
        else:
            avg_response_time = max_response_time = min_response_time = 0
        
        success_rate = (successful_queries / total_queries) * 100
        queries_per_second = total_queries / total_time
        
        print("\n📊 Load Test Results:")
        print(f"{'='*50}")
        print(f"Total Time: {total_time:.2f}s")
        print(f"Total Queries: {total_queries}")
        print(f"Successful: {successful_queries}")
        print(f"Failed: {failed_queries}")
        print(f"Success Rate: {success_rate:.1f}%")
        print(f"Queries/Second: {queries_per_second:.2f}")
        print(f"Avg Response Time: {avg_response_time:.3f}s")
        print(f"Min Response Time: {min_response_time:.3f}s")
        print(f"Max Response Time: {max_response_time:.3f}s")
        
        # 에러 분석
        if self.errors:
            print(f"\n❌ Error Analysis:")
            error_types = {}
            for error in self.errors:
                error_type = error["error"].split(":")[0]
                error_types[error_type] = error_types.get(error_type, 0) + 1
            
            for error_type, count in error_types.items():
                print(f"  {error_type}: {count}")
        
        # 성능 경고
        if avg_response_time > 5.0:
            print(f"⚠️  WARNING: Average response time ({avg_response_time:.2f}s) exceeds 5s threshold")
        
        if success_rate < 95.0:
            print(f"⚠️  WARNING: Success rate ({success_rate:.1f}%) below 95% threshold")

# 실행
async def run_load_test():
    debugger = ConcurrencyDebugger()
    await debugger.simulate_concurrent_load(concurrent_users=20, queries_per_user=5)

asyncio.run(run_load_test())
```

---

## 4. 로그 분석 및 모니터링

### 4.1 구조화된 로그 분석

```bash
# 로그 분석 스크립트
#!/bin/bash
# scripts/analyze-logs.sh

NAMESPACE=${1:-k8s-ops-dev}
POD_SELECTOR=${2:-app=k8s-ops}
TIME_RANGE=${3:-1h}

echo "📋 Analyzing logs for $POD_SELECTOR in $NAMESPACE (last $TIME_RANGE)"
echo "=============================================================="

# 1. 에러 로그 추출
echo "🔴 Error Logs:"
kubectl logs -l $POD_SELECTOR -n $NAMESPACE --since=$TIME_RANGE | \
  jq -r 'select(.level == "error") | "\(.timestamp) [\(.logger_name)] \(.message)"' | \
  head -20

echo -e "\n🟡 Warning Logs:"
kubectl logs -l $POD_SELECTOR -n $NAMESPACE --since=$TIME_RANGE | \
  jq -r 'select(.level == "warning") | "\(.timestamp) [\(.logger_name)] \(.message)"' | \
  head -20

# 2. 성능 관련 로그
echo -e "\n⏱️  Performance Logs (>5s response time):"
kubectl logs -l $POD_SELECTOR -n $NAMESPACE --since=$TIME_RANGE | \
  jq -r 'select(.execution_time and (.execution_time | tonumber) > 5) | 
         "\(.timestamp) \(.function) took \(.execution_time)"' | \
  head -10

# 3. MCP 서버 연결 에러
echo -e "\n🔌 MCP Connection Errors:"
kubectl logs -l $POD_SELECTOR -n $NAMESPACE --since=$TIME_RANGE | \
  jq -r 'select(.message | contains("MCP") and contains("error")) | 
         "\(.timestamp) \(.message)"' | \
  head -10

# 4. 로그 통계
echo -e "\n📊 Log Statistics:"
total_logs=$(kubectl logs -l $POD_SELECTOR -n $NAMESPACE --since=$TIME_RANGE | wc -l)
error_logs=$(kubectl logs -l $POD_SELECTOR -n $NAMESPACE --since=$TIME_RANGE | jq -r 'select(.level == "error")' | wc -l)
warning_logs=$(kubectl logs -l $POD_SELECTOR -n $NAMESPACE --since=$TIME_RANGE | jq -r 'select(.level == "warning")' | wc -l)

echo "  Total Logs: $total_logs"
echo "  Error Logs: $error_logs"
echo "  Warning Logs: $warning_logs"
echo "  Error Rate: $(( error_logs * 100 / total_logs ))%"
```

### 4.2 실시간 로그 모니터링

```python
# log_monitor.py
import asyncio
import json
import re
from kubernetes import client, config, watch

class LogMonitor:
    """실시간 로그 모니터링"""
    
    def __init__(self, namespace="k8s-ops-dev", label_selector="app=k8s-ops"):
        config.load_incluster_config()  # 클러스터 내부에서 실행시
        # config.load_kube_config()     # 로컬에서 실행시
        
        self.v1 = client.CoreV1Api()
        self.namespace = namespace
        self.label_selector = label_selector
        
        # 알림 규칙
        self.alert_rules = [
            {
                "name": "High Error Rate",
                "pattern": r'"level":\s*"error"',
                "threshold": 5,  # 5분 내 5개 에러
                "window": 300    # 5분
            },
            {
                "name": "Slow Response",
                "pattern": r'"execution_time":\s*"([^"]*)"',
                "condition": lambda x: float(x.group(1).rstrip('s')) > 10,
                "threshold": 3,
                "window": 300
            },
            {
                "name": "MCP Connection Failure",
                "pattern": r'MCP.*Connection.*failed',
                "threshold": 1,
                "window": 60
            }
        ]
        
        self.alert_counters = {rule["name"]: [] for rule in self.alert_rules}
    
    async def start_monitoring(self):
        """로그 모니터링 시작"""
        print(f"🔍 Starting log monitoring for {self.label_selector} in {self.namespace}")
        
        try:
            # Pod 목록 가져오기
            pods = self.v1.list_namespaced_pod(
                namespace=self.namespace,
                label_selector=self.label_selector
            )
            
            if not pods.items:
                print(f"❌ No pods found with selector {self.label_selector}")
                return
            
            # 각 Pod에 대해 로그 스트림 시작
            tasks = []
            for pod in pods.items:
                task = asyncio.create_task(self.monitor_pod_logs(pod.metadata.name))
                tasks.append(task)
            
            await asyncio.gather(*tasks)
            
        except Exception as e:
            print(f"❌ Monitoring failed: {e}")
    
    async def monitor_pod_logs(self, pod_name: str):
        """개별 Pod 로그 모니터링"""
        print(f"📱 Monitoring logs for pod: {pod_name}")
        
        try:
            w = watch.Watch()
            for event in w.stream(
                self.v1.read_namespaced_pod_log,
                name=pod_name,
                namespace=self.namespace,
                follow=True,
                _preload_content=False
            ):
                await self.process_log_line(pod_name, event)
                
        except Exception as e:
            print(f"❌ Error monitoring pod {pod_name}: {e}")
    
    async def process_log_line(self, pod_name: str, log_line: str):
        """로그 라인 처리 및 알림 검사"""
        
        try:
            # JSON 로그 파싱 시도
            log_data = json.loads(log_line)
            timestamp = log_data.get("timestamp", "")
            level = log_data.get("level", "info")
            message = log_data.get("message", "")
            
            # 중요한 로그만 표시
            if level in ["error", "warning"]:
                print(f"🚨 [{pod_name}] {level.upper()}: {message}")
            
        except json.JSONDecodeError:
            # 일반 텍스트 로그
            if any(keyword in log_line.lower() for keyword in ["error", "warning", "failed"]):
                print(f"⚠️  [{pod_name}] {log_line.strip()}")
        
        # 알림 규칙 검사
        await self.check_alert_rules(pod_name, log_line)
    
    async def check_alert_rules(self, pod_name: str, log_line: str):
        """알림 규칙 검사"""
        import time
        
        current_time = time.time()
        
        for rule in self.alert_rules:
            pattern = re.compile(rule["pattern"])
            match = pattern.search(log_line)
            
            if match:
                # 조건부 검사 (예: 응답 시간)
                if "condition" in rule:
                    if not rule["condition"](match):
                        continue
                
                # 알림 카운터 업데이트
                self.alert_counters[rule["name"]].append(current_time)
                
                # 윈도우 밖의 이전 기록 제거
                window_start = current_time - rule["window"]
                self.alert_counters[rule["name"]] = [
                    t for t in self.alert_counters[rule["name"]] 
                    if t > window_start
                ]
                
                # 임계값 확인
                if len(self.alert_counters[rule["name"]]) >= rule["threshold"]:
                    await self.send_alert(rule["name"], pod_name, log_line)
                    # 알림 후 카운터 리셋
                    self.alert_counters[rule["name"]] = []
    
    async def send_alert(self, rule_name: str, pod_name: str, log_line: str):
        """알림 발송"""
        alert_message = f"""
🚨 ALERT: {rule_name}
Pod: {pod_name}
Time: {asyncio.get_event_loop().time()}
Log: {log_line.strip()}
"""
        print(alert_message)
        
        # 여기에 Slack, 이메일 등 알림 로직 추가 가능

# 실행
async def main():
    monitor = LogMonitor()
    await monitor.start_monitoring()

if __name__ == "__main__":
    asyncio.run(main())
```

---

## 5. 성능 최적화 디버깅

### 5.1 메모리 최적화

```python
# memory_optimization.py
import gc
import sys
import tracemalloc
from memory_profiler import profile
from agents.master.orchestrator import MasterOrchestrator

class MemoryOptimizer:
    """메모리 사용량 최적화"""
    
    def __init__(self):
        self.orchestrator = None
    
    @profile
    async def optimized_query_processing(self, query: str):
        """최적화된 쿼리 처리"""
        
        # 1. Lazy loading으로 메모리 절약
        if not self.orchestrator:
            self.orchestrator = MasterOrchestrator()
        
        try:
            # 2. 명시적 메모리 관리
            result = await self.orchestrator.process(query)
            
            # 3. 중간 결과 정리
            if hasattr(self.orchestrator, '_temp_data'):
                del self.orchestrator._temp_data
            
            # 4. 가비지 컬렉션 유도
            gc.collect()
            
            return result
            
        except Exception as e:
            # 에러 시에도 메모리 정리
            gc.collect()
            raise
    
    def analyze_memory_usage(self):
        """메모리 사용량 분석"""
        
        # 1. 현재 메모리 사용량
        current, peak = tracemalloc.get_traced_memory()
        print(f"Current memory usage: {current / 1024 / 1024:.1f} MB")
        print(f"Peak memory usage: {peak / 1024 / 1024:.1f} MB")
        
        # 2. 객체 참조 카운트
        print(f"Total objects: {len(gc.get_objects())}")
        
        # 3. 타입별 객체 카운트
        type_counts = {}
        for obj in gc.get_objects():
            obj_type = type(obj).__name__
            type_counts[obj_type] = type_counts.get(obj_type, 0) + 1
        
        # 상위 10개 타입 출력
        sorted_types = sorted(type_counts.items(), key=lambda x: x[1], reverse=True)
        print("\nTop 10 object types:")
        for obj_type, count in sorted_types[:10]:
            print(f"  {obj_type}: {count}")
    
    def find_memory_leaks(self):
        """메모리 누수 탐지"""
        
        # 순환 참조 탐지
        gc.set_debug(gc.DEBUG_SAVEALL)
        collected = gc.collect()
        
        print(f"Garbage collected objects: {collected}")
        
        if gc.garbage:
            print(f"Uncollectable objects: {len(gc.garbage)}")
            for obj in gc.garbage[:5]:  # 처음 5개만 출력
                print(f"  {type(obj)}: {repr(obj)[:100]}")
        else:
            print("No uncollectable objects found")

# 사용법
async def run_memory_optimization():
    tracemalloc.start()
    
    optimizer = MemoryOptimizer()
    
    # 메모리 사용량 측정
    for i in range(10):
        await optimizer.optimized_query_processing(f"테스트 쿼리 {i}")
        
        if i % 5 == 0:
            print(f"\n--- After {i+1} queries ---")
            optimizer.analyze_memory_usage()
    
    # 메모리 누수 검사
    optimizer.find_memory_leaks()

import asyncio
asyncio.run(run_memory_optimization())
```

### 5.2 캐싱 최적화

```python
# caching_optimization.py
import asyncio
import time
from functools import wraps
from typing import Dict, Any, Optional
import hashlib
import json

class SmartCache:
    """지능형 캐싱 시스템"""
    
    def __init__(self, default_ttl: int = 300):
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.default_ttl = default_ttl
        self.stats = {
            "hits": 0,
            "misses": 0,
            "evictions": 0
        }
    
    def cache_key(self, func_name: str, args: tuple, kwargs: dict) -> str:
        """캐시 키 생성"""
        key_data = {
            "function": func_name,
            "args": args,
            "kwargs": sorted(kwargs.items())
        }
        key_string = json.dumps(key_data, sort_keys=True, ensure_ascii=False)
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def get(self, key: str) -> Optional[Any]:
        """캐시에서 값 조회"""
        if key in self.cache:
            entry = self.cache[key]
            
            # TTL 확인
            if time.time() < entry["expires_at"]:
                self.stats["hits"] += 1
                return entry["value"]
            else:
                # 만료된 항목 제거
                del self.cache[key]
                self.stats["evictions"] += 1
        
        self.stats["misses"] += 1
        return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """캐시에 값 저장"""
        if ttl is None:
            ttl = self.default_ttl
        
        self.cache[key] = {
            "value": value,
            "created_at": time.time(),
            "expires_at": time.time() + ttl
        }
    
    def invalidate_pattern(self, pattern: str) -> int:
        """패턴 매칭으로 캐시 무효화"""
        invalidated = 0
        keys_to_remove = []
        
        for key in self.cache.keys():
            if pattern in key:
                keys_to_remove.append(key)
        
        for key in keys_to_remove:
            del self.cache[key]
            invalidated += 1
        
        return invalidated
    
    def cleanup_expired(self) -> int:
        """만료된 캐시 항목 정리"""
        current_time = time.time()
        expired_keys = []
        
        for key, entry in self.cache.items():
            if current_time >= entry["expires_at"]:
                expired_keys.append(key)
        
        for key in expired_keys:
            del self.cache[key]
        
        self.stats["evictions"] += len(expired_keys)
        return len(expired_keys)
    
    def get_stats(self) -> Dict[str, Any]:
        """캐시 통계 반환"""
        total_requests = self.stats["hits"] + self.stats["misses"]
        hit_rate = (self.stats["hits"] / total_requests * 100) if total_requests > 0 else 0
        
        return {
            **self.stats,
            "total_requests": total_requests,
            "hit_rate": hit_rate,
            "cache_size": len(self.cache)
        }

# 전역 캐시 인스턴스
global_cache = SmartCache()

def cached(ttl: int = 300, cache_instance: Optional[SmartCache] = None):
    """캐싱 데코레이터"""
    def decorator(func):
        cache = cache_instance or global_cache
        
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            # 캐시 키 생성
            cache_key = cache.cache_key(func.__name__, args, kwargs)
            
            # 캐시에서 조회
            cached_result = cache.get(cache_key)
            if cached_result is not None:
                return cached_result
            
            # 캐시 미스 - 실제 함수 실행
            result = await func(*args, **kwargs)
            
            # 결과를 캐시에 저장
            cache.set(cache_key, result, ttl)
            
            return result
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            cache_key = cache.cache_key(func.__name__, args, kwargs)
            
            cached_result = cache.get(cache_key)
            if cached_result is not None:
                return cached_result
            
            result = func(*args, **kwargs)
            cache.set(cache_key, result, ttl)
            
            return result
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    
    return decorator

# 캐시 모니터링
class CacheMonitor:
    """캐시 성능 모니터링"""
    
    def __init__(self, cache: SmartCache):
        self.cache = cache
    
    async def monitor_performance(self, duration: int = 60):
        """캐시 성능 모니터링"""
        print(f"🔍 Monitoring cache performance for {duration} seconds...")
        
        start_stats = self.cache.get_stats()
        await asyncio.sleep(duration)
        end_stats = self.cache.get_stats()
        
        # 성능 지표 계산
        hits_diff = end_stats["hits"] - start_stats["hits"]
        misses_diff = end_stats["misses"] - start_stats["misses"]
        total_requests = hits_diff + misses_diff
        
        if total_requests > 0:
            hit_rate = (hits_diff / total_requests) * 100
            print(f"📊 Cache Performance ({duration}s):")
            print(f"   Requests: {total_requests}")
            print(f"   Hit Rate: {hit_rate:.1f}%")
            print(f"   Cache Size: {end_stats['cache_size']}")
        
        # 최적화 제안
        if hit_rate < 80:
            print("💡 Optimization suggestions:")
            print("   - Increase cache TTL for stable data")
            print("   - Add more caching points")
            print("   - Review cache invalidation logic")

# 사용 예시
@cached(ttl=600)  # 10분 캐싱
async def cached_resource_analysis(namespace: str):
    """리소스 분석 (캐시됨)"""
    # 실제 분석 로직
    await asyncio.sleep(2)  # 시뮬레이션
    return {
        "namespace": namespace,
        "cpu_usage": 75,
        "memory_usage": 60,
        "pod_count": 10
    }

# 테스트
async def test_caching():
    monitor = CacheMonitor(global_cache)
    
    # 캐시 성능 테스트
    for i in range(20):
        result = await cached_resource_analysis("production")
        print(f"Query {i+1}: {result['namespace']}")
    
    # 통계 출력
    stats = global_cache.get_stats()
    print(f"\n📈 Final Cache Stats: {stats}")

asyncio.run(test_caching())
```

---

## 6. 문제 예방 및 모니터링 설정

### 6.1 자동 헬스체크 시스템

```python
# health_monitor.py
import asyncio
import aiohttp
import time
from typing import Dict, List, Any
from dataclasses import dataclass
from enum import Enum

class HealthStatus(Enum):
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    UNKNOWN = "unknown"

@dataclass
class HealthCheck:
    name: str
    url: str
    timeout: int = 5
    interval: int = 30
    failure_threshold: int = 3
    recovery_threshold: int = 2

class HealthMonitor:
    """시스템 헬스 모니터링"""
    
    def __init__(self):
        self.checks = [
            HealthCheck("API Server", "http://localhost:8080/health"),
            HealthCheck("Metrics Server", "http://localhost:8000/metrics"),
            HealthCheck("KOM MCP", "http://localhost:50051/health"),
            HealthCheck("Prometheus MCP", "http://localhost:9090/-/healthy"),
            HealthCheck("Fluentbit MCP", "http://localhost:50052/health"),
            HealthCheck("K8s Client MCP", "http://localhost:50053/health"),
            HealthCheck("Kubescape MCP", "http://localhost:50054/health"),
        ]
        
        self.status_history: Dict[str, List[Dict[str, Any]]] = {
            check.name: [] for check in self.checks
        }
        
        self.current_status: Dict[str, HealthStatus] = {
            check.name: HealthStatus.UNKNOWN for check in self.checks
        }
    
    async def perform_health_check(self, check: HealthCheck) -> Dict[str, Any]:
        """개별 헬스체크 수행"""
        start_time = time.time()
        
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=check.timeout)) as session:
                async with session.get(check.url) as response:
                    response_time = time.time() - start_time
                    
                    if response.status == 200:
                        return {
                            "status": HealthStatus.HEALTHY,
                            "response_time": response_time,
                            "status_code": response.status,
                            "timestamp": time.time()
                        }
                    else:
                        return {
                            "status": HealthStatus.WARNING,
                            "response_time": response_time,
                            "status_code": response.status,
                            "timestamp": time.time()
                        }
        
        except asyncio.TimeoutError:
            return {
                "status": HealthStatus.CRITICAL,
                "error": "Timeout",
                "response_time": time.time() - start_time,
                "timestamp": time.time()
            }
        
        except Exception as e:
            return {
                "status": HealthStatus.CRITICAL,
                "error": str(e),
                "response_time": time.time() - start_time,
                "timestamp": time.time()
            }
    
    async def monitor_all_services(self):
        """모든 서비스 모니터링"""
        print("🏥 Starting health monitoring for all services...")
        
        while True:
            try:
                # 모든 헬스체크를 병렬로 수행
                tasks = [self.perform_health_check(check) for check in self.checks]
                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # 결과 처리
                for check, result in zip(self.checks, results):
                    if isinstance(result, Exception):
                        result = {
                            "status": HealthStatus.CRITICAL,
                            "error": str(result),
                            "timestamp": time.time()
                        }
                    
                    # 히스토리 업데이트
                    self.status_history[check.name].append(result)
                    
                    # 최근 결과만 유지 (최대 100개)
                    self.status_history[check.name] = self.status_history[check.name][-100:]
                    
                    # 현재 상태 업데이트
                    self.update_service_status(check, result)
                    
                    # 상태 출력
                    self.log_service_status(check.name, result)
                
                # 전체 시스템 상태 평가
                await self.evaluate_system_health()
                
                # 대기
                await asyncio.sleep(30)  # 30초마다 체크
                
            except Exception as e:
                print(f"❌ Health monitoring error: {e}")
                await asyncio.sleep(60)  # 에러 시 1분 대기
    
    def update_service_status(self, check: HealthCheck, result: Dict[str, Any]):
        """서비스 상태 업데이트"""
        service_name = check.name
        current_status = result["status"]
        
        # 최근 체크 결과 분석
        recent_results = self.status_history[service_name][-check.failure_threshold:]
        
        if len(recent_results) >= check.failure_threshold:
            # 연속 실패 확인
            consecutive_failures = all(
                r["status"] == HealthStatus.CRITICAL for r in recent_results
            )
            
            if consecutive_failures and self.current_status[service_name] != HealthStatus.CRITICAL:
                self.current_status[service_name] = HealthStatus.CRITICAL
                asyncio.create_task(self.send_alert(service_name, "Service is down"))
        
        # 복구 확인
        recent_success = self.status_history[service_name][-check.recovery_threshold:]
        if len(recent_success) >= check.recovery_threshold:
            consecutive_success = all(
                r["status"] == HealthStatus.HEALTHY for r in recent_success
            )
            
            if consecutive_success and self.current_status[service_name] == HealthStatus.CRITICAL:
                self.current_status[service_name] = HealthStatus.HEALTHY
                asyncio.create_task(self.send_alert(service_name, "Service recovered"))
    
    def log_service_status(self, service_name: str, result: Dict[str, Any]):
        """서비스 상태 로깅"""
        status = result["status"]
        
        if status == HealthStatus.HEALTHY:
            response_time = result.get("response_time", 0)
            print(f"✅ {service_name}: OK ({response_time:.3f}s)")
        elif status == HealthStatus.WARNING:
            status_code = result.get("status_code", "unknown")
            print(f"⚠️  {service_name}: WARNING (status: {status_code})")
        else:
            error = result.get("error", "unknown error")
            print(f"❌ {service_name}: CRITICAL ({error})")
    
    async def evaluate_system_health(self):
        """전체 시스템 헬스 평가"""
        healthy_count = sum(1 for status in self.current_status.values() if status == HealthStatus.HEALTHY)
        critical_count = sum(1 for status in self.current_status.values() if status == HealthStatus.CRITICAL)
        total_services = len(self.current_status)
        
        system_health_percentage = (healthy_count / total_services) * 100
        
        if system_health_percentage < 70:
            await self.send_alert("SYSTEM", f"System health critical: {system_health_percentage:.1f}%")
        elif system_health_percentage < 90:
            print(f"⚠️  System health warning: {system_health_percentage:.1f}%")
    
    async def send_alert(self, service: str, message: str):
        """알림 발송"""
        alert_message = f"""
🚨 HEALTH ALERT
Service: {service}
Message: {message}
Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}
"""
        print(alert_message)
        
        # 여기에 실제 알림 로직 추가 (Slack, Email, PagerDuty 등)
    
    def get_health_report(self) -> Dict[str, Any]:
        """헬스 리포트 생성"""
        report = {
            "timestamp": time.time(),
            "services": {},
            "summary": {
                "total_services": len(self.current_status),
                "healthy": 0,
                "warning": 0,
                "critical": 0
            }
        }
        
        for service_name, status in self.current_status.items():
            report["services"][service_name] = {
                "current_status": status.value,
                "recent_checks": self.status_history[service_name][-5:]  # 최근 5개
            }
            
            # 요약 통계 업데이트
            if status == HealthStatus.HEALTHY:
                report["summary"]["healthy"] += 1
            elif status == HealthStatus.WARNING:
                report["summary"]["warning"] += 1
            elif status == HealthStatus.CRITICAL:
                report["summary"]["critical"] += 1
        
        return report

# 실행
async def run_health_monitoring():
    monitor = HealthMonitor()
    await monitor.monitor_all_services()

if __name__ == "__main__":
    asyncio.run(run_health_monitoring())
```

---

## 7. 디버깅 체크리스트

### 7.1 문제 발생 시 초기 대응

```bash
# 긴급 디버깅 체크리스트
#!/bin/bash
# scripts/emergency-debug.sh

echo "🚨 K8s Ops Emergency Debug Checklist"
echo "====================================="

# 1. 시스템 상태 확인
echo "1️⃣  System Status Check:"
kubectl get pods -n k8s-ops-dev
kubectl get services -n k8s-ops-dev
kubectl get deployments -n k8s-ops-dev

# 2. 리소스 사용량 확인
echo -e "\n2️⃣  Resource Usage:"
kubectl top pods -n k8s-ops-dev --sort-by=memory
kubectl top nodes

# 3. 최근 이벤트 확인
echo -e "\n3️⃣  Recent Events:"
kubectl get events -n k8s-ops-dev --sort-by='.lastTimestamp' | tail -10

# 4. 로그 확인 (최근 5분)
echo -e "\n4️⃣  Recent Error Logs:"
kubectl logs -l app=k8s-ops -n k8s-ops-dev --since=5m | grep -i error | tail -10

# 5. 네트워크 연결 확인
echo -e "\n5️⃣  Network Connectivity:"
kubectl run network-test --image=busybox --rm -it --restart=Never -- \
  wget -qO- http://k8s-ops-api:8080/health

# 6. MCP 서버 상태
echo -e "\n6️⃣  MCP Server Status:"
for port in 50051 50052 50053 50054; do
    echo -n "Port $port: "
    nc -zv localhost $port 2>&1 | grep -q "succeeded" && echo "✅ OK" || echo "❌ FAIL"
done

# 7. 복구 제안
echo -e "\n7️⃣  Recovery Suggestions:"
echo "   - Check pod logs: kubectl logs -f <pod-name> -n k8s-ops-dev"
echo "   - Restart deployment: kubectl rollout restart deployment/k8s-ops-master -n k8s-ops-dev"
echo "   - Scale up replicas: kubectl scale deployment/k8s-ops-master --replicas=3 -n k8s-ops-dev"
echo "   - Check resource limits: kubectl describe pod <pod-name> -n k8s-ops-dev"
```

### 7.2 성능 문제 체크리스트

```yaml
성능 문제 진단 체크리스트:

🔍 초기 확인사항:
  - [ ] 응답 시간이 기준치(5초) 초과하는가?
  - [ ] CPU/메모리 사용률이 80% 이상인가?
  - [ ] 에러 로그가 증가하고 있는가?
  - [ ] MCP 서버 연결이 정상인가?

📊 메트릭 확인:
  - [ ] Prometheus에서 응답 시간 추이 확인
  - [ ] 메모리 사용량 트렌드 분석
  - [ ] 동시 접속자 수 확인
  - [ ] 데이터베이스 연결 상태 확인

🔧 최적화 조치:
  - [ ] 캐시 히트율 확인 및 개선
  - [ ] 불필요한 로그 레벨 조정
  - [ ] 리소스 제한 증가
  - [ ] 레플리카 수 증가

⚡ 긴급 조치:
  - [ ] 부무 스케일링 활성화
  - [ ] 응답 시간 타임아웃 조정
  - [ ] 우선순위 낮은 기능 비활성화
  - [ ] 로드밸런서 설정 확인
```

---

## 다음 단계

개발 관련 문서를 모두 완료했습니다. 이제 운영 관련 문서들을 확인하세요.

**[← 배포 가이드](03-deployment-guide.md)** | **[모니터링 시스템 →](../operations/01-monitoring-setup.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: 개발자, DevOps 엔지니어, SRE, 시스템 관리자
- **필수 배경 지식**: Python 디버깅, Kubernetes 운영, 로그 분석
- **예상 읽기 시간**: 30분