# Kubernetes MCP 서버 상세 설정 가이드

**📅 작성일**: 2025-08-07  
**🎯 목적**: Kubernetes MCP 서버 완전 설정 및 kubectl 도구 래핑  
**⏱️ 설정 시간**: 4분  
**🔧 도구**: 21개 kubectl 래퍼 도구  
**🛡️ 보안 상태**: 취약점 수정 완료 (v2.7.0)

## 🏗️ **Kubernetes MCP 서버 개요**

### 핵심 특징
```
프로토콜: stdio JSON-RPC
도구 수: 21개 (kubectl 명령어 래핑)
통신 방식: Context Manager 패턴 + 지속적 프로세스
메모리 사용량: ~32MB
응답 시간: 평균 0.8초
Node.js 버전: 22.14+ 필요
보안 상태: vulnerabilities_fixed (v2.7.0)
```

### 21개 제공 도구 목록
```
클러스터 관리:
- get_cluster_info: 클러스터 기본 정보
- get_nodes: 노드 목록 및 상태
- describe_node: 노드 상세 정보

워크로드 관리:
- get_pods: Pod 목록 조회
- describe_pod: Pod 상세 정보
- get_deployments: Deployment 목록
- scale_deployment: Deployment 스케일링
- restart_deployment: Deployment 재시작

서비스 및 네트워킹:
- get_services: 서비스 목록
- get_ingresses: Ingress 목록
- get_endpoints: Endpoint 목록
- port_forward: 포트 포워딩

스토리지:
- get_pvs: PersistentVolume 목록
- get_pvcs: PersistentVolumeClaim 목록
- get_storage_classes: StorageClass 목록

모니터링 및 로그:
- get_events: 클러스터 이벤트
- get_logs: Pod 로그 조회
- top_nodes: 노드 리소스 사용률
- top_pods: Pod 리소스 사용률

보안 및 설정:
- get_secrets: Secret 목록
- get_configmaps: ConfigMap 목록
```

## 🚀 **설치 및 설정**

### 1. 시스템 요구사항
```bash
# 필수 의존성 확인
node --version              # Node.js 22.14+ 필요
npm --version               # npm 패키지 매니저
kubectl version --client    # Kubernetes CLI

# Node Version Manager (nvm) 설치 확인
command -v nvm
nvm --version
```

### 2. Node.js 환경 설정
```bash
# Node.js 22.14+ 설치 (nvm 사용)
nvm install 22.14.0
nvm use 22.14.0
nvm alias default 22.14.0

# 현재 Node.js 버전 확인
node --version
# v22.14.0

# npm 업데이트
npm install -g npm@latest
```

### 3. Kubernetes MCP 서버 확인
```bash
# 서버 위치 확인
ls -la /Users/tw.kim/Documents/AGA/test/k8s-agents-series/third-party/mcp-server-kubernetes/

# 디렉토리 구조:
# dist/
# ├── index.js                 # 메인 MCP 서버
# ├── package.json             # 의존성 정보
# └── node_modules/            # Node.js 패키지들

# 메인 서버 파일 확인
ls -la third-party/mcp-server-kubernetes/dist/index.js
# -rw-r--r-- 1 user staff 45123 Aug  7 12:00 dist/index.js
```

### 4. 환경 설정
```bash
# KUBECONFIG 설정
export KUBECONFIG=/Users/tw.kim/.kube/config

# Kubernetes 연결 테스트
kubectl cluster-info
kubectl get nodes

# Node.js 경로 확인 (MCP 설정에서 사용)
which node
# /Users/tw.kim/.nvm/versions/node/v22.14.0/bin/node
```

### 5. MCP 설정 파일 구성
```json
// config/mcp-servers.json 내용
{
  "kubernetes-mcp-server": {
    "command": "/Users/tw.kim/.nvm/versions/node/v22.14.0/bin/node",
    "args": ["/Users/tw.kim/Documents/AGA/test/k8s-agents-series/third-party/mcp-server-kubernetes/dist/index.js"],
    "env": {
      "KUBECONFIG": "/Users/tw.kim/.kube/config"
    },
    "description": "Kubernetes MCP server for cluster operations (v2.7.0 - security fixed)",
    "version": "2.7.0",
    "security_status": "vulnerabilities_fixed"
  }
}
```

## 🔧 **Context Manager 사용법**

### 기본 Context Manager 패턴
```python
import asyncio
from agents.shared.mcp_client import KubernetesMCPClient

async def kubernetes_cluster_operations():
    """Kubernetes 클러스터 기본 작업"""
    
    # Context Manager로 안전한 연결 관리
    async with KubernetesMCPClient() as k8s:
        # 연결 테스트
        connection = await k8s.test_connection()
        print(f"연결 상태: {connection['status']}")
        print(f"사용 가능한 도구: {len(connection['available_tools'])}개")
        
        # 클러스터 기본 정보
        cluster_info = await k8s.get_cluster_info()
        print(f"클러스터 버전: {cluster_info.get('version', 'unknown')}")
        
        # 노드 목록 조회
        nodes = await k8s.list_nodes()
        print(f"노드 수: {len(nodes.get('nodes', []))}")
        
        # Pod 목록 조회 (기본 네임스페이스)
        pods = await k8s.list_pods("default")
        print(f"default 네임스페이스 Pod 수: {len(pods.get('pods', []))}")
        
        # 네임스페이스 목록
        namespaces = await k8s.list_namespaces()
        print(f"네임스페이스 수: {len(namespaces.get('namespaces', []))}")

# 실행
asyncio.run(kubernetes_cluster_operations())
```

### 고급 클러스터 관리
```python
async def advanced_cluster_management():
    """고급 클러스터 관리 작업"""
    
    async with KubernetesMCPClient() as k8s:
        # 1. 클러스터 전체 상태 점검
        print("=== 클러스터 상태 점검 ===")
        
        # 노드 상태 및 리소스 확인
        nodes_result = await k8s.list_nodes()
        for node in nodes_result.get('nodes', []):
            print(f"노드: {node.get('name')} - 상태: {node.get('status', 'unknown')}")
        
        # 시스템 네임스페이스 Pod 상태 확인
        system_namespaces = ['kube-system', 'kube-public', 'default']
        for ns in system_namespaces:
            try:
                pods = await k8s.list_pods(ns)
                running_pods = sum(1 for pod in pods.get('pods', []) if pod.get('phase') == 'Running')
                total_pods = len(pods.get('pods', []))
                print(f"{ns} 네임스페이스: {running_pods}/{total_pods} Pod 실행 중")
            except Exception as e:
                print(f"{ns} 네임스페이스 조회 실패: {e}")
        
        # 2. 리소스 사용률 모니터링
        print("\n=== 리소스 사용률 ===")
        try:
            # 노드 리소스 사용률
            top_nodes = await k8s.get_top_nodes()
            for node in top_nodes.get('nodes', []):
                print(f"노드 {node.get('name')}: CPU {node.get('cpu', 'N/A')}, 메모리 {node.get('memory', 'N/A')}")
        except Exception as e:
            print(f"노드 리소스 조회 실패: {e}")
        
        # 3. 최근 이벤트 확인
        print("\n=== 최근 클러스터 이벤트 ===")
        try:
            events = await k8s.get_events("kube-system", limit=5)
            for event in events.get('events', [])[-5:]:  # 최근 5개
                print(f"{event.get('timestamp', 'N/A')}: {event.get('message', 'N/A')}")
        except Exception as e:
            print(f"이벤트 조회 실패: {e}")

asyncio.run(advanced_cluster_management())
```

### 워크로드 배포 및 관리
```python
async def workload_deployment_management():
    """워크로드 배포 및 관리"""
    
    async with KubernetesMCPClient() as k8s:
        # 1. Deployment 관리
        print("=== Deployment 관리 ===")
        
        # 전체 네임스페이스의 Deployment 조회
        deployments = await k8s.list_deployments()
        for deploy in deployments.get('deployments', []):
            print(f"Deployment: {deploy.get('name')} "
                  f"({deploy.get('namespace', 'default')}) - "
                  f"복제본: {deploy.get('ready_replicas', 0)}/{deploy.get('desired_replicas', 0)}")
        
        # 특정 Deployment 스케일링 예시
        try:
            scale_result = await k8s.scale_deployment(
                name="nginx-deployment",
                namespace="default", 
                replicas=3
            )
            print(f"스케일링 결과: {scale_result}")
        except Exception as e:
            print(f"스케일링 실패: {e}")
        
        # 2. 서비스 및 네트워킹
        print("\n=== 서비스 및 네트워킹 ===")
        
        # 서비스 목록
        services = await k8s.list_services()
        for svc in services.get('services', []):
            print(f"서비스: {svc.get('name')} "
                  f"({svc.get('namespace', 'default')}) - "
                  f"타입: {svc.get('type', 'ClusterIP')}")
        
        # Ingress 목록
        try:
            ingresses = await k8s.list_ingresses()
            for ing in ingresses.get('ingresses', []):
                print(f"Ingress: {ing.get('name')} - 호스트: {ing.get('hosts', [])}")
        except Exception as e:
            print(f"Ingress 조회 실패: {e}")
        
        # 3. 스토리지 관리
        print("\n=== 스토리지 관리 ===")
        
        # PVC 목록
        pvcs = await k8s.list_pvcs()
        for pvc in pvcs.get('pvcs', []):
            print(f"PVC: {pvc.get('name')} - "
                  f"상태: {pvc.get('status', 'unknown')}, "
                  f"크기: {pvc.get('capacity', 'N/A')}")

asyncio.run(workload_deployment_management())
```

## 📊 **MCP State Collector 통합**

### 실제 데이터 수집 구현
```python
# agents/shared/mcp_state_collector.py에서 구현된 패턴

async def _collect_kubernetes_data(self) -> Dict[str, Any]:
    """Kubernetes MCP 서버에서 실제 데이터 수집 (Context Manager 사용)"""
    try:
        # Context Manager 패턴으로 안전한 연결 관리
        async with self.k8s_client as k8s:
            # 노드, Pod, 네임스페이스를 병렬로 수집
            nodes_task = k8s.list_nodes()
            pods_task = k8s.list_pods("default")  # default 네임스페이스부터 시작
            namespaces_task = k8s.list_namespaces()
            
            # 3초 타임아웃으로 병렬 실행
            nodes_result, pods_result, namespaces_result = await asyncio.wait_for(
                asyncio.gather(nodes_task, pods_task, namespaces_task),
                timeout=self.collection_timeout
            )
            
            return {
                "nodes": nodes_result,
                "pods": pods_result,
                "namespaces": namespaces_result
            }
            
    except asyncio.TimeoutError:
        raise Exception("Kubernetes MCP server timeout")
    except Exception as e:
        raise Exception(f"Kubernetes MCP server error: {str(e)}")

# 데이터 병합 구현
def _merge_kubernetes_data(self, cluster_state: ClusterState, data: Dict[str, Any]) -> None:
    """Kubernetes MCP 데이터를 클러스터 상태에 병합"""
    
    # 노드 데이터 파싱
    if "nodes" in data and data["nodes"].get("status") == "success":
        nodes_data = data["nodes"].get("nodes", [])
        for node_data in nodes_data:
            if isinstance(node_data, dict):
                cluster_state.nodes.append(self._parse_node_info(node_data))
    
    # Pod 데이터 파싱
    if "pods" in data and data["pods"].get("status") == "success":
        pods_data = data["pods"].get("pods", [])
        for pod_data in pods_data:
            if isinstance(pod_data, dict):
                cluster_state.pods.append(self._parse_pod_info(pod_data))
    
    # 네임스페이스 데이터 파싱
    if "namespaces" in data and data["namespaces"].get("status") == "success":
        namespaces_data = data["namespaces"].get("namespaces", [])
        for ns_data in namespaces_data:
            if isinstance(ns_data, dict):
                cluster_state.namespaces.append(self._parse_namespace_info(ns_data))
```

## 🛠️ **트러블슈팅**

### 1. Node.js 버전 문제
```bash
# Node.js 버전 확인
node --version

# 22.14+ 미만인 경우 업그레이드
nvm install 22.14.0
nvm use 22.14.0
nvm alias default 22.14.0

# PATH 환경 변수 확인
echo $PATH | grep nvm
```

### 2. stdio 통신 문제
```python
# Context Manager 초기화 디버깅
import logging
logging.getLogger("agents.shared.mcp_client").setLevel(logging.DEBUG)

async def debug_stdio_communication():
    """stdio 통신 디버깅"""
    try:
        # Context Manager 없이 직접 테스트 (디버깅 목적)
        client = KubernetesMCPClient()
        
        # 서버 시작 확인
        await client._start_server()
        print(f"서버 프로세스 상태: {client.process.poll() if client.process else 'None'}")
        
        # 초기화 상태 확인
        print(f"서버 준비 상태: {client._process_ready}")
        
        # 수동 요청 테스트
        test_request = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
        response = await client._send_request_to_process(test_request)
        print(f"응답: {response}")
        
    except Exception as e:
        print(f"디버깅 중 오류: {e}")
    finally:
        if client.process:
            await client._stop_server()

asyncio.run(debug_stdio_communication())
```

### 3. KUBECONFIG 문제
```bash
# KUBECONFIG 환경 변수 확인
echo $KUBECONFIG

# kubectl 연결 테스트
kubectl cluster-info
kubectl get nodes

# 권한 문제 해결
chmod 600 ~/.kube/config
```

### 4. 일반적인 오류 해결

**오류 1**: `MCP server process not ready`
```python
# 해결: Context Manager 사용 확인
# ❌ 잘못된 사용
client = KubernetesMCPClient()
result = await client.list_nodes()  # 오류 발생

# ✅ 올바른 사용
async with KubernetesMCPClient() as client:
    result = await client.list_nodes()  # 정상 작동
```

**오류 2**: `Node.js process timeout`
```bash
# 해결: 타임아웃 증가 및 Node.js 재시작
export MCP_TIMEOUT=45  # 45초로 증가
killall node           # 기존 Node.js 프로세스 종료
```

**오류 3**: `kubectl command not found`
```bash
# 해결: kubectl 설치 및 PATH 설정
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/darwin/arm64/kubectl"
chmod +x kubectl
mv kubectl /usr/local/bin/
```

## 📈 **성능 최적화**

### 실제 운영 성능
```
평균 응답 시간: 0.8초
메모리 사용량: 32MB
성공률: 100%
동시 연결 지원: 10개 클라이언트
지원 kubectl 명령: 21개
```

### Context Manager 최적화
```python
# 연결 풀링 및 재사용
class OptimizedKubernetesClient:
    def __init__(self):
        self._connection_pool = {}
        self._max_connections = 5
    
    async def get_connection(self, connection_id: str = "default"):
        """연결 풀에서 재사용 가능한 연결 반환"""
        if connection_id not in self._connection_pool:
            if len(self._connection_pool) >= self._max_connections:
                # 가장 오래된 연결 제거
                oldest_key = next(iter(self._connection_pool))
                old_client = self._connection_pool.pop(oldest_key)
                await old_client.__aexit__(None, None, None)
            
            # 새 연결 생성
            client = KubernetesMCPClient()
            await client.__aenter__()
            self._connection_pool[connection_id] = client
        
        return self._connection_pool[connection_id]

# 사용 예시
async def optimized_cluster_monitoring():
    client_pool = OptimizedKubernetesClient()
    
    # 동일한 연결을 재사용하여 여러 작업 수행
    k8s = await client_pool.get_connection("monitoring")
    
    nodes = await k8s.list_nodes()
    pods = await k8s.list_pods("kube-system")
    services = await k8s.list_services()
    
    print(f"수집 완료 - 노드: {len(nodes)}, Pod: {len(pods)}, 서비스: {len(services)}")
```

### 병렬 처리 최적화
```python
async def parallel_namespace_monitoring():
    """네임스페이스별 병렬 모니터링"""
    
    async with KubernetesMCPClient() as k8s:
        # 모든 네임스페이스 조회
        namespaces_result = await k8s.list_namespaces()
        namespaces = [ns.get('name') for ns in namespaces_result.get('namespaces', [])]
        
        # 각 네임스페이스별 Pod 상태를 병렬로 조회
        async def get_namespace_pods(namespace):
            try:
                return namespace, await k8s.list_pods(namespace)
            except Exception as e:
                return namespace, {"error": str(e)}
        
        # 최대 5개 네임스페이스 동시 처리
        semaphore = asyncio.Semaphore(5)
        
        async def limited_get_pods(namespace):
            async with semaphore:
                return await get_namespace_pods(namespace)
        
        # 병렬 실행
        results = await asyncio.gather(
            *[limited_get_pods(ns) for ns in namespaces]
        )
        
        # 결과 집계
        total_pods = 0
        for namespace, pods_data in results:
            if "error" not in pods_data:
                pod_count = len(pods_data.get('pods', []))
                total_pods += pod_count
                print(f"{namespace}: {pod_count}개 Pod")
            else:
                print(f"{namespace}: 오류 - {pods_data['error']}")
        
        print(f"전체 Pod 수: {total_pods}")

asyncio.run(parallel_namespace_monitoring())
```

## 🔗 **통합 활용 예시**

### 다른 MCP 서버와 조합
```python
async def integrated_cluster_analysis():
    """Kubernetes + 다른 MCP 서버 통합 분석"""
    
    # Kubernetes 기본 정보
    async with KubernetesMCPClient() as k8s:
        nodes = await k8s.list_nodes()
        pods = await k8s.list_pods("default")
        
        cluster_summary = {
            "nodes": len(nodes.get('nodes', [])),
            "pods": len(pods.get('pods', [])),
            "kubernetes_tools": len((await k8s.test_connection())['available_tools'])
        }
    
    # 다른 MCP 서버들과 결합
    # (VictoriaMetrics로 메트릭, Kubescape로 보안, KOM으로 DevOps)
    
    print(f"통합 분석 결과: {cluster_summary}")
```

### 실시간 모니터링 대시보드
```python
import time
import asyncio

async def realtime_cluster_dashboard():
    """실시간 클러스터 대시보드"""
    
    while True:
        try:
            async with KubernetesMCPClient() as k8s:
                # 실시간 데이터 수집
                start_time = time.time()
                
                nodes = await k8s.list_nodes()
                pods = await k8s.list_pods("default") 
                events = await k8s.get_events("default", limit=3)
                
                collection_time = (time.time() - start_time) * 1000
                
                # 대시보드 출력
                print("\n" + "="*50)
                print(f"🎛️  Kubernetes 클러스터 대시보드 ({datetime.now().strftime('%H:%M:%S')})")
                print("="*50)
                print(f"📊 노드: {len(nodes.get('nodes', []))}개")
                print(f"🔄 Pod (default): {len(pods.get('pods', []))}개")
                print(f"⚡ 데이터 수집 시간: {collection_time:.1f}ms")
                
                print("\n📅 최근 이벤트:")
                for event in events.get('events', [])[-3:]:
                    print(f"  • {event.get('message', 'N/A')}")
                
                # 30초마다 갱신
                await asyncio.sleep(30)
                
        except KeyboardInterrupt:
            print("\n대시보드를 종료합니다.")
            break
        except Exception as e:
            print(f"대시보드 오류: {e}")
            await asyncio.sleep(10)

# 실행 (Ctrl+C로 종료)
asyncio.run(realtime_cluster_dashboard())
```

---

**🎯 결론**: Kubernetes MCP 서버를 통해 **21개 kubectl 도구**와 **Context Manager 패턴**으로 안정적이고 효율적인 클러스터 관리 자동화를 구현할 수 있습니다.

**📞 다음 단계**: [KOM MCP 서버 설정](MCP_SERVER_KOM_SETUP.md) 가이드를 참조하여 57개 DevOps 도구로 완전한 워크플로우 자동화를 구축하세요.