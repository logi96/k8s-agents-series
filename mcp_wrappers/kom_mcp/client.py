"""KOM MCP Client for K8s Operations Management.

KOM (Kubernetes Operations Management) MCP 서버와 통신하여
다중 클러스터 관리, kubectl 작업, DevOps 도구 통합을 수행하는 클라이언트입니다.

KOM MCP Server는 50개 이상의 DevOps 도구와 kubectl 명령어를 지원합니다.
"""

import asyncio
import json
import logging
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional
import aiohttp

logger = logging.getLogger(__name__)


@dataclass
class KOMClusterInfo:
    """클러스터 정보"""
    cluster_name: str
    status: str
    nodes_count: int
    pods_count: int
    namespaces_count: int
    version: str
    provider: str
    region: str
    last_updated: str


@dataclass
class KOMCommandResult:
    """kubectl 명령어 실행 결과"""
    command: str
    success: bool
    output: str
    error: Optional[str] = None
    exit_code: int = 0
    execution_time_ms: float = 0.0
    cluster: str = "default"
    timestamp: str = ""

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()


@dataclass
class KOMResourceInfo:
    """K8s 리소스 정보"""
    kind: str
    name: str
    namespace: str
    status: str
    age: str
    labels: Dict[str, str]
    annotations: Dict[str, str]
    ready: bool = True
    cluster: str = "default"


@dataclass
class KOMMetricsResult:
    """클러스터 메트릭 결과"""
    cluster_name: str
    cpu_usage_percent: float
    memory_usage_percent: float
    disk_usage_percent: float
    network_io_bytes: int
    pod_count: int
    node_count: int
    timestamp: str


class KomMCPClient:
    """KOM MCP 서버 클라이언트
    
    50개 이상의 DevOps 도구와 kubectl 명령어를 지원하는
    Kubernetes Operations Management 클라이언트입니다.
    """
    
    def __init__(self, base_url: str = "http://localhost:8081"):
        """
        Initialize KOM MCP client.
        
        Args:
            base_url: KOM MCP 서버의 기본 URL
        """
        self.base_url = base_url.rstrip('/')
        self.session: Optional[aiohttp.ClientSession] = None
        self.timeout = aiohttp.ClientTimeout(total=300)  # 5분 타임아웃
        self.default_cluster = "default"
        
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession(timeout=self.timeout)
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    async def _call_mcp_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """MCP 도구 호출"""
        if not self.session:
            raise RuntimeError("Client session not initialized. Use async context manager.")
            
        payload = {
            "jsonrpc": "2.0",
            "id": f"{tool_name}_{datetime.now().isoformat()}",
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": parameters
            }
        }
        
        try:
            async with self.session.post(
                f"{self.base_url}/mcp", 
                json=payload,
                headers={"Content-Type": "application/json"}
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"MCP call failed: {response.status} - {error_text}")
                
                result = await response.json()
                
                if "error" in result:
                    raise Exception(f"MCP tool error: {result['error']}")
                    
                return result.get("result", {})
                
        except asyncio.TimeoutError:
            raise Exception(f"MCP call to {tool_name} timed out")
        except Exception as e:
            logger.error(f"MCP call failed for {tool_name}: {str(e)}")
            raise
    
    async def execute_kubectl(
        self, 
        command: str, 
        cluster: str = None,
        namespace: str = None
    ) -> KOMCommandResult:
        """
        kubectl 명령어 실행.
        
        Args:
            command: kubectl 명령어 (예: "get pods", "describe node")
            cluster: 대상 클러스터 (선택사항)
            namespace: 대상 네임스페이스 (선택사항)
            
        Returns:
            KOMCommandResult: 명령어 실행 결과
        """
        cluster = cluster or self.default_cluster
        logger.info(f"Executing kubectl command: {command} on cluster {cluster}")
        
        parameters = {
            "command": command,
            "cluster": cluster
        }
        if namespace:
            parameters["namespace"] = namespace
            
        try:
            result = await self._call_mcp_tool("kubectl_exec", parameters)
            
            return KOMCommandResult(
                command=command,
                success=result.get("success", False),
                output=result.get("output", ""),
                error=result.get("error"),
                exit_code=result.get("exit_code", 0),
                execution_time_ms=result.get("execution_time", 0.0),
                cluster=cluster,
                timestamp=datetime.now().isoformat()
            )
            
        except Exception as e:
            logger.error(f"kubectl command failed: {str(e)}")
            return KOMCommandResult(
                command=command,
                success=False,
                output="",
                error=str(e),
                exit_code=1,
                cluster=cluster
            )
    
    async def get_cluster_info(self, cluster: str = None) -> KOMClusterInfo:
        """
        클러스터 정보 조회.
        
        Args:
            cluster: 대상 클러스터
            
        Returns:
            KOMClusterInfo: 클러스터 정보
        """
        cluster = cluster or self.default_cluster
        logger.info(f"Getting cluster info for {cluster}")
        
        parameters = {"cluster": cluster}
        
        try:
            result = await self._call_mcp_tool("get_cluster_info", parameters)
            
            return KOMClusterInfo(
                cluster_name=cluster,
                status=result.get("status", "unknown"),
                nodes_count=result.get("nodes_count", 0),
                pods_count=result.get("pods_count", 0),
                namespaces_count=result.get("namespaces_count", 0),
                version=result.get("version", "unknown"),
                provider=result.get("provider", "unknown"),
                region=result.get("region", "unknown"),
                last_updated=datetime.now().isoformat()
            )
            
        except Exception as e:
            logger.error(f"Failed to get cluster info: {str(e)}")
            raise Exception(f"클러스터 정보 조회 실패: {str(e)}")
    
    async def get_resources(
        self, 
        resource_type: str, 
        namespace: str = None, 
        cluster: str = None
    ) -> List[KOMResourceInfo]:
        """
        K8s 리소스 목록 조회.
        
        Args:
            resource_type: 리소스 타입 (pods, services, deployments 등)
            namespace: 네임스페이스 (선택사항)
            cluster: 클러스터 (선택사항)
            
        Returns:
            List[KOMResourceInfo]: 리소스 정보 목록
        """
        cluster = cluster or self.default_cluster
        logger.info(f"Getting {resource_type} resources from {cluster}")
        
        parameters = {
            "resource_type": resource_type,
            "cluster": cluster
        }
        if namespace:
            parameters["namespace"] = namespace
            
        try:
            result = await self._call_mcp_tool("get_resources", parameters)
            
            resources = []
            for item in result.get("resources", []):
                resources.append(KOMResourceInfo(
                    kind=item.get("kind", resource_type),
                    name=item.get("name", "unknown"),
                    namespace=item.get("namespace", namespace or "default"),
                    status=item.get("status", "unknown"),
                    age=item.get("age", "unknown"),
                    labels=item.get("labels", {}),
                    annotations=item.get("annotations", {}),
                    ready=item.get("ready", True),
                    cluster=cluster
                ))
            
            return resources
            
        except Exception as e:
            logger.error(f"Failed to get resources: {str(e)}")
            raise Exception(f"리소스 조회 실패: {str(e)}")
    
    async def get_cluster_metrics(self, cluster: str = None) -> KOMMetricsResult:
        """
        클러스터 메트릭 조회.
        
        Args:
            cluster: 대상 클러스터
            
        Returns:
            KOMMetricsResult: 클러스터 메트릭
        """
        cluster = cluster or self.default_cluster
        logger.info(f"Getting cluster metrics for {cluster}")
        
        parameters = {"cluster": cluster}
        
        try:
            result = await self._call_mcp_tool("get_cluster_metrics", parameters)
            
            return KOMMetricsResult(
                cluster_name=cluster,
                cpu_usage_percent=result.get("cpu_usage_percent", 0.0),
                memory_usage_percent=result.get("memory_usage_percent", 0.0),
                disk_usage_percent=result.get("disk_usage_percent", 0.0),
                network_io_bytes=result.get("network_io_bytes", 0),
                pod_count=result.get("pod_count", 0),
                node_count=result.get("node_count", 0),
                timestamp=datetime.now().isoformat()
            )
            
        except Exception as e:
            logger.error(f"Failed to get cluster metrics: {str(e)}")
            raise Exception(f"클러스터 메트릭 조회 실패: {str(e)}")
    
    async def apply_manifest(
        self, 
        manifest: str, 
        cluster: str = None,
        namespace: str = None,
        dry_run: bool = False
    ) -> KOMCommandResult:
        """
        K8s 매니페스트 적용.
        
        Args:
            manifest: YAML 매니페스트 내용
            cluster: 대상 클러스터
            namespace: 대상 네임스페이스
            dry_run: 드라이런 모드
            
        Returns:
            KOMCommandResult: 적용 결과
        """
        cluster = cluster or self.default_cluster
        logger.info(f"Applying manifest to {cluster} (dry_run={dry_run})")
        
        parameters = {
            "manifest": manifest,
            "cluster": cluster,
            "dry_run": dry_run
        }
        if namespace:
            parameters["namespace"] = namespace
            
        try:
            result = await self._call_mcp_tool("apply_manifest", parameters)
            
            return KOMCommandResult(
                command="kubectl apply",
                success=result.get("success", False),
                output=result.get("output", ""),
                error=result.get("error"),
                exit_code=result.get("exit_code", 0),
                execution_time_ms=result.get("execution_time", 0.0),
                cluster=cluster
            )
            
        except Exception as e:
            logger.error(f"Manifest apply failed: {str(e)}")
            return KOMCommandResult(
                command="kubectl apply",
                success=False,
                output="",
                error=str(e),
                exit_code=1,
                cluster=cluster
            )
    
    async def scale_deployment(
        self, 
        deployment: str, 
        replicas: int, 
        namespace: str = "default",
        cluster: str = None
    ) -> KOMCommandResult:
        """
        디플로이먼트 스케일링.
        
        Args:
            deployment: 디플로이먼트 이름
            replicas: 목표 레플리카 수
            namespace: 네임스페이스
            cluster: 클러스터
            
        Returns:
            KOMCommandResult: 스케일링 결과
        """
        cluster = cluster or self.default_cluster
        logger.info(f"Scaling deployment {deployment} to {replicas} replicas")
        
        parameters = {
            "deployment": deployment,
            "replicas": replicas,
            "namespace": namespace,
            "cluster": cluster
        }
        
        try:
            result = await self._call_mcp_tool("scale_deployment", parameters)
            
            return KOMCommandResult(
                command=f"kubectl scale deployment {deployment} --replicas={replicas}",
                success=result.get("success", False),
                output=result.get("output", ""),
                error=result.get("error"),
                exit_code=result.get("exit_code", 0),
                execution_time_ms=result.get("execution_time", 0.0),
                cluster=cluster
            )
            
        except Exception as e:
            logger.error(f"Deployment scaling failed: {str(e)}")
            return KOMCommandResult(
                command=f"kubectl scale deployment {deployment} --replicas={replicas}",
                success=False,
                output="",
                error=str(e),
                exit_code=1,
                cluster=cluster
            )
    
    async def delete_resource(
        self, 
        resource_type: str, 
        name: str, 
        namespace: str = "default",
        cluster: str = None,
        force: bool = False
    ) -> KOMCommandResult:
        """
        K8s 리소스 삭제.
        
        Args:
            resource_type: 리소스 타입
            name: 리소스 이름
            namespace: 네임스페이스
            cluster: 클러스터
            force: 강제 삭제 여부
            
        Returns:
            KOMCommandResult: 삭제 결과
        """
        cluster = cluster or self.default_cluster
        logger.info(f"Deleting {resource_type}/{name} from {namespace}")
        
        parameters = {
            "resource_type": resource_type,
            "name": name,
            "namespace": namespace,
            "cluster": cluster,
            "force": force
        }
        
        try:
            result = await self._call_mcp_tool("delete_resource", parameters)
            
            command = f"kubectl delete {resource_type} {name}"
            if force:
                command += " --force --grace-period=0"
                
            return KOMCommandResult(
                command=command,
                success=result.get("success", False),
                output=result.get("output", ""),
                error=result.get("error"),
                exit_code=result.get("exit_code", 0),
                execution_time_ms=result.get("execution_time", 0.0),
                cluster=cluster
            )
            
        except Exception as e:
            logger.error(f"Resource deletion failed: {str(e)}")
            return KOMCommandResult(
                command=f"kubectl delete {resource_type} {name}",
                success=False,
                output="",
                error=str(e),
                exit_code=1,
                cluster=cluster
            )
    
    async def get_logs(
        self, 
        pod: str, 
        namespace: str = "default",
        cluster: str = None,
        container: str = None,
        lines: int = 100
    ) -> KOMCommandResult:
        """
        Pod 로그 조회.
        
        Args:
            pod: Pod 이름
            namespace: 네임스페이스
            cluster: 클러스터
            container: 컨테이너 이름 (선택사항)
            lines: 조회할 라인 수
            
        Returns:
            KOMCommandResult: 로그 조회 결과
        """
        cluster = cluster or self.default_cluster
        logger.info(f"Getting logs for pod {pod}")
        
        parameters = {
            "pod": pod,
            "namespace": namespace,
            "cluster": cluster,
            "lines": lines
        }
        if container:
            parameters["container"] = container
            
        try:
            result = await self._call_mcp_tool("get_logs", parameters)
            
            command = f"kubectl logs {pod} --tail={lines}"
            if container:
                command += f" -c {container}"
                
            return KOMCommandResult(
                command=command,
                success=result.get("success", False),
                output=result.get("output", ""),
                error=result.get("error"),
                exit_code=result.get("exit_code", 0),
                execution_time_ms=result.get("execution_time", 0.0),
                cluster=cluster
            )
            
        except Exception as e:
            logger.error(f"Log retrieval failed: {str(e)}")
            return KOMCommandResult(
                command=f"kubectl logs {pod}",
                success=False,
                output="",
                error=str(e),
                exit_code=1,
                cluster=cluster
            )
    
    async def port_forward(
        self, 
        resource: str, 
        local_port: int, 
        remote_port: int,
        namespace: str = "default",
        cluster: str = None
    ) -> Dict[str, Any]:
        """
        포트 포워딩 시작.
        
        Args:
            resource: 리소스 (pod/service name)
            local_port: 로컬 포트
            remote_port: 원격 포트
            namespace: 네임스페이스
            cluster: 클러스터
            
        Returns:
            Dict: 포트 포워딩 정보
        """
        cluster = cluster or self.default_cluster
        logger.info(f"Port forwarding {resource}:{remote_port} -> {local_port}")
        
        parameters = {
            "resource": resource,
            "local_port": local_port,
            "remote_port": remote_port,
            "namespace": namespace,
            "cluster": cluster
        }
        
        try:
            result = await self._call_mcp_tool("port_forward", parameters)
            return result
            
        except Exception as e:
            logger.error(f"Port forwarding failed: {str(e)}")
            raise Exception(f"포트 포워딩 실패: {str(e)}")
    
    async def health_check(self) -> Dict[str, Any]:
        """KOM MCP 서버 헬스체크"""
        try:
            if not self.session:
                self.session = aiohttp.ClientSession(timeout=self.timeout)
                
            async with self.session.get(f"{self.base_url}/health") as response:
                if response.status == 200:
                    health_data = await response.json()
                    return {
                        "status": "healthy",
                        "server": "kom-mcp",
                        "version": health_data.get("version", "unknown"),
                        "uptime": health_data.get("uptime", 0),
                        "clusters_connected": health_data.get("clusters_connected", 0),
                        "tools_available": health_data.get("tools_available", 0),
                        "timestamp": datetime.now().isoformat()
                    }
                else:
                    return {
                        "status": "unhealthy", 
                        "error": f"HTTP {response.status}",
                        "timestamp": datetime.now().isoformat()
                    }
                    
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def list_available_tools(self) -> List[str]:
        """사용 가능한 MCP 도구 목록 조회"""
        try:
            result = await self._call_mcp_tool("list_tools", {})
            return result.get("tools", [])
        except Exception as e:
            logger.error(f"Failed to list tools: {str(e)}")
            return []
    
    async def get_cluster_events(
        self, 
        cluster: str = None,
        namespace: str = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """클러스터 이벤트 조회"""
        cluster = cluster or self.default_cluster
        
        parameters = {
            "cluster": cluster,
            "limit": limit
        }
        if namespace:
            parameters["namespace"] = namespace
            
        try:
            result = await self._call_mcp_tool("get_events", parameters)
            return result.get("events", [])
        except Exception as e:
            logger.error(f"Failed to get events: {str(e)}")
            return []


# 편의를 위한 함수들
async def quick_kubectl(command: str, cluster: str = None) -> Dict[str, Any]:
    """빠른 kubectl 명령어 실행"""
    async with KomMCPClient() as client:
        result = await client.execute_kubectl(command, cluster)
        return asdict(result)


async def quick_cluster_info(cluster: str = None) -> Dict[str, Any]:
    """빠른 클러스터 정보 조회"""
    async with KomMCPClient() as client:
        result = await client.get_cluster_info(cluster)
        return asdict(result)


async def quick_get_pods(namespace: str = None, cluster: str = None) -> List[Dict[str, Any]]:
    """빠른 Pod 목록 조회"""
    async with KomMCPClient() as client:
        resources = await client.get_resources("pods", namespace, cluster)
        return [asdict(resource) for resource in resources]