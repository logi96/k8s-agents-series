# K8s 지능형 운영 시스템 - MCP 패턴 및 모범 사례

> **K8s 지능형 운영 시스템** - Model Context Protocol (MCP) 통합 패턴  
> 핵심 MCP 아키텍처 설계 원칙과 구현 모범 사례

## 📖 문서 네비게이션

- [시스템 개요](01-system-overview.md)
- [핵심 컴포넌트](02-core-components.md)
- [기술 스택](03-technology-stack.md)
- [배포 아키텍처](04-deployment-architecture.md)
- [보안 고려사항](05-security-considerations.md)
- **[MCP 패턴](06-mcp-patterns.md)** ← 현재 문서

---

## 1. MCP 아키텍처 개요

### 1.1 핵심 MCP 서버 전략 (3개 서버)

```mermaid
graph TB
    subgraph "에이전트 계층"
        MASTER[마스터 오케스트레이터]
        OPS[운영 에이전트]
        SEC[보안 에이전트]
        DEPLOY[배포 에이전트]
    end
    
    subgraph "MCP 클라이언트 매니저"
        MCP_MANAGER[MCPClientManager]
        K8S_CLIENT[KubernetesMCPClient]
        KOM_CLIENT[KomMCPClient]
    end
    
    subgraph "MCP 서버 계층"
        K8S_MCP[kubernetes-mcp-server<br/>Node.js | stdio<br/>21개 kubectl 도구]
        KOM_MCP[kom-mcp-server<br/>Go binary | stdio<br/>50개 DevOps 도구]
        KUBESCAPE_MCP[kubescape-mcp-server<br/>Security | http<br/>3개 보안 도구]
    end
    
    subgraph "Kubernetes 생태계"
        K8S_API[Kubernetes API]
        PROMETHEUS[Prometheus]
        ARGOCD[ArgoCD]
    end
    
    MASTER --> MCP_MANAGER
    OPS --> MCP_MANAGER
    SEC --> MCP_MANAGER
    DEPLOY --> MCP_MANAGER
    
    MCP_MANAGER --> K8S_CLIENT
    MCP_MANAGER --> KOM_CLIENT
    
    K8S_CLIENT --> K8S_MCP
    KOM_CLIENT --> KOM_MCP
    
    K8S_MCP --> K8S_API
    KOM_MCP --> K8S_API
    KOM_MCP --> PROMETHEUS
    KOM_MCP --> ARGOCD
    KUBESCAPE_MCP --> K8S_API
```

### 1.2 MCP 서버 역할 분담

#### **kubernetes-mcp-server (기본 kubectl 작업)**
```yaml
책임 영역:
  - 표준 kubectl 명령어 래핑 (21개 도구)
  - 기본 K8s 리소스 CRUD 작업
  - Pod 로그 및 상태 조회
  - 네임스페이스 및 노드 관리

기술 스택:
  - 언어: Node.js (TypeScript)
  - 통신: stdio 모드 (JSON-RPC)
  - 버전: v2.7.0 (보안 패치 완료)
  - 의존성: kubectl binary

사용 시나리오:
  - 기본 리소스 조회 (pods, nodes, namespaces)
  - 매니페스트 적용
  - 로그 수집
  - 리소스 삭제
```

#### **kom-mcp-server (고급 DevOps 작업)**
```yaml
책임 영역:
  - 멀티 클러스터 관리 (50개 도구)
  - 고급 DevOps 워크플로우 자동화
  - 복잡한 분석 및 최적화
  - 크로스 클러스터 배포

기술 스택:
  - 언어: Go (네이티브 바이너리)
  - 통신: stdio 모드 (기본) / SSE 모드 (선택)
  - 버전: v0.0.1
  - 공식 지원: https://mcpservers.org/servers/weibaohui/kom

사용 시나리오:
  - 멀티 클러스터 분석
  - 고급 성능 최적화
  - 복잡한 배포 워크플로우
  - DevOps 자동화
```

#### **kubescape-mcp-server (보안 및 컴플라이언스)**
```yaml
책임 영역:
  - 종합적인 K8s 보안 스캐닝 (3개 도구)
  - 컴플라이언스 프레임워크 검증
  - 취약점 평가 및 보고
  - 보안 정책 자동 검증

기술 스택:
  - 언어: kubectl 포트포워딩 기반
  - 통신: http 모드 (포트 8080)
  - 버전: v1.0.0
  - 프레임워크: NSA, MITRE, CIS, PCI-DSS

사용 시나리오:
  - 보안 스캔 자동화
  - 컴플라이언스 체크
  - 취약점 평가
  - 프레임워크 준수 검증
```

---

## 2. MCP 통신 패턴

### 2.1 stdio 모드 통신 패턴

#### **기본 통신 플로우**
```python
# MCP stdio 통신 기본 패턴
import asyncio
import json
from typing import Dict, Any

class MCPStdioClient:
    async def send_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """stdio 모드 MCP 요청 전송"""
        
        # 1. MCP 서버 프로세스 시작
        proc = await asyncio.create_subprocess_exec(
            self.binary_path,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=self.env
        )
        
        # 2. JSON-RPC 요청 전송
        request_json = json.dumps(request).encode() + b"\n"
        stdout, stderr = await proc.communicate(input=request_json)
        
        # 3. 응답 파싱 및 반환
        if not stdout:
            raise MCPClientError("Empty response from MCP server")
            
        response = json.loads(stdout.decode().strip())
        
        # 4. 에러 처리
        if "error" in response:
            raise MCPClientError(f"MCP server error: {response['error']}")
            
        return response
```

#### **JSON-RPC 요청 형식**
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "list_pods",
    "arguments": {
      "namespace": "default"
    }
  }
}
```

#### **표준 응답 형식**
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "Pod list data..."
      }
    ],
    "isError": false
  }
}
```

### 2.2 에러 처리 패턴

#### **계층적 에러 처리**
```python
# MCP 에러 분류 및 처리 패턴
from enum import Enum
from dataclasses import dataclass
from typing import Optional, Dict, Any

class MCPErrorType(Enum):
    """MCP 에러 유형 분류"""
    CONNECTION_ERROR = "connection_error"
    TIMEOUT_ERROR = "timeout_error"
    AUTHENTICATION_ERROR = "auth_error"
    AUTHORIZATION_ERROR = "permission_error"
    RESOURCE_NOT_FOUND = "not_found_error"
    INVALID_REQUEST = "invalid_request"
    SERVER_ERROR = "server_error"
    UNKNOWN_ERROR = "unknown_error"

@dataclass
class ErrorInfo:
    """에러 정보 구조체"""
    error_type: MCPErrorType
    original_message: str
    context: Dict[str, Any]
    retry_recommended: bool
    user_message: str

class MCPErrorClassifier:
    """MCP 에러 분류기"""
    
    ERROR_PATTERNS = {
        MCPErrorType.CONNECTION_ERROR: [
            "connection refused", "no such host", "network unreachable"
        ],
        MCPErrorType.TIMEOUT_ERROR: [
            "timeout", "deadline exceeded", "request timeout"
        ],
        MCPErrorType.AUTHENTICATION_ERROR: [
            "unauthorized", "authentication failed", "invalid credentials"
        ],
        MCPErrorType.AUTHORIZATION_ERROR: [
            "forbidden", "access denied", "permission denied", "rbac"
        ],
        MCPErrorType.RESOURCE_NOT_FOUND: [
            "not found", "does not exist", "no resources found"
        ]
    }
    
    RETRY_RECOMMENDED = {
        MCPErrorType.CONNECTION_ERROR: True,
        MCPErrorType.TIMEOUT_ERROR: True,
        MCPErrorType.SERVER_ERROR: True,
        MCPErrorType.AUTHENTICATION_ERROR: False,
        MCPErrorType.AUTHORIZATION_ERROR: False,
        MCPErrorType.RESOURCE_NOT_FOUND: False,
        MCPErrorType.INVALID_REQUEST: False,
    }
    
    def classify_error(self, error_message: str, context: Dict[str, Any] = None) -> ErrorInfo:
        """에러 메시지 분류"""
        error_message_lower = error_message.lower()
        
        for error_type, patterns in self.ERROR_PATTERNS.items():
            if any(pattern in error_message_lower for pattern in patterns):
                return ErrorInfo(
                    error_type=error_type,
                    original_message=error_message,
                    context=context or {},
                    retry_recommended=self.RETRY_RECOMMENDED.get(error_type, False),
                    user_message=self._generate_user_message(error_type, error_message)
                )
        
        # 기본값: 알 수 없는 에러
        return ErrorInfo(
            error_type=MCPErrorType.UNKNOWN_ERROR,
            original_message=error_message,
            context=context or {},
            retry_recommended=False,
            user_message=f"예상치 못한 오류가 발생했습니다: {error_message}"
        )

# 재시도 패턴 구현
class MCPRetryHandler:
    """MCP 재시도 핸들러"""
    
    async def execute_with_retry(
        self,
        operation_func: Callable,
        max_retries: int = 3,
        initial_delay: float = 1.0,
        max_delay: float = 8.0,
        *args,
        **kwargs
    ) -> Any:
        """지수 백오프를 사용한 재시도 실행"""
        
        last_error = None
        
        for attempt in range(max_retries):
            try:
                result = await asyncio.wait_for(
                    operation_func(*args, **kwargs),
                    timeout=30.0
                )
                
                if attempt > 0:
                    self.logger.info(
                        "Operation succeeded after retry",
                        attempt=attempt + 1,
                        operation=operation_func.__name__
                    )
                
                return result
                
            except Exception as e:
                error_info = self.error_classifier.classify_error(str(e))
                last_error = error_info
                
                if not error_info.retry_recommended or attempt >= max_retries - 1:
                    raise create_typed_exception(error_info)
                
                # 지수 백오프 지연
                delay = min(initial_delay * (2 ** attempt), max_delay)
                self.logger.warning(
                    "Operation failed, retrying",
                    attempt=attempt + 1,
                    max_retries=max_retries,
                    delay=delay,
                    error=str(e)
                )
                await asyncio.sleep(delay)
        
        # 모든 재시도 실패
        if last_error:
            raise create_typed_exception(last_error)
```

### 2.3 캐싱 패턴

#### **다층 캐싱 전략**
```python
# MCP 응답 캐싱 패턴
import time
from typing import Optional, Union
from dataclasses import dataclass

@dataclass
class CacheEntry:
    """캐시 엔트리"""
    data: Any
    timestamp: float
    ttl: float
    
    def is_expired(self) -> bool:
        return time.time() - self.timestamp > self.ttl

class MCPCacheManager:
    """MCP 응답 캐시 매니저"""
    
    def __init__(self):
        self.memory_cache: Dict[str, CacheEntry] = {}
        self.cache_strategies = {
            # 기본 리소스 조회: 30초 캐시
            "list_pods": 30,
            "list_nodes": 60,
            "list_namespaces": 300,  # 5분
            
            # 동적 데이터: 짧은 캐시
            "get_pod_logs": 10,
            "get_metrics": 15,
            
            # 정적 데이터: 긴 캐시
            "describe_pod": 120,
            "get_cluster_info": 600,  # 10분
        }
    
    def get_cache_key(self, tool_name: str, params: Dict[str, Any]) -> str:
        """캐시 키 생성"""
        import hashlib
        
        params_str = json.dumps(params, sort_keys=True)
        key_data = f"{tool_name}:{params_str}"
        
        return hashlib.md5(key_data.encode()).hexdigest()
    
    async def get_cached_response(
        self, 
        tool_name: str, 
        params: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """캐시된 응답 조회"""
        
        cache_key = self.get_cache_key(tool_name, params)
        
        if cache_key in self.memory_cache:
            entry = self.memory_cache[cache_key]
            
            if not entry.is_expired():
                self.logger.debug(
                    "Cache hit",
                    tool_name=tool_name,
                    cache_key=cache_key,
                    age=time.time() - entry.timestamp
                )
                return entry.data
            else:
                # 만료된 엔트리 삭제
                del self.memory_cache[cache_key]
        
        return None
    
    async def cache_response(
        self,
        tool_name: str,
        params: Dict[str, Any],
        response: Dict[str, Any]
    ) -> None:
        """응답 캐시 저장"""
        
        ttl = self.cache_strategies.get(tool_name, 60)  # 기본 1분
        cache_key = self.get_cache_key(tool_name, params)
        
        self.memory_cache[cache_key] = CacheEntry(
            data=response,
            timestamp=time.time(),
            ttl=ttl
        )
        
        self.logger.debug(
            "Response cached",
            tool_name=tool_name,
            cache_key=cache_key,
            ttl=ttl
        )
    
    def clear_cache(self, pattern: Optional[str] = None) -> int:
        """캐시 정리"""
        if pattern is None:
            count = len(self.memory_cache)
            self.memory_cache.clear()
            return count
        
        # 패턴 매칭으로 선택적 정리
        keys_to_remove = [
            key for key in self.memory_cache.keys()
            if pattern in key
        ]
        
        for key in keys_to_remove:
            del self.memory_cache[key]
        
        return len(keys_to_remove)
```

---

## 3. 통합 패턴

### 3.1 에이전트-MCP 통합 패턴

#### **에이전트별 MCP 사용 패턴**
```python
# 운영 에이전트의 MCP 통합 예시
class OpsAgent:
    """운영 에이전트 - MCP 통합 패턴"""
    
    def __init__(self):
        self.mcp_manager = None  # 런타임에 주입
        self.logger = get_logger(__name__)
    
    async def analyze_cluster_performance(self, namespace: str = None) -> Dict[str, Any]:
        """클러스터 성능 분석 - 듀얼 MCP 활용"""
        
        try:
            # 1. 기본 데이터 수집 (kubernetes-mcp-server)
            k8s_client = self.mcp_manager.get_kubernetes_client()
            
            basic_data = await asyncio.gather(
                k8s_client.list_pods(namespace or "default"),
                k8s_client.list_nodes(),
                k8s_client.get_resource_usage(namespace or "default")
            )
            
            pods_data, nodes_data, usage_data = basic_data
            
            # 2. 고급 분석 (kom-mcp-server)
            kom_client = self.mcp_manager.get_kom_client()
            
            advanced_analysis = await kom_client.multi_cluster_analysis()
            
            # 3. 데이터 통합 및 분석
            analysis_result = {
                "basic_metrics": {
                    "pod_count": len(pods_data.get("pods", [])),
                    "node_count": len(nodes_data.get("nodes", [])),
                    "resource_usage": usage_data.get("resource_usage", "unknown")
                },
                "advanced_analysis": advanced_analysis.get("analysis", {}),
                "recommendations": self._generate_performance_recommendations(
                    basic_data, advanced_analysis
                ),
                "timestamp": datetime.now().isoformat()
            }
            
            return {
                "status": "success",
                "data": analysis_result,
                "mcp_sources": ["kubernetes-mcp-server", "kom-mcp-server"]
            }
            
        except Exception as e:
            self.logger.error(
                "Performance analysis failed",
                namespace=namespace,
                error=str(e)
            )
            return {
                "status": "error",
                "error": str(e),
                "namespace": namespace
            }
    
    def _generate_performance_recommendations(
        self, 
        basic_data: List[Dict], 
        advanced_analysis: Dict
    ) -> List[str]:
        """성능 권장사항 생성"""
        recommendations = []
        
        # 기본 데이터 기반 권장사항
        pods_data, nodes_data, usage_data = basic_data
        pod_count = len(pods_data.get("pods", []))
        node_count = len(nodes_data.get("nodes", []))
        
        if pod_count > node_count * 20:
            recommendations.append(
                f"노드당 Pod 수가 많습니다 ({pod_count} pods / {node_count} nodes). 노드 확장을 고려하세요."
            )
        
        # 고급 분석 기반 권장사항
        if advanced_analysis.get("status") == "success":
            kom_recommendations = advanced_analysis.get("analysis", {}).get("recommendations", [])
            recommendations.extend(kom_recommendations)
        
        return recommendations or ["현재 클러스터 상태가 정상적으로 보입니다."]
```

### 3.2 MCPClientManager 패턴

#### **통합 클라이언트 매니저**
```python
class MCPClientManager:
    """MCP 클라이언트 통합 관리자"""
    
    def __init__(self):
        self.logger = get_logger(__name__)
        self.kubernetes_client = KubernetesMCPClient()
        self.kom_client = KomMCPClient()
        self._initialized = False
        self._health_status = {}
    
    async def initialize(self) -> bool:
        """MCP 클라이언트 초기화"""
        try:
            # Kubernetes MCP 클라이언트 (필수)
            k8s_result = await self.kubernetes_client.test_connection()
            
            if k8s_result["status"] != "connected":
                self.logger.error(
                    "Kubernetes MCP server required",
                    error=k8s_result.get("error")
                )
                return False
            
            # kom MCP 클라이언트 (선택적)
            kom_result = {"status": "not_available"}
            try:
                kom_result = await self.kom_client.test_connection()
            except Exception as e:
                self.logger.warning(
                    "kom MCP client initialization failed (optional)",
                    error=str(e)
                )
            
            self._health_status = {
                "kubernetes": k8s_result,
                "kom": kom_result
            }
            
            self._initialized = True
            self.logger.info(
                "MCP clients initialized",
                kubernetes_status=k8s_result["status"],
                kom_status=kom_result["status"]
            )
            
            return True
            
        except Exception as e:
            self.logger.error("MCP initialization failed", error=str(e))
            return False
    
    def get_kubernetes_client(self) -> KubernetesMCPClient:
        """Kubernetes MCP 클라이언트 반환"""
        if not self._initialized:
            raise MCPClientError("MCP manager not initialized")
        return self.kubernetes_client
    
    def get_kom_client(self) -> KomMCPClient:
        """kom MCP 클라이언트 반환"""
        if not self._initialized:
            raise MCPClientError("MCP manager not initialized")
        return self.kom_client
    
    async def execute_parallel_query(
        self,
        k8s_queries: List[Tuple[str, Dict[str, Any]]],
        kom_queries: List[Tuple[str, Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """병렬 MCP 쿼리 실행"""
        
        tasks = []
        
        # Kubernetes MCP 쿼리
        for tool_name, params in k8s_queries:
            task = asyncio.create_task(
                self._execute_k8s_query(tool_name, params),
                name=f"k8s_{tool_name}"
            )
            tasks.append(task)
        
        # kom MCP 쿼리 (선택적)
        if kom_queries and self._health_status.get("kom", {}).get("status") == "connected":
            for tool_name, params in kom_queries:
                task = asyncio.create_task(
                    self._execute_kom_query(tool_name, params),
                    name=f"kom_{tool_name}"
                )
                tasks.append(task)
        
        # 병렬 실행
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 결과 정리
        organized_results = {
            "kubernetes": {},
            "kom": {},
            "errors": []
        }
        
        for i, result in enumerate(results):
            task_name = tasks[i].get_name()
            
            if isinstance(result, Exception):
                organized_results["errors"].append({
                    "task": task_name,
                    "error": str(result)
                })
            else:
                if task_name.startswith("k8s_"):
                    tool_name = task_name[4:]
                    organized_results["kubernetes"][tool_name] = result
                elif task_name.startswith("kom_"):
                    tool_name = task_name[4:]
                    organized_results["kom"][tool_name] = result
        
        return organized_results
    
    async def _execute_k8s_query(self, tool_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Kubernetes MCP 쿼리 실행"""
        method = getattr(self.kubernetes_client, tool_name, None)
        if not method:
            raise AttributeError(f"Unknown kubernetes tool: {tool_name}")
        
        return await method(**params)
    
    async def _execute_kom_query(self, tool_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """kom MCP 쿼리 실행"""
        return await self.kom_client.execute_kom_tool(tool_name, params)
```

---

## 4. 모범 사례

### 4.1 MCP 클라이언트 설계 원칙

#### **SOLID 원칙 적용**
```python
# 1. Single Responsibility Principle
class KubernetesMCPClient:
    """kubernetes-mcp-server와의 통신만 담당"""
    pass

class KomMCPClient:
    """kom-mcp-server와의 통신만 담당"""
    pass

# 2. Open/Closed Principle  
class BaseMCPClient(ABC):
    """MCP 클라이언트 기본 클래스"""
    
    @abstractmethod
    async def test_connection(self) -> Dict[str, Any]:
        pass
    
    @abstractmethod
    async def execute_tool(self, tool_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        pass

# 3. Liskov Substitution Principle
# 모든 MCP 클라이언트는 BaseMCPClient를 상속하고 동일한 인터페이스 제공

# 4. Interface Segregation Principle
class MCPHealthChecker(Protocol):
    async def health_check(self) -> Dict[str, Any]: ...

class MCPToolExecutor(Protocol):
    async def execute_tool(self, tool_name: str, params: Dict[str, Any]) -> Dict[str, Any]: ...

# 5. Dependency Inversion Principle
class Agent:
    def __init__(self, mcp_manager: MCPClientManager):
        self.mcp_manager = mcp_manager  # 인터페이스에 의존
```

#### **에러 처리 모범 사례**
```python
# 구체적이고 처리 가능한 예외 정의
class MCPConnectionError(MCPClientError):
    """MCP 서버 연결 실패"""
    pass

class MCPTimeoutError(MCPClientError):
    """MCP 요청 타임아웃"""
    pass

class MCPAuthenticationError(MCPClientError):
    """MCP 인증 실패"""
    pass

# 에러 컨텍스트 제공
try:
    result = await mcp_client.list_pods("production")
except MCPConnectionError as e:
    logger.error(
        "MCP connection failed",
        namespace="production",
        mcp_server="kubernetes-mcp-server",
        error=str(e),
        suggestion="Check MCP server status and network connectivity"
    )
    # 폴백 로직 또는 캐시된 데이터 사용
    result = await self.get_cached_pods("production")
```

#### **로깅 및 모니터링 패턴**
```python
# 구조화된 로깅
@log_execution_time(logger)
async def execute_mcp_tool(self, tool_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """MCP 도구 실행 (로깅 포함)"""
    
    logger.info(
        "MCP tool execution started",
        tool_name=tool_name,
        params=params,
        mcp_server=self.server_name
    )
    
    try:
        result = await self._raw_execute_tool(tool_name, params)
        
        logger.info(
            "MCP tool execution succeeded",
            tool_name=tool_name,
            result_size=len(str(result)),
            mcp_server=self.server_name
        )
        
        return result
        
    except Exception as e:
        logger.error(
            "MCP tool execution failed",
            tool_name=tool_name,
            params=params,
            mcp_server=self.server_name,
            error=str(e),
            error_type=type(e).__name__
        )
        raise

# 메트릭 수집
class MCPMetricsCollector:
    def __init__(self):
        self.request_count = Counter('mcp_requests_total', ['server', 'tool', 'status'])
        self.request_duration = Histogram('mcp_request_duration_seconds', ['server', 'tool'])
        self.error_count = Counter('mcp_errors_total', ['server', 'tool', 'error_type'])
    
    def record_request(self, server: str, tool: str, duration: float, status: str):
        self.request_count.labels(server=server, tool=tool, status=status).inc()
        self.request_duration.labels(server=server, tool=tool).observe(duration)
    
    def record_error(self, server: str, tool: str, error_type: str):
        self.error_count.labels(server=server, tool=tool, error_type=error_type).inc()
```

### 4.2 성능 최적화 패턴

#### **배치 처리 패턴**
```python
class BatchMCPProcessor:
    """MCP 요청 배치 처리"""
    
    async def execute_batch_queries(
        self,
        queries: List[Tuple[str, str, Dict[str, Any]]]  # (server, tool, params)
    ) -> List[Dict[str, Any]]:
        """배치 쿼리 실행"""
        
        # 서버별로 쿼리 그룹화
        grouped_queries = defaultdict(list)
        for server, tool, params in queries:
            grouped_queries[server].append((tool, params))
        
        # 서버별 병렬 실행
        tasks = []
        for server, server_queries in grouped_queries.items():
            task = asyncio.create_task(
                self._execute_server_batch(server, server_queries)
            )
            tasks.append(task)
        
        # 결과 수집
        batch_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 결과 정리 및 반환
        return self._organize_batch_results(batch_results)
```

#### **연결 풀링 패턴**
```python
class MCPConnectionPool:
    """MCP 연결 풀 관리"""
    
    def __init__(self, max_concurrent_connections: int = 10):
        self.semaphore = asyncio.Semaphore(max_concurrent_connections)
        self.active_connections = 0
    
    async def execute_with_pool(self, operation: Callable) -> Any:
        """연결 풀을 사용한 작업 실행"""
        async with self.semaphore:
            self.active_connections += 1
            try:
                return await operation()
            finally:
                self.active_connections -= 1
```

---

## 5. 테스트 패턴

### 5.1 MCP 클라이언트 테스트

#### **단위 테스트 패턴**
```python
# MCP 클라이언트 테스트
import pytest
from unittest.mock import AsyncMock, patch

class TestKubernetesMCPClient:
    
    @pytest.fixture
    async def mcp_client(self):
        """MCP 클라이언트 픽스처"""
        client = KubernetesMCPClient()
        # Mock 설정으로 실제 MCP 서버 없이 테스트
        return client
    
    @pytest.mark.asyncio
    async def test_list_pods_success(self, mcp_client):
        """Pod 목록 조회 성공 테스트"""
        
        # Mock 응답 설정
        mock_response = {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {
                "content": [
                    {"name": "test-pod", "status": "Running"}
                ]
            }
        }
        
        with patch.object(mcp_client, '_send_mcp_request', return_value=mock_response):
            result = await mcp_client.list_pods("default")
            
            assert result["status"] == "success"
            assert result["namespace"] == "default"
            assert len(result["pods"]) == 1
    
    @pytest.mark.asyncio
    async def test_connection_timeout(self, mcp_client):
        """연결 타임아웃 테스트"""
        
        with patch.object(mcp_client, '_send_mcp_request', side_effect=asyncio.TimeoutError):
            with pytest.raises(MCPTimeoutError):
                await mcp_client.list_pods("default")
    
    @pytest.mark.asyncio
    async def test_retry_mechanism(self, mcp_client):
        """재시도 메커니즘 테스트"""
        
        call_count = 0
        async def mock_request(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise MCPConnectionError("Connection failed")
            return {"jsonrpc": "2.0", "id": 1, "result": {"content": []}}
        
        with patch.object(mcp_client, '_send_mcp_request', side_effect=mock_request):
            result = await mcp_client.list_pods("default")
            
            assert call_count == 3  # 2회 재시도 후 성공
            assert result["status"] == "success"
```

#### **통합 테스트 패턴**
```python
class TestMCPIntegration:
    """MCP 통합 테스트"""
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_dual_mcp_workflow(self):
        """듀얼 MCP 워크플로우 테스트"""
        
        mcp_manager = MCPClientManager()
        await mcp_manager.initialize()
        
        # 1. 기본 데이터 수집 (kubernetes-mcp-server)
        k8s_client = mcp_manager.get_kubernetes_client()
        pods_result = await k8s_client.list_pods("default")
        
        assert pods_result["status"] == "success"
        
        # 2. 고급 분석 (kom-mcp-server, 사용 가능한 경우)
        try:
            kom_client = mcp_manager.get_kom_client()
            analysis_result = await kom_client.multi_cluster_analysis()
            
            # kom 서버가 사용 가능한 경우 결과 검증
            if analysis_result["status"] == "success":
                assert "analysis" in analysis_result
        except Exception:
            # kom 서버가 사용 불가능한 경우 스킵
            pytest.skip("kom MCP server not available")
    
    @pytest.mark.integration
    async def test_mcp_error_recovery(self):
        """MCP 에러 복구 테스트"""
        
        # 일시적으로 잘못된 설정으로 클라이언트 생성
        client = KubernetesMCPClient()
        client.node_path = "/invalid/path"
        
        # 에러 발생 확인
        with pytest.raises(MCPClientError):
            await client.test_connection()
        
        # 올바른 설정으로 복구
        client._load_mcp_config()
        
        # 연결 성공 확인
        result = await client.test_connection()
        assert result["status"] == "connected"
```

---

## 6. 모니터링 및 관찰성

### 6.1 MCP 메트릭

#### **핵심 메트릭**
```yaml
MCP 성능 메트릭:
  - mcp_request_duration_seconds: MCP 요청 응답 시간
  - mcp_requests_total: 총 MCP 요청 수
  - mcp_errors_total: MCP 에러 수
  - mcp_cache_hit_ratio: 캐시 적중률
  - mcp_active_connections: 활성 MCP 연결 수

MCP 신뢰성 메트릭:
  - mcp_server_uptime: MCP 서버 가동 시간
  - mcp_connection_failures: 연결 실패 수
  - mcp_retry_attempts: 재시도 횟수
  - mcp_timeout_rate: 타임아웃 비율
```

#### **Prometheus 메트릭 수집**
```python
from prometheus_client import Counter, Histogram, Gauge

class MCPMetrics:
    """MCP 메트릭 수집기"""
    
    def __init__(self):
        self.request_duration = Histogram(
            'mcp_request_duration_seconds',
            'MCP request duration',
            ['server', 'tool', 'status']
        )
        
        self.request_count = Counter(
            'mcp_requests_total',
            'Total MCP requests',
            ['server', 'tool', 'status']
        )
        
        self.error_count = Counter(
            'mcp_errors_total',
            'Total MCP errors',
            ['server', 'tool', 'error_type']
        )
        
        self.active_connections = Gauge(
            'mcp_active_connections',
            'Active MCP connections',
            ['server']
        )
        
        self.cache_hit_ratio = Gauge(
            'mcp_cache_hit_ratio',
            'MCP cache hit ratio',
            ['cache_type']
        )
```

### 6.2 분산 추적

#### **OpenTelemetry 통합**
```python
from opentelemetry import trace
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

class MCPTracing:
    """MCP 분산 추적"""
    
    def __init__(self):
        trace.set_tracer_provider(TracerProvider())
        tracer = trace.get_tracer(__name__)
        
        jaeger_exporter = JaegerExporter(
            agent_host_name="localhost",
            agent_port=6831,
        )
        
        span_processor = BatchSpanProcessor(jaeger_exporter)
        trace.get_tracer_provider().add_span_processor(span_processor)
    
    async def trace_mcp_call(
        self,
        server_name: str,
        tool_name: str,
        params: Dict[str, Any],
        operation_func: Callable
    ) -> Any:
        """MCP 호출 추적"""
        
        tracer = trace.get_tracer(__name__)
        
        with tracer.start_as_current_span(f"mcp_call_{tool_name}") as span:
            span.set_attributes({
                "mcp.server": server_name,
                "mcp.tool": tool_name,
                "mcp.params": json.dumps(params),
            })
            
            try:
                result = await operation_func()
                span.set_attribute("mcp.status", "success")
                return result
                
            except Exception as e:
                span.set_attribute("mcp.status", "error")
                span.set_attribute("mcp.error", str(e))
                raise
```

---

## 다음 단계

MCP 패턴을 이해했다면, 다음으로 보안 고려사항을 살펴보세요.

**[보안 고려사항 →](05-security-considerations.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-05 (kom MCP 서버 통합 완료)
- **버전**: v2.0 (듀얼 MCP 아키텍처)
- **주요 내용**: stdio 모드 통신, 에러 처리 패턴, 캐싱 전략, 통합 패턴
- **kom MCP 지원**: v0.0.1 (50개 DevOps 도구)
- **kubernetes-mcp-server**: v2.7.0 (21개 kubectl 도구)
- **대상 독자**: 시스템 아키텍트, 백엔드 개발자, DevOps 엔지니어
- **필수 배경 지식**: MCP(Model Context Protocol), 비동기 프로그래밍, Kubernetes
- **예상 읽기 시간**: 25분