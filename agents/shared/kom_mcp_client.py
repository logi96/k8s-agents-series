"""kom MCP Client for K8s Agents.

Go 기반 kom MCP 서버와 통신하여 50개 built-in DevOps 도구를 사용합니다.
kom 공식 MCP 서버 지원: https://mcpservers.org/servers/weibaohui/kom
"""

import asyncio
import json
import logging
import os
import subprocess
from pathlib import Path
from typing import Any, Dict, List

from .mcp_errors import (
    MCPClientError,
    MCPErrorType,
    classify_and_create_error_info,
    create_typed_exception,
    get_error_classifier,
)


class KomMCPClient:
    """kom MCP 서버 클라이언트.
    
    Go 기반 kom MCP 서버와 통신하여 50개 built-in DevOps 도구를 사용합니다.
    kom 공식 MCP 서버 지원: https://mcpservers.org/servers/weibaohui/kom
    
    Phase 2.2: Context Manager 패턴으로 지속적 프로세스 관리 구현.
    """
    
    def __init__(self) -> None:
        """kom MCP 클라이언트 초기화.
        
        Phase 2.2: Context Manager 패턴 및 지속적 프로세스 관리 추가.
        """
        self.logger = logging.getLogger(__name__)
        self.project_root = Path(__file__).parent.parent.parent
        self.mcp_config_path = self.project_root / "config" / "mcp-servers.json"
        self.kom_binary_path: Path | None = None
        self.sse_port = 9096
        self.stdio_mode = True
        
        # Phase 2.2: 지속적 프로세스 관리
        self.process: subprocess.Popen | None = None
        self._process_ready = False
        self.request_id_counter = 0
        
        # 재시도 메커니즘 설정 (Go 서버 초기화를 고려하여 증가)
        self.timeout_seconds = 45  # Go 서버 초기화를 고려하여 증가
        self.retry_count = 3
        self.retry_delay = 2.0  # 초기 지연 시간 증가
        self.max_retry_delay = 16.0  # 최대 지연 시간 증가
        
        # 에러 분류기
        self.error_classifier = get_error_classifier()
        
        self._load_kom_config()
    
    def _load_kom_config(self) -> None:
        """kom MCP 서버 구성 로드."""
        try:
            if not self.mcp_config_path.exists():
                error_info = classify_and_create_error_info(
                    f"MCP config not found: {self.mcp_config_path}",
                    context={"operation": "load_kom_config", "config_path": str(self.mcp_config_path)}
                )
                raise create_typed_exception(error_info)

            with open(self.mcp_config_path) as f:
                mcp_config = json.load(f)

            if "kom-mcp-server" not in mcp_config:
                error_info = classify_and_create_error_info(
                    "kom-mcp-server not configured in MCP config",
                    context={"operation": "load_kom_config", "available_servers": list(mcp_config.keys())}
                )
                raise create_typed_exception(error_info)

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
            self.env = os.environ.copy()
            if "env" in kom_server_config:
                self.env.update(kom_server_config["env"])

            self.logger.info(f"kom MCP config loaded: {self.kom_binary_path}")

        except MCPClientError:
            # 이미 분류된 에러는 그대로 재발생
            raise
        except Exception as e:
            error_info = classify_and_create_error_info(
                f"Failed to load kom MCP config: {str(e)}",
                context={"operation": "load_kom_config", "config_path": str(self.mcp_config_path)}
            )
            raise create_typed_exception(error_info)
    
    async def __aenter__(self):
        """Context Manager 진입 - MCP 서버 프로세스 시작."""
        await self._start_server()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context Manager 종료 - MCP 서버 프로세스 종료."""
        await self._stop_server()

    async def _start_server(self) -> None:
        """kom MCP 서버 프로세스 시작 및 초기화."""
        if self.process and self.process.poll() is None:
            return  # 이미 실행 중

        try:
            self.logger.info(f"Starting kom MCP server: {self.kom_binary_path}")
            
            # subprocess.Popen으로 지속적 프로세스 생성
            self.process = subprocess.Popen(
                [str(self.kom_binary_path)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=self.env,
                text=True,  # 텍스트 모드 활성화
                bufsize=0   # 버퍼링 없이 즉시 처리
            )
            
            # MCP 서버 초기화 대기 및 확인
            await self._initialize_server()
            
        except Exception as e:
            error_info = classify_and_create_error_info(
                f"Failed to start kom MCP server: {str(e)}",
                context={"operation": "start_server", "binary_path": str(self.kom_binary_path)}
            )
            raise create_typed_exception(error_info)

    async def _stop_server(self) -> None:
        """kom MCP 서버 프로세스 안전 종료."""
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
            except Exception as e:
                self.logger.warning(f"Error stopping kom MCP server: {e}")
            finally:
                self.process = None
                self._process_ready = False

    async def _initialize_server(self) -> None:
        """kom MCP 서버 초기화 및 준비 상태 확인."""
        init_request = {
            "jsonrpc": "2.0",
            "id": self._next_request_id(),
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "clientInfo": {
                    "name": "kom-python-client",
                    "version": "1.0.0"
                }
            }
        }
        
        # 초기화 요청 전송 및 응답 확인
        response = await self._send_request_to_process(init_request, timeout=30.0)
        if "error" in response:
            raise MCPClientError(f"kom MCP server initialization failed: {response['error']}")
        
        self._process_ready = True
        self.logger.info("kom MCP server initialized successfully")

    def _next_request_id(self) -> int:
        """다음 요청 ID 생성."""
        self.request_id_counter += 1
        return self.request_id_counter

    async def _send_request_to_process(self, request: Dict[str, Any], timeout: float = 30.0) -> Dict[str, Any]:
        """지속적 프로세스에 요청 전송."""
        if not self.process or self.process.poll() is not None:
            raise MCPClientError("kom MCP server process is not running")

        try:
            # 요청 전송
            request_json = json.dumps(request) + "\n"
            self.process.stdin.write(request_json)
            self.process.stdin.flush()  # 즉시 플러시

            self.logger.debug(f"Sent kom MCP request: {request}")

            # 비동기 응답 읽기
            response_line = await asyncio.wait_for(
                self._read_response(),
                timeout=timeout
            )

            response = json.loads(response_line.strip())
            self.logger.debug(f"Received kom MCP response: {response}")

            return response


        except Exception as e:
            error_info = classify_and_create_error_info(
                f"kom MCP communication error: {str(e)}",
                context={"operation": "send_request", "error_type": type(e).__name__}
            )
            raise create_typed_exception(error_info)

    async def _read_response(self) -> str:
        """kom MCP 서버에서 비동기적으로 응답 읽기."""
        if not self.process:
            raise MCPClientError("No active kom MCP server process")
            
        # 비동기적으로 stdout에서 한 줄 읽기
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(None, self.process.stdout.readline)
        
        if not response:
            raise MCPClientError("kom MCP server closed connection")
            
        return response
    
    async def test_connection(self) -> Dict[str, Any]:
        """kom MCP 서버 연결 테스트."""
        try:
            # kom 바이너리 존재 확인
            if not self.kom_binary_path or not self.kom_binary_path.exists():
                error_info = classify_and_create_error_info(
                    f"kom binary not found: {self.kom_binary_path}",
                    context={"operation": "test_connection", "binary_path": str(self.kom_binary_path)}
                )
                raise create_typed_exception(error_info)

            if self.stdio_mode:
                # stdio 모드: tools/list 요청으로 연결 테스트
                result = await self._execute_with_retry(
                    "kom MCP 서버 연결 테스트",
                    self._raw_test_connection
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
                # SSE 모드: HTTP 엔드포인트 테스트 (추후 구현)
                return {
                    "status": "error",
                    "error": "SSE mode not implemented yet",
                    "mode": "sse",
                    "port": self.sse_port
                }

        except MCPClientError:
            # 이미 분류된 에러는 그대로 재발생
            raise
        except Exception as e:
            self.logger.error(f"kom MCP connection test failed: {str(e)}")
            error_info = classify_and_create_error_info(
                str(e),
                context={"operation": "test_connection", "binary_path": str(self.kom_binary_path), "mode": "stdio" if self.stdio_mode else "sse"}
            )
            return {
                "status": "failed",
                "error": str(e),
                "binary_path": str(self.kom_binary_path),
                "mode": "stdio" if self.stdio_mode else "sse"
            }
    
    async def _raw_test_connection(self) -> Dict[str, Any]:
        """실제 연결 테스트 실행 (재시도 로직에서 사용)."""
        return await self._send_kom_mcp_request(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
        )
    
    async def get_available_tools(self) -> Dict[str, Any]:
        """kom MCP 서버에서 사용 가능한 50개 도구 목록 조회."""
        try:
            result = await self._execute_with_retry(
                "kom 도구 목록 조회",
                self._raw_get_available_tools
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

        except MCPClientError:
            raise
        except Exception as e:
            self.logger.error(f"Failed to get kom tools: {str(e)}")
            error_info = classify_and_create_error_info(
                str(e), 
                context={"operation": "get_available_tools"}
            )
            return {"status": "error", "error": str(e)}
    
    async def _raw_get_available_tools(self) -> Dict[str, Any]:
        """실제 도구 목록 조회 로직."""
        return await self._send_kom_mcp_request(
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
        )
    
    async def execute_kom_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """kom MCP 도구 실행."""
        try:
            result = await self._execute_with_retry(
                f"kom 도구 실행: {tool_name}",
                self._raw_execute_kom_tool,
                tool_name,
                parameters
            )
            
            return {
                "status": "success",
                "tool_name": tool_name,
                "result": result.get("result", {}),
                "parameters": parameters
            }

        except MCPClientError:
            raise
        except Exception as e:
            self.logger.error(f"Failed to execute kom tool {tool_name}: {str(e)}")
            error_info = classify_and_create_error_info(
                str(e),
                context={"operation": "execute_kom_tool", "tool_name": tool_name, "parameters": parameters}
            )
            return {
                "status": "error", 
                "tool_name": tool_name,
                "error": str(e),
                "parameters": parameters
            }
    
    async def _raw_execute_kom_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """실제 kom 도구 실행 로직."""
        return await self._send_kom_mcp_request(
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
    
    async def multi_cluster_analysis(self) -> Dict[str, Any]:
        """멀티 클러스터 분석 (kom의 주요 기능)."""
        try:
            # kom의 멀티 클러스터 도구 활용 (실제 도구 이름은 kom 서버 응답에 따라 조정 필요)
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
            error_info = classify_and_create_error_info(
                str(e),
                context={"operation": "multi_cluster_analysis"}
            )
            return {"status": "error", "error": str(e)}
    
    async def _execute_with_retry(
        self, 
        operation_name: str, 
        operation_func, 
        *args, 
        **kwargs
    ) -> Any:
        """재시도 로직이 포함된 작업 실행 (KubernetesMCPClient와 동일한 패턴)."""
        last_error = None
        
        for attempt in range(self.retry_count):
            try:
                # 타임아웃과 함께 작업 실행
                result = await asyncio.wait_for(
                    operation_func(*args, **kwargs),
                    timeout=self.timeout_seconds
                )
                
                # 성공 시 결과 반환
                if attempt > 0:
                    self.logger.info(f"{operation_name} succeeded after {attempt + 1} attempts")
                
                return result
                
            except asyncio.TimeoutError as e:
                # 타임아웃 에러 처리
                error_info = classify_and_create_error_info(
                    f"{operation_name} timeout after {self.timeout_seconds} seconds",
                    context={"operation": operation_name, "attempt": attempt + 1, "timeout": self.timeout_seconds}
                )
                last_error = error_info
                
                if not self._should_retry(error_info.error_type, attempt):
                    raise create_typed_exception(error_info)
                    
            except Exception as e:
                # 일반 에러 처리
                error_info = classify_and_create_error_info(
                    str(e),
                    context={"operation": operation_name, "attempt": attempt + 1, "error_type": type(e).__name__}
                )
                last_error = error_info
                
                if not self._should_retry(error_info.error_type, attempt):
                    raise create_typed_exception(error_info)
            
            # 재시도 지연 (지수 백오프)
            if attempt < self.retry_count - 1:
                delay = min(self.retry_delay * (2 ** attempt), self.max_retry_delay)
                self.logger.warning(
                    f"{operation_name} failed (attempt {attempt + 1}/{self.retry_count}), "
                    f"retrying in {delay:.1f}s: {last_error.original_message if last_error else 'Unknown error'}"
                )
                await asyncio.sleep(delay)
        
        # 모든 재시도 실패 시
        if last_error:
            self.logger.error(f"{operation_name} failed after {self.retry_count} attempts")
            raise create_typed_exception(last_error)
        else:
            raise MCPClientError(f"{operation_name} failed after {self.retry_count} attempts with unknown error")

    def _should_retry(self, error_type: MCPErrorType, attempt: int) -> bool:
        """재시도 여부 결정 (KubernetesMCPClient와 동일한 패턴)."""
        # 마지막 시도인 경우 재시도하지 않음
        if attempt >= self.retry_count - 1:
            return False
        
        # 에러 분류기의 재시도 권장 사항 확인
        classifier = get_error_classifier()
        return classifier.RETRY_RECOMMENDED.get(error_type, False)
    
    async def _send_kom_mcp_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """kom MCP 서버에 요청 전송 (Context Manager의 지속적 프로세스 사용)."""
        try:
            if not self.kom_binary_path:
                error_info = classify_and_create_error_info(
                    "kom binary path not configured",
                    context={"operation": "send_kom_mcp_request"}
                )
                raise create_typed_exception(error_info)

            # Phase 2.2: Context Manager의 지속적 프로세스 사용
            # ❌ 기존: 매번 새로운 subprocess 생성 (타임아웃 원인)
            # ✅ 수정: Context Manager의 self.process 사용
            if not self.process or self.process.poll() is not None:
                raise MCPClientError("kom MCP server process not initialized. Use 'async with' context manager.")

            return await self._send_request_to_process(request, timeout=self.timeout_seconds)

        except MCPClientError:
            # 이미 분류된 에러는 그대로 재발생
            raise
        except Exception as e:
            error_info = classify_and_create_error_info(
                f"kom MCP request failed: {str(e)}",
                context={"operation": "send_kom_mcp_request", "request": request, "error_type": type(e).__name__}
            )
            raise create_typed_exception(error_info)




    
    def _generate_multi_cluster_recommendations(self, 
                                               cluster_info: Dict[str, Any],
                                               pod_distribution: Dict[str, Any], 
                                               resource_usage: Dict[str, Any]) -> List[str]:
        """멀티 클러스터 분석 기반 권장사항 생성."""
        recommendations = []
        
        # 클러스터 불균형 분석
        if cluster_info.get("status") == "success":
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
        if resource_usage.get("status") == "success":
            resource_data = resource_usage.get("result", {})
            avg_cpu = resource_data.get("average_cpu_usage", 0)
            avg_memory = resource_data.get("average_memory_usage", 0)
            
            if avg_cpu < 30:
                recommendations.append("전체 클러스터의 CPU 사용률이 낮습니다. 클러스터 통합을 고려하세요.")
            elif avg_cpu > 80:
                recommendations.append("CPU 사용률이 높습니다. 클러스터 확장 또는 워크로드 분산이 필요합니다.")
                
            if avg_memory > 85:
                recommendations.append("메모리 사용률이 위험 수준입니다. 즉시 확장이 필요합니다.")
        
        # 에러가 있는 경우 기본 권장사항
        if not recommendations:
            if cluster_info.get("status") == "error" or pod_distribution.get("status") == "error" or resource_usage.get("status") == "error":
                recommendations.append("일부 클러스터 분석에 실패했습니다. kom MCP 서버 연결을 확인하세요.")
            else:
                recommendations.append("현재 클러스터 상태가 정상적으로 보입니다.")
        
        return recommendations
    
    async def get_cluster_health(self) -> Dict[str, Any]:
        """kom MCP 서버를 통해 클러스터 헬스 정보 수집."""
        try:
            result = await self._execute_with_retry(
                "kom 클러스터 헬스 체크",
                self._raw_get_cluster_health
            )
            
            return {
                "status": "success",
                "node_health_score": result.get("result", {}).get("node_health_score", 0.0),
                "pod_health_score": result.get("result", {}).get("pod_health_score", 0.0),
                "resource_score": result.get("result", {}).get("resource_utilization_score", 0.0),
                "error_rate": result.get("result", {}).get("error_rate", 0.0),
                "warning_count": result.get("result", {}).get("warning_count", 0),
                "critical_issues": result.get("result", {}).get("critical_issues", []),
                "recommendations": result.get("result", {}).get("recommendations", [])
            }

        except Exception as e:
            self.logger.error(f"Failed to get cluster health: {str(e)}")
            error_info = classify_and_create_error_info(
                str(e),
                context={"operation": "get_cluster_health"}
            )
            return {"status": "error", "error": str(e)}
    
    async def _raw_get_cluster_health(self) -> Dict[str, Any]:
        """실제 클러스터 헬스 체크 실행."""
        return await self._send_kom_mcp_request(
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "cluster_health", "arguments": {}}}
        )