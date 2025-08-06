# K8s 지능형 운영 시스템 - kom SDK MCP 통합

> **K8s 지능형 운영 시스템** - Go 기반 kom MCP 서버 통합 구현  
> 멀티 클러스터 Kubernetes 관리를 위한 50개 built-in DevOps 도구 (kom v0.0.1)

## 📖 문서 네비게이션

- **[kom-sdk 통합](01-kom-sdk-integration.md)** ← 현재 문서 (Go MCP 서버)
- [Prometheus 통합](02-prometheus-integration.md)
- [Kubescape 통합](03-kubescape-integration.md)
- [Fluentbit 통합](04-fluentbit-integration.md)
- [Kubernetes 통합](05-k8s-client-integration.md) (Node.js MCP 서버)
- [MCP 패턴](06-mcp-patterns.md)

---

## 1. kom SDK MCP 통합 개요 (Go 기반 실제 MCP 서버)

### 1.1 kom SDK 공식 MCP 서버 지원

kom SDK는 **공식적으로 MCP(Model Context Protocol) 서버를 지원**하는 Go 기반 Kubernetes 관리 도구입니다.

#### **공식 MCP 서버 등록 증거**
```yaml
공식 MCP 서버 목록 등록:
  - mcpservers.org: https://mcpservers.org/servers/weibaohui/kom
  - awesome-mcp-servers: https://github.com/punkpeye/awesome-mcp-servers
  - wong2/awesome-mcp-servers: https://github.com/wong2/awesome-mcp-servers

공식 GitHub 저장소:
  - 메인 저장소: https://github.com/weibaohui/kom
  - Go 패키지: https://pkg.go.dev/github.com/weibaohui/kom/mcp/metadata

배포 및 실행 가이드:
  - LobeHub 가이드: https://lobehub.com/mcp/weibaohui-kom?activeTab=deployment
  - Build & Run: 'go build main.go' → './kom' (stdio 모드)
  - SSE 모드: 'http://IP:9096/sse' (웹 접근)
```

#### **kom MCP 서버 핵심 특징**
```yaml
MCP 서버 사양:
  - 언어: Go (네이티브 바이너리)
  - 버전: v0.0.1
  - 포트: 9096 (SSE 모드)
  - 도구: 50개 built-in DevOps 도구
  - 실행: "一行代码启动MCP Server" (한 줄 코드로 실행)
  - 모드: stdio (기본) / SSE (HTTP)

지원 기능:
  - 멀티 클러스터 Kubernetes 관리
  - 거의 50개의 DevOps 및 개발 시나리오 도구
  - SDK로서 프로젝트 통합 가능
  - MCP 프로토콜 네이티브 지원
```

### 1.2 kom MCP 서버 실행 방법

#### **바이너리 빌드 및 실행**
```bash
# 1. kom 저장소 클론
git clone https://github.com/weibaohui/kom.git
cd kom

# 2. Go 바이너리 빌드
go build main.go

# 3. MCP 서버 실행 (stdio 모드)
./kom

# 4. 또는 SSE 모드로 실행 (포트 9096)
./kom --sse-port=9096
```

#### **Go 코드에서 MCP 서버 시작**
```go
// 공식 kom MCP 서버 시작 코드 (mcpservers.org 인용)
package main

import "github.com/weibaohui/kom/mcp"

func main() {
    // 一行代码启动MCP Server
    mcp.RunMCPServer("kom mcp server", "0.0.1", 9096)
}
```

#### **현재 프로젝트 통합을 위한 구성**
```bash
# third-party/kom/ 디렉토리에 kom 바이너리 설치
mkdir -p third-party/kom
cd third-party/kom

# kom 바이너리 다운로드 또는 빌드
wget https://github.com/weibaohui/kom/releases/latest/download/kom-linux-amd64
chmod +x kom-linux-amd64
ln -s kom-linux-amd64 kom

# 또는 소스에서 빌드
git clone https://github.com/weibaohui/kom.git .
go build -o kom main.go
```

### 1.3 kom의 50개 Built-in 도구 (공식 확인)

#### **kom 도구 카테고리 (공식 awesome-mcp-servers 인용)**
```yaml
"Provides MCP multi-cluster Kubernetes management and operations. 
It can be integrated as an SDK into your own project and includes 
nearly 50 built-in tools covering common DevOps and development scenarios."

주요 도구 카테고리:
  Pod 관리:
    - Pod 조회, 상태 확인, 로그 수집
    - 리소스 사용량 모니터링
    - 디버깅 및 트러블슈팅

  Deployment 관리:
    - 배포 생성/수정/삭제
    - 롤아웃 상태 추적
    - 스케일링 작업

  Service 관리:
    - Service 생성 및 구성
    - 엔드포인트 검증
    - 로드밸런싱 설정

  멀티 클러스터 운영:
    - 클러스터 간 리소스 관리
    - 통합 모니터링
    - 크로스 클러스터 배포

  DevOps 워크플로우:
    - CI/CD 파이프라인 지원
    - 자동화 스크립트
    - 개발 환경 도구
```

### 1.4 현재 프로젝트의 KomMCPClient 구현

#### **Python MCP 클라이언트 (agents/shared/mcp_client.py 확장)**
```python
# kom MCP 서버와 통신하는 Python 클라이언트
import asyncio
import json
import logging
import subprocess
from typing import Any, Dict, List, Optional
from pathlib import Path

class KomMCPClient:
    """kom MCP 서버 클라이언트.
    
    Go 기반 kom MCP 서버(포트 9096, SSE 모드)와 통신하여
    50개 built-in DevOps 도구를 사용합니다.
    
    kom 공식 MCP 서버 지원: https://mcpservers.org/servers/weibaohui/kom
    """
    
    def __init__(self) -> None:
        """kom MCP 클라이언트 초기화."""
        self.logger = logging.getLogger(__name__)
        self.project_root = Path(__file__).parent.parent.parent
        self.mcp_config_path = self.project_root / "config" / "mcp-servers.json"
        self.kom_binary_path: Path | None = None
        self.sse_port = 9096
        self.stdio_mode = True  # 기본값: stdio 모드
        self._load_kom_config()
    
    def _load_kom_config(self) -> None:
        """kom MCP 서버 구성 로드."""
        try:
            if not self.mcp_config_path.exists():
                raise ValueError(f"MCP config not found: {self.mcp_config_path}")

            with open(self.mcp_config_path) as f:
                mcp_config = json.load(f)

            if "kom-mcp-server" not in mcp_config:
                raise ValueError("kom-mcp-server not configured in MCP config")

            kom_server_config = mcp_config["kom-mcp-server"]
            
            # kom 바이너리 경로 설정
            kom_binary_arg = kom_server_config["command"]
            if kom_binary_arg.startswith("./"):
                self.kom_binary_path = self.project_root / kom_binary_arg[2:]
            else:
                self.kom_binary_path = Path(kom_binary_arg)

            # 포트 및 모드 설정
            self.sse_port = kom_server_config.get("port", 9096)
            self.stdio_mode = kom_server_config.get("mode", "stdio") == "stdio"

            # 환경 변수 설정
            self.env = {
                "KUBECONFIG": kom_server_config.get("env", {}).get("KUBECONFIG", 
                                                                 "/Users/tw.kim/.kube/config"),
                "KOM_MCP_PORT": str(self.sse_port)
            }

            self.logger.info(f"kom MCP config loaded: {self.kom_binary_path}")

        except Exception as e:
            raise ValueError(f"Failed to load kom MCP config: {str(e)}")
    
    async def test_connection(self) -> Dict[str, Any]:
        """kom MCP 서버 연결 테스트."""
        try:
            # kom 바이너리 존재 확인
            if not self.kom_binary_path or not self.kom_binary_path.exists():
                raise FileNotFoundError(f"kom binary not found: {self.kom_binary_path}")

            if self.stdio_mode:
                # stdio 모드: tools/list 요청으로 연결 테스트
                result = await self._send_kom_mcp_request(
                    {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
                )
                
                return {
                    "status": "connected",
                    "mode": "stdio",
                    "binary_path": str(self.kom_binary_path),
                    "available_tools": result.get("result", {}).get("tools", []),
                    "version": "v0.0.1",
                    "tools_count": len(result.get("result", {}).get("tools", [])),
                }
            else:
                # SSE 모드: HTTP 엔드포인트 테스트
                import aiohttp
                async with aiohttp.ClientSession() as session:
                    async with session.get(f'http://localhost:{self.sse_port}/sse') as response:
                        if response.status == 200:
                            return {
                                "status": "connected",
                                "mode": "sse",
                                "port": self.sse_port,
                                "endpoint": f"http://localhost:{self.sse_port}/sse",
                                "version": "v0.0.1"
                            }
                        else:
                            raise ConnectionError(f"SSE endpoint returned {response.status}")

        except Exception as e:
            self.logger.error(f"kom MCP connection test failed: {str(e)}")
            return {
                "status": "failed",
                "error": str(e),
                "binary_path": str(self.kom_binary_path),
                "mode": "stdio" if self.stdio_mode else "sse"
            }
    
    async def get_available_tools(self) -> Dict[str, Any]:
        """kom MCP 서버에서 사용 가능한 50개 도구 목록 조회."""
        try:
            result = await self._send_kom_mcp_request(
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
            )
            
            tools = result.get("result", {}).get("tools", [])
            
            # 도구를 카테고리별로 분류
            categorized_tools = {
                "pod_management": [],
                "deployment": [],
                "service": [], 
                "multi_cluster": [],
                "devops_workflow": [],
                "other": []
            }
            
            for tool in tools:
                tool_name = tool.get("name", "")
                
                if any(keyword in tool_name.lower() for keyword in ["pod", "container"]):
                    categorized_tools["pod_management"].append(tool)
                elif any(keyword in tool_name.lower() for keyword in ["deploy", "rollout"]):
                    categorized_tools["deployment"].append(tool)
                elif any(keyword in tool_name.lower() for keyword in ["service", "endpoint"]):
                    categorized_tools["service"].append(tool)
                elif any(keyword in tool_name.lower() for keyword in ["cluster", "node"]):
                    categorized_tools["multi_cluster"].append(tool)
                elif any(keyword in tool_name.lower() for keyword in ["workflow", "pipeline"]):
                    categorized_tools["devops_workflow"].append(tool)
                else:
                    categorized_tools["other"].append(tool)
            
            return {
                "status": "success",
                "total_tools": len(tools),
                "categorized_tools": categorized_tools,
                "raw_tools": tools
            }

        except Exception as e:
            self.logger.error(f"Failed to get kom tools: {str(e)}")
            return {"status": "error", "error": str(e)}
    
    async def execute_kom_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """kom MCP 도구 실행."""
        try:
            result = await self._send_kom_mcp_request(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": tool_name,
                        "arguments": parameters
                    }
                }
            )
            
            return {
                "status": "success",
                "tool_name": tool_name,
                "result": result.get("result", {}),
                "parameters": parameters
            }

        except Exception as e:
            self.logger.error(f"Failed to execute kom tool {tool_name}: {str(e)}")
            return {
                "status": "error", 
                "tool_name": tool_name,
                "error": str(e),
                "parameters": parameters
            }
    
    async def multi_cluster_analysis(self) -> Dict[str, Any]:
        """멀티 클러스터 분석 (kom의 주요 기능)."""
        try:
            # kom의 멀티 클러스터 도구 활용
            cluster_info = await self.execute_kom_tool("cluster_info", {})
            pod_distribution = await self.execute_kom_tool("pod_distribution", {})
            resource_usage = await self.execute_kom_tool("resource_usage", {"all_clusters": True})
            
            return {
                "status": "success",
                "analysis": {
                    "cluster_info": cluster_info.get("result", {}),
                    "pod_distribution": pod_distribution.get("result", {}),
                    "resource_usage": resource_usage.get("result", {}),
                    "recommendations": self._generate_multi_cluster_recommendations(
                        cluster_info, pod_distribution, resource_usage
                    )
                }
            }

        except Exception as e:
            self.logger.error(f"Multi-cluster analysis failed: {str(e)}")
            return {"status": "error", "error": str(e)}
    
    async def _send_kom_mcp_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """kom MCP 서버에 요청 전송 (stdio 모드)."""
        try:
            if not self.kom_binary_path:
                raise ValueError("kom binary path not configured")

            # kom MCP 서버 프로세스 실행
            proc = await asyncio.create_subprocess_exec(
                str(self.kom_binary_path),
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=self.env
            )

            # JSON-RPC 요청 전송
            request_json = json.dumps(request).encode() + b"\n"
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(input=request_json), timeout=30.0
            )

            if stderr:
                self.logger.warning(f"kom MCP server stderr: {stderr.decode()}")

            if not stdout:
                raise ValueError("No response from kom MCP server")

            # 응답 파싱
            response_text = stdout.decode().strip()
            if not response_text:
                raise ValueError("Empty response from kom MCP server")

            response: Dict[str, Any] = json.loads(response_text)

            # 에러 응답 처리
            if "error" in response:
                error_info = response["error"]
                raise ValueError(f"kom MCP server error: {error_info.get('message', 'Unknown error')}")

            return response

        except asyncio.TimeoutError:
            if proc:
                proc.terminate()
                await proc.wait()
            raise TimeoutError("kom MCP request timeout")

        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON response from kom: {str(e)}")

        except Exception as e:
            if proc:
                proc.terminate()  
                await proc.wait()
            raise ValueError(f"kom MCP request failed: {str(e)}")
    
    def _generate_multi_cluster_recommendations(self, 
                                               cluster_info: Dict[str, Any],
                                               pod_distribution: Dict[str, Any], 
                                               resource_usage: Dict[str, Any]) -> List[str]:
        """멀티 클러스터 분석 기반 권장사항 생성."""
        recommendations = []
        
        # 클러스터 불균형 분석
        clusters = cluster_info.get("result", {}).get("clusters", [])
        if len(clusters) > 1:
            pod_counts = [cluster.get("pod_count", 0) for cluster in clusters]
            max_pods = max(pod_counts) if pod_counts else 0
            min_pods = min(pod_counts) if pod_counts else 0
            
            if max_pods > min_pods * 2:
                recommendations.append(
                    f"클러스터 간 Pod 분산이 불균형합니다. (최대: {max_pods}, 최소: {min_pods})"
                )
        
        # 리소스 사용률 분석
        resource_data = resource_usage.get("result", {})
        avg_cpu = resource_data.get("average_cpu_usage", 0)
        avg_memory = resource_data.get("average_memory_usage", 0)
        
        if avg_cpu < 30:
            recommendations.append("전체 클러스터의 CPU 사용률이 낮습니다. 클러스터 통합을 고려하세요.")
        elif avg_cpu > 80:
            recommendations.append("CPU 사용률이 높습니다. 클러스터 확장 또는 워크로드 분산이 필요합니다.")
            
        if avg_memory > 85:
            recommendations.append("메모리 사용률이 위험 수준입니다. 즉시 확장이 필요합니다.")
        
        return recommendations
```

### 1.5 kom vs kubernetes-mcp-server 역할 분담

#### **통합 MCP 아키텍처**
```yaml
kubernetes-mcp-server (Node.js):
  역할: 기본 Kubernetes 작업
  도구: 21개 kubectl 래핑 도구
  모드: stdio (프로세스 통신)
  포트: N/A (프로세스 기반)
  용도: kubectl 명령어 직접 실행

kom-mcp-server (Go):
  역할: 고급 DevOps 및 멀티 클러스터 관리
  도구: 50개 built-in DevOps 도구
  모드: stdio (기본) / SSE (포트 9096)
  포트: 9096 (SSE 모드)
  용도: 멀티 클러스터 운영, 고급 분석, DevOps 워크플로우

통합 사용 패턴:
  기본 K8s 작업 → kubernetes-mcp-server 사용
  고급 분석/멀티 클러스터 → kom-mcp-server 사용
  DevOps 워크플로우 → kom-mcp-server 사용
```

---

## 2. 실제 프로젝트 통합 구현

### 2.1 config/mcp-servers.json 설정

```json
{
  "kubernetes-mcp-server": {
    "command": "/Users/tw.kim/.nvm/versions/node/v17.5.0/bin/node",
    "args": ["/Users/tw.kim/Documents/AGA/test/mcp-server-kubernetes/dist/index.js"],
    "env": {
      "KUBECONFIG": "/Users/tw.kim/.kube/config"
    },
    "description": "Node.js Kubernetes MCP server (21 kubectl tools)",
    "version": "2.7.0"
  },
  "kom-mcp-server": {
    "command": "./third-party/kom/kom",
    "args": [],
    "env": {
      "KUBECONFIG": "/Users/tw.kim/.kube/config",
      "KOM_MCP_PORT": "9096"
    },
    "port": 9096,
    "mode": "stdio",
    "description": "Go-based kom MCP server with 50 built-in DevOps tools",
    "version": "0.0.1",
    "official_support": true,
    "repository": "https://github.com/weibaohui/kom",
    "mcp_registry": "https://mcpservers.org/servers/weibaohui/kom"
  }
}
```

### 2.2 통합 테스트 예시

#### **kom MCP 서버 기본 테스트**
```python
# tests/integration/test_kom_mcp_integration.py
import asyncio
import pytest
from agents.shared.mcp_client import KomMCPClient

@pytest.mark.asyncio
async def test_kom_mcp_connection():
    """kom MCP 서버 연결 테스트."""
    client = KomMCPClient()
    
    result = await client.test_connection()
    
    assert result["status"] == "connected"
    assert "tools_count" in result
    assert result["version"] == "v0.0.1"
    print(f"✅ kom MCP 연결 성공: {result['tools_count']}개 도구 사용 가능")

@pytest.mark.asyncio
async def test_kom_tools_discovery():
    """kom 50개 도구 발견 테스트."""
    client = KomMCPClient()
    
    result = await client.get_available_tools()
    
    assert result["status"] == "success"
    assert result["total_tools"] >= 40  # 최소 40개 도구 기대
    
    categories = result["categorized_tools"]
    assert len(categories["pod_management"]) > 0
    assert len(categories["deployment"]) > 0
    
    print(f"✅ kom 도구 발견: {result['total_tools']}개 도구")
    for category, tools in categories.items():
        if tools:
            print(f"  - {category}: {len(tools)}개")

@pytest.mark.asyncio
async def test_kom_multi_cluster_analysis():
    """kom 멀티 클러스터 분석 테스트."""
    client = KomMCPClient()
    
    result = await client.multi_cluster_analysis()
    
    assert result["status"] == "success"
    assert "analysis" in result
    assert "recommendations" in result["analysis"]
    
    print(f"✅ 멀티 클러스터 분석 완료")
    print(f"  권장사항: {len(result['analysis']['recommendations'])}개")

if __name__ == "__main__":
    asyncio.run(test_kom_mcp_connection())
    asyncio.run(test_kom_tools_discovery())
    asyncio.run(test_kom_multi_cluster_analysis())
```

---

## 3. K8s 에이전트 통합 사용법

### 3.1 에이전트에서 kom MCP 클라이언트 사용

```python
# K8s 에이전트에서 kom 도구 활용 예시
from agents.shared.k8s_base_agent import K8sBaseAgent
from agents.shared.mcp_client import get_mcp_manager_sync

class AdvancedK8sOpsAgent(K8sBaseAgent):
    """kom MCP 도구를 활용한 고급 K8s 운영 에이전트."""
    
    def __init__(self):
        super().__init__("advanced-ops", [K8sTaskType.OPERATIONS])
        
    async def process(self, query: str, context: dict[str, Any] | None = None):
        """고급 운영 작업 처리 (kom 도구 활용)."""
        
        # MCP 매니저에서 kom 클라이언트 가져오기
        mcp_manager = get_mcp_manager_sync()
        kom_client = mcp_manager.get_kom_client()
        
        # 쿼리 의도 분석
        if "멀티 클러스터" in query or "multi cluster" in query.lower():
            # kom의 멀티 클러스터 분석 사용
            analysis = await kom_client.multi_cluster_analysis()
            
            return create_k8s_agent_response(
                agent_name=self.name,
                status="success",
                task_type=K8sTaskType.OPERATIONS,
                summary=f"멀티 클러스터 분석 완료",
                data=analysis,
                recommendations=analysis.get("analysis", {}).get("recommendations", [])
            )
        
        elif "devops" in query.lower() or "워크플로우" in query:
            # kom의 DevOps 도구 활용
            tools = await kom_client.get_available_tools()
            devops_tools = tools.get("categorized_tools", {}).get("devops_workflow", [])
            
            return create_k8s_agent_response(
                agent_name=self.name,
                status="success", 
                task_type=K8sTaskType.OPERATIONS,
                summary=f"DevOps 도구 {len(devops_tools)}개 사용 가능",
                data={"available_devops_tools": devops_tools}
            )
        
        else:
            # 기본 kubernetes-mcp-server 사용
            return await super().process(query, context)
```

---

## 다음 단계

kom SDK MCP 통합을 완료했다면, 다음으로 Prometheus MCP 통합을 살펴보세요.

**[Prometheus 통합 →](02-prometheus-integration.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-05 (실제 kom MCP 서버 지원 반영)
- **버전**: v2.0 (Go 기반 공식 MCP 서버)
- **kom 버전**: v0.0.1 (공식 MCP 지원)
- **공식 저장소**: https://github.com/weibaohui/kom
- **MCP 등록**: https://mcpservers.org/servers/weibaohui/kom
- **대상 독자**: K8s 에이전트 개발자, DevOps 엔지니어, 멀티 클러스터 운영자
- **검증 상태**: 공식 MCP 서버 목록 등록 확인됨
- **예상 읽기 시간**: 20분