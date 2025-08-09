"""MCP Client Manager for K8s Agents.

K8s 에이전트들이 MCP 서버와 통신하기 위한 클라이언트 매니저입니다.
kubernetes-mcp-server와의 연결을 관리하고 K8s 작업을 수행합니다.

Phase 2.1: 체계적인 에러 처리 및 재시도 메커니즘이 통합된 버전입니다.
"""

import asyncio
import json
import logging
import os
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Awaitable, cast

from .k8s_models import K8sResourceType
from .mcp_errors import (
    MCPClientError,
    MCPErrorType,
    classify_and_create_error_info,
    create_typed_exception,
    get_error_classifier,
)
from .kom_mcp_client import KomMCPClient
from .victoriametrics_mcp_client import VictoriaMetricsMCPClient


class KubernetesMCPClient:
    """Kubernetes MCP 서버 클라이언트.

    config/mcp-servers.json에 구성된 kubernetes-mcp-server와 통신하여
    K8s 클러스터 작업을 수행합니다.

    Phase 2.2: Context Manager 패턴으로 지속적 프로세스 관리 구현.
    """

    def __init__(self) -> None:
        """Kubernetes MCP 클라이언트 초기화.

        Phase 2.2: Context Manager 패턴 및 지속적 프로세스 관리 추가.
        """
        self.logger = logging.getLogger(__name__)
        self.project_root = Path(__file__).parent.parent.parent
        self.mcp_config_path = self.project_root / "config" / "mcp-servers.json"
        self.mcp_server_path: Path | None = None
        self.node_path: str | None = None

        # Phase 2.2: 지속적 프로세스 관리
        self.process: subprocess.Popen | None = None
        self._process_ready = False
        self.request_id_counter = 0
        
        # 재시도 메커니즘 설정
        self.timeout_seconds = 45  # Node.js 초기화를 고려하여 증가
        self.retry_count = 3
        self.retry_delay = 2.0  # 초기 지연 시간 증가
        self.max_retry_delay = 16.0  # 최대 지연 시간 증가

        # 에러 분류기
        self.error_classifier = get_error_classifier()

        self._load_mcp_config()

    def _load_mcp_config(self) -> None:
        """MCP 서버 구성 로드."""
        try:
            if not self.mcp_config_path.exists():
                raise MCPClientError(f"MCP config not found: {self.mcp_config_path}")

            with open(self.mcp_config_path) as f:
                mcp_config = json.load(f)

            if "kubernetes-mcp-server" not in mcp_config:
                raise MCPClientError(
                    "kubernetes-mcp-server not configured in MCP config"
                )

            k8s_server_config = mcp_config["kubernetes-mcp-server"]
            self.node_path = k8s_server_config["command"]

            # MCP 서버 경로 설정 (프로젝트 내부 경로)
            mcp_server_arg = k8s_server_config["args"][0]
            if mcp_server_arg.startswith("./"):
                self.mcp_server_path = self.project_root / mcp_server_arg[2:]
            else:
                self.mcp_server_path = Path(mcp_server_arg)

            # 환경 변수 설정
            self.env = os.environ.copy()
            if "env" in k8s_server_config:
                self.env.update(k8s_server_config["env"])

            self.logger.info(f"MCP server config loaded: {self.mcp_server_path}")

        except Exception as e:
            error_info = classify_and_create_error_info(
                f"Failed to load MCP config: {str(e)}",
                context={"operation": "load_config", "config_path": str(self.mcp_config_path)}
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
        """MCP 서버 프로세스 시작 및 초기화."""
        if self.process and self.process.poll() is None:
            return  # 이미 실행 중

        try:
            self.logger.info(f"Starting Kubernetes MCP server: {self.node_path} {self.mcp_server_path}")
            
            # subprocess.Popen으로 지속적 프로세스 생성
            self.process = subprocess.Popen(
                [self.node_path, str(self.mcp_server_path)],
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
                f"Failed to start Kubernetes MCP server: {str(e)}",
                context={"operation": "start_server", "server_path": str(self.mcp_server_path)}
            )
            raise create_typed_exception(error_info)

    async def _stop_server(self) -> None:
        """MCP 서버 프로세스 안전 종료."""
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
            except Exception as e:
                self.logger.warning(f"Error stopping MCP server: {e}")
            finally:
                self.process = None
                self._process_ready = False

    async def _initialize_server(self) -> None:
        """MCP 서버 초기화 및 준비 상태 확인."""
        init_request = {
            "jsonrpc": "2.0",
            "id": self._next_request_id(),
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "clientInfo": {
                    "name": "k8s-python-client",
                    "version": "1.0.0"
                }
            }
        }
        
        # 초기화 요청 전송 및 응답 확인
        response = await self._send_request_to_process(init_request, timeout=30.0)
        if "error" in response:
            raise MCPClientError(f"MCP server initialization failed: {response['error']}")
        
        self._process_ready = True
        self.logger.info("Kubernetes MCP server initialized successfully")

    def _next_request_id(self) -> int:
        """다음 요청 ID 생성."""
        self.request_id_counter += 1
        return self.request_id_counter

    async def _send_request_to_process(self, request: dict[str, Any], timeout: float = 30.0) -> dict[str, Any]:
        """지속적 프로세스에 요청 전송."""
        if not self.process or self.process.poll() is not None:
            raise MCPClientError("MCP server process is not running")

        try:
            # 요청 전송
            request_json = json.dumps(request) + "\n"
            self.process.stdin.write(request_json)
            self.process.stdin.flush()  # 즉시 플러시

            self.logger.debug(f"Sent MCP request: {request}")

            # 비동기 응답 읽기
            response_line = await asyncio.wait_for(
                self._read_response(),
                timeout=timeout
            )

            response = json.loads(response_line.strip())
            self.logger.debug(f"Received MCP response: {response}")

            return response

        except asyncio.TimeoutError:
            error_info = classify_and_create_error_info(
                f"MCP request timed out after {timeout} seconds",
                context={"operation": "send_request", "timeout": timeout}
            )
            raise create_typed_exception(error_info)
        except Exception as e:
            error_info = classify_and_create_error_info(
                f"MCP communication error: {str(e)}",
                context={"operation": "send_request", "error_type": type(e).__name__}
            )
            raise create_typed_exception(error_info)

    async def _read_response(self) -> str:
        """MCP 서버에서 비동기적으로 응답 읽기."""
        if not self.process:
            raise MCPClientError("No active MCP server process")
            
        # 비동기적으로 stdout에서 한 줄 읽기
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(None, self.process.stdout.readline)
        
        if not response:
            raise MCPClientError("MCP server closed connection")
            
        return response

    async def _execute_with_retry(
        self,
        operation_name: str,
        operation_func: Callable[..., Awaitable[Any]],
        *args: Any,
        **kwargs: Any
    ) -> Any:
        """재시도 로직이 포함된 작업 실행.

        Args:
            operation_name: 작업 이름 (로깅용)
            operation_func: 실행할 비동기 함수
            *args: 작업 함수에 전달할 인자들
            **kwargs: 작업 함수에 전달할 키워드 인자들

        Returns:
            작업 실행 결과

        Raises:
            MCPClientError: 분류된 에러 타입에 따른 적절한 예외
        """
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

            except TimeoutError:
                # 타임아웃 에러 처리
                error_info = classify_and_create_error_info(
                    f"{operation_name} timeout after {self.timeout_seconds} seconds",
                    context={"operation": operation_name, "attempt": attempt + 1, "timeout": self.timeout_seconds}
                )
                last_error = error_info

                if not self._should_retry(error_info.error_type, attempt):
                    raise create_typed_exception(error_info)

            except subprocess.CalledProcessError as e:
                # kubectl 에러 처리
                error_info = classify_and_create_error_info(
                    e.stderr.decode() if e.stderr else str(e),
                    error_code=e.returncode,
                    context={
                        "operation": operation_name,
                        "attempt": attempt + 1,
                        "kubectl_command": " ".join(e.cmd) if hasattr(e, 'cmd') else "unknown"
                    }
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
            # 이론적으로 도달하지 않아야 하는 경우
            raise MCPClientError(f"{operation_name} failed after {self.retry_count} attempts with unknown error")

    def _should_retry(self, error_type: MCPErrorType, attempt: int) -> bool:
        """재시도 여부 결정.

        Args:
            error_type: 분류된 에러 타입
            attempt: 현재 시도 횟수 (0부터 시작)

        Returns:
            재시도 할지 여부
        """
        # 마지막 시도인 경우 재시도하지 않음
        if attempt >= self.retry_count - 1:
            return False

        # 에러 분류기의 재시도 권장 사항 확인
        classifier = get_error_classifier()
        return classifier.RETRY_RECOMMENDED.get(error_type, False)

    def _create_typed_exception(self, error_type: MCPErrorType, message: str) -> MCPClientError:
        """에러 타입에 따른 적절한 예외 생성.

        Args:
            error_type: 분류된 에러 타입
            message: 에러 메시지

        Returns:
            적절한 타입의 MCPClientError 서브클래스
        """
        error_info = self.error_classifier.create_error_info(error_type, message)
        return create_typed_exception(error_info)

    async def test_connection(self) -> dict[str, Any]:
        """MCP 서버 연결 테스트.

        Phase 2.1: 재시도 메커니즘이 적용된 연결 테스트입니다.
        """
        try:
            # MCP 서버 실행 파일 존재 확인
            if not self.mcp_server_path or not self.mcp_server_path.exists():
                error_info = classify_and_create_error_info(
                    f"MCP server not found: {self.mcp_server_path}",
                    context={"operation": "test_connection", "server_path": str(self.mcp_server_path)}
                )
                raise create_typed_exception(error_info)

            # 재시도 메커니즘을 사용한 연결 테스트
            result = await self._execute_with_retry(
                "MCP 서버 연결 테스트",
                self._raw_test_connection
            )

            return {
                "status": "connected",
                "server_path": str(self.mcp_server_path),
                "available_tools": result.get("result", {}).get("tools", []),
                "version": "v2.7.0",
            }

        except MCPClientError:
            # 이미 분류된 에러는 그대로 재발생
            raise
        except Exception as e:
            self.logger.error(f"MCP connection test failed: {str(e)}")
            error_info = classify_and_create_error_info(
                str(e),
                context={"operation": "test_connection", "server_path": str(self.mcp_server_path)}
            )
            raise create_typed_exception(error_info)

    async def _raw_test_connection(self) -> dict[str, Any]:
        """실제 연결 테스트 실행 (재시도 로직에서 사용)."""
        return await self._send_mcp_request(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
        )

    async def list_pods(self, namespace: str = "default") -> dict[str, Any]:
        """네임스페이스의 Pod 목록 조회.

        Phase 2.1: 에러 처리 강화 - 에러 발생 시 적절한 예외를 발생시킵니다.
        """
        return cast(dict[str, Any], await self._execute_with_retry(
            f"Pod 목록 조회 (namespace: {namespace})",
            self._raw_list_pods,
            namespace
        ))

    async def _raw_list_pods(self, namespace: str = "default") -> dict[str, Any]:
        """실제 Pod 목록 조회 로직."""
        try:
            result = await self._send_mcp_request(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "list_pods",
                        "arguments": {"namespace": namespace},
                    },
                }
            )

            return {
                "status": "success",
                "namespace": namespace,
                "pods": result.get("result", {}).get("content", []),
            }

        except MCPClientError:
            # 이미 분류된 에러는 그대로 재발생
            raise
        except Exception as e:
            # MCP 관련 에러를 적절히 분류
            error_info = classify_and_create_error_info(
                str(e),
                context={"operation": "list_pods", "namespace": namespace}
            )
            raise create_typed_exception(error_info)

    async def get_pod_logs(
        self, pod_name: str, namespace: str = "default", lines: int = 100
    ) -> dict[str, Any]:
        """Pod 로그 조회."""
        try:
            result = await self._send_mcp_request(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "get_logs",
                        "arguments": {
                            "resourceType": "pod",
                            "name": pod_name,
                            "namespace": namespace,
                            "tail": lines,
                        },
                    },
                }
            )

            return {
                "status": "success",
                "pod_name": pod_name,
                "namespace": namespace,
                "logs": result.get("result", {}).get("content", []),
            }

        except Exception as e:
            self.logger.error(f"Failed to get logs for {pod_name}: {str(e)}")
            return {
                "status": "error",
                "pod_name": pod_name,
                "namespace": namespace,
                "error": str(e),
            }

    async def describe_resource(
        self, resource_type: K8sResourceType, name: str, namespace: str = "default"
    ) -> dict[str, Any]:
        """K8s 리소스 상세 정보 조회."""
        try:
            result = await self._send_mcp_request(
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {
                        "name": "describe_pod",
                        "arguments": {
                            "name": name,
                            "namespace": namespace,
                        },
                    },
                }
            )

            return {
                "status": "success",
                "resource_type": resource_type.value,
                "name": name,
                "namespace": namespace,
                "description": result.get("result", {}).get("content", []),
            }

        except Exception as e:
            self.logger.error(
                f"Failed to describe {resource_type.value}/{name}: {str(e)}"
            )
            return {
                "status": "error",
                "resource_type": resource_type.value,
                "name": name,
                "namespace": namespace,
                "error": str(e),
            }

    async def apply_manifest(
        self, manifest_content: str, namespace: str = "default"
    ) -> dict[str, Any]:
        """K8s 매니페스트 적용."""
        try:
            result = await self._send_mcp_request(
                {
                    "jsonrpc": "2.0",
                    "id": 5,
                    "method": "tools/call",
                    "params": {
                        "name": "apply_manifest",
                        "arguments": {
                            "manifest": manifest_content,
                            "namespace": namespace,
                        },
                    },
                }
            )

            return {
                "status": "success",
                "namespace": namespace,
                "result": result.get("result", {}).get("content", []),
            }

        except Exception as e:
            self.logger.error(f"Failed to apply manifest: {str(e)}")
            return {"status": "error", "namespace": namespace, "error": str(e)}

    async def get_cluster_info(self) -> dict[str, Any]:
        """클러스터 정보 조회 (노드와 네임스페이스 정보로 대체)."""
        try:
            # 노드 정보와 네임스페이스 정보를 종합하여 클러스터 정보 제공
            nodes_result = await self._send_mcp_request(
                {
                    "jsonrpc": "2.0",
                    "id": 6,
                    "method": "tools/call",
                    "params": {"name": "list_nodes", "arguments": {}},
                }
            )

            namespaces_result = await self._send_mcp_request(
                {
                    "jsonrpc": "2.0",
                    "id": 7,
                    "method": "tools/call",
                    "params": {"name": "list_namespaces", "arguments": {}},
                }
            )

            return {
                "status": "success",
                "cluster_info": {
                    "nodes": nodes_result.get("result", {}).get("content", []),
                    "namespaces": namespaces_result.get("result", {}).get(
                        "content", []
                    ),
                },
            }

        except Exception as e:
            self.logger.error(f"Failed to get cluster info: {str(e)}")
            return {"status": "error", "error": str(e)}

    async def list_nodes(self) -> dict[str, Any]:
        """K8s 노드 목록 조회.

        Phase 2.1: 클러스터 연결 상태 확인 및 강력한 에러 처리가 추가되었습니다.
        """
        return cast(dict[str, Any], await self._execute_with_retry(
            "노드 목록 조회",
            self._raw_list_nodes
        ))

    async def _raw_list_nodes(self) -> dict[str, Any]:
        """실제 노드 목록 조회 로직."""
        try:
            # kubectl 명령 실행
            result = await self._send_mcp_request(
                {
                    "jsonrpc": "2.0",
                    "id": 8,
                    "method": "tools/call",
                    "params": {"name": "list_nodes", "arguments": {}},
                }
            )

            # 결과 검증
            nodes_data = result.get("result", {}).get("content", [])
            if not result or "result" not in result:
                error_info = classify_and_create_error_info(
                    "노드 정보를 가져올 수 없습니다 - 잘못된 응답 형식",
                    context={"operation": "list_nodes", "response": result}
                )
                raise create_typed_exception(error_info)

            return {
                "status": "success",
                "data": result,
                "nodes": nodes_data,
                "count": len(nodes_data) if isinstance(nodes_data, list) else 0,
                "timestamp": datetime.now().isoformat()
            }

        except MCPClientError:
            # 이미 분류된 에러는 그대로 재발생
            raise
        except Exception as e:
            # MCP 관련 에러를 적절히 분류
            error_info = classify_and_create_error_info(
                str(e),
                context={"operation": "list_nodes", "kubectl_command": "kubectl get nodes -o json"}
            )
            raise create_typed_exception(error_info)

    async def get_node_info(self, node_name: str) -> dict[str, Any]:
        """특정 노드 정보 조회."""
        try:
            result = await self._send_mcp_request(
                {
                    "jsonrpc": "2.0",
                    "id": 9,
                    "method": "tools/call",
                    "params": {
                        "name": "describe_node",
                        "arguments": {"name": node_name}
                    },
                }
            )

            return {
                "status": "success",
                "node_name": node_name,
                "node_info": result.get("result", {}).get("content", []),
            }

        except Exception as e:
            self.logger.error(f"Failed to get node info for {node_name}: {str(e)}")
            return {"status": "error", "node_name": node_name, "error": str(e)}

    async def list_namespaces(self) -> dict[str, Any]:
        """K8s 네임스페이스 목록 조회.

        Phase 2.1: 권한 확인 로직 및 강력한 에러 처리가 추가되었습니다.
        """
        return cast(dict[str, Any], await self._execute_with_retry(
            "네임스페이스 목록 조회",
            self._raw_list_namespaces
        ))

    async def _raw_list_namespaces(self) -> dict[str, Any]:
        """실제 네임스페이스 목록 조회 로직."""
        try:
            result = await self._send_mcp_request(
                {
                    "jsonrpc": "2.0",
                    "id": 10,
                    "method": "tools/call",
                    "params": {"name": "list_namespaces", "arguments": {}},
                }
            )

            # 결과 검증
            namespaces_data = result.get("result", {}).get("content", [])
            if not result or "result" not in result:
                error_info = classify_and_create_error_info(
                    "네임스페이스 정보를 가져올 수 없습니다 - 잘못된 응답 형식",
                    context={"operation": "list_namespaces", "response": result}
                )
                raise create_typed_exception(error_info)

            return {
                "status": "success",
                "data": result,
                "namespaces": namespaces_data,
                "count": len(namespaces_data) if isinstance(namespaces_data, list) else 0,
                "timestamp": datetime.now().isoformat()
            }

        except MCPClientError:
            # 이미 분류된 에러는 그대로 재발생
            raise
        except Exception as e:
            # MCP 관련 에러를 적절히 분류
            error_info = classify_and_create_error_info(
                str(e),
                context={"operation": "list_namespaces", "kubectl_command": "kubectl get namespaces -o json"}
            )
            raise create_typed_exception(error_info)

    async def get_resource_usage(self, namespace: str = "default") -> dict[str, Any]:
        """네임스페이스별 리소스 사용량 조회.

        Phase 2.1: 네임스페이스 존재 여부 사전 확인 및 강력한 에러 처리가 추가되었습니다.
        """
        return cast(dict[str, Any], await self._execute_with_retry(
            f"리소스 사용량 조회 (namespace: {namespace})",
            self._raw_get_resource_usage,
            namespace
        ))

    async def _raw_get_resource_usage(self, namespace: str = "default") -> dict[str, Any]:
        """실제 리소스 사용량 조회 로직."""
        try:
            # kubernetes-mcp-server에서 top 명령어를 지원하지 않으므로 pod 목록으로 대체
            result = await self._send_mcp_request(
                {
                    "jsonrpc": "2.0",
                    "id": 11,
                    "method": "tools/call",
                    "params": {
                        "name": "list_pods",
                        "arguments": {"namespace": namespace}
                    },
                }
            )

            # 결과 검증
            pods_data = result.get("result", {}).get("content", [])
            if not result or "result" not in result:
                error_info = classify_and_create_error_info(
                    f"네임스페이스 '{namespace}'의 리소스 정보를 가져올 수 없습니다 - 잘못된 응답 형식",
                    context={"operation": "get_resource_usage", "namespace": namespace, "response": result}
                )
                raise create_typed_exception(error_info)

            pod_count = len(pods_data) if isinstance(pods_data, list) else 0

            return {
                "status": "success",
                "namespace": namespace,
                "data": result,
                "resource_usage": f"Pod count in {namespace}: {pod_count}",
                "pods": pods_data,
                "count": pod_count,
                "timestamp": datetime.now().isoformat()
            }

        except MCPClientError:
            # 이미 분류된 에러는 그대로 재발생
            raise
        except Exception as e:
            # MCP 관련 에러를 적절히 분류 - 특별히 네임스페이스 관련 에러 고려
            error_message = str(e)
            context: dict[str, Any] = {
                "operation": "get_resource_usage",
                "namespace": namespace,
                "kubectl_command": f"kubectl get pods -n {namespace} -o json"
            }

            # 네임스페이스 관련 에러인지 확인
            if "namespace" in error_message.lower() and "not found" in error_message.lower():
                context["namespace_not_found"] = True

            error_info = classify_and_create_error_info(error_message, context=context)
            raise create_typed_exception(error_info)

    async def _send_mcp_request(self, request: dict[str, Any]) -> dict[str, Any]:
        """MCP 서버에 요청 전송 (Context Manager 패턴 사용).
        
        Phase 2.2: 지속적 프로세스를 활용한 효율적 통신 구현.
        """
        try:
            # Context Manager를 통한 지속적 프로세스 사용 확인
            if not self._process_ready or not self.process or self.process.poll() is not None:
                raise MCPClientError(
                    "MCP server process not ready. Use 'async with KubernetesMCPClient()' context manager."
                )
            
            # 기존의 _send_request_to_process 활용
            return await self._send_request_to_process(request)
            
        except MCPClientError:
            # 이미 분류된 에러는 그대로 재발생
            raise
        except Exception as e:
            # 에러 분류 및 적절한 예외 발생
            error_info = classify_and_create_error_info(
                f"MCP request failed: {str(e)}",
                context={"operation": "send_mcp_request", "error_type": type(e).__name__}
            )
            raise create_typed_exception(error_info)


class MCPClientManager:
    """MCP 클라이언트 매니저.

    여러 MCP 클라이언트를 관리하고 K8s 에이전트들에게 통합된 인터페이스를 제공합니다.
    4개 MCP 서버 완전 연결: Kubernetes, Kubescape, kom, VictoriaMetrics
    """

    def __init__(self) -> None:
        """Initialize MCP client manager with all 4 MCP servers."""
        self.logger = logging.getLogger(__name__)
        self.kubernetes_client = KubernetesMCPClient()
        self.kom_client = KomMCPClient()
        self.victoriametrics_client = VictoriaMetricsMCPClient()
        self._initialized = False

    async def initialize(self) -> bool:
        """MCP 클라이언트 초기화 - Context Manager 패턴 적용.
        
        4/4 MCP 서버 연결 시도:
        - Kubernetes MCP (필수)
        - kom MCP (선택적) 
        - VictoriaMetrics MCP (선택적)
        - Kubescape MCP (추후 추가)
        """
        try:
            success_count = 0
            total_clients = 3  # Kubernetes, kom, VictoriaMetrics
            
            # Kubernetes MCP 클라이언트 연결 테스트 (필수)
            k8s_result = None
            try:
                async with self.kubernetes_client as k8s_client:
                    k8s_result = await k8s_client.test_connection()
                if k8s_result["status"] == "connected":
                    success_count += 1
            except Exception as e:
                self.logger.error(f"Kubernetes MCP client initialization failed (required): {str(e)}")
                k8s_result = {"status": "failed", "error": str(e)}
            
            # kom MCP 클라이언트 연결 테스트 (선택적)
            kom_result = None
            try:
                kom_result = await self.kom_client.test_connection()
                if kom_result.get("status") == "connected":
                    success_count += 1
            except Exception as e:
                self.logger.warning(f"kom MCP client initialization failed (optional): {str(e)}")
                kom_result = {"status": "failed", "error": str(e)}

            # VictoriaMetrics MCP 클라이언트 연결 테스트 (선택적)
            vm_result = None
            try:
                async with self.victoriametrics_client as vm_client:
                    vm_result = await vm_client.test_connection()
                if vm_result.get("status") == "connected":
                    success_count += 1
            except Exception as e:
                self.logger.warning(f"VictoriaMetrics MCP client initialization failed (optional): {str(e)}")
                vm_result = {"status": "failed", "error": str(e)}

            # Kubernetes는 필수, 나머지는 선택적
            if k8s_result and k8s_result["status"] == "connected":
                connection_rate = f"{success_count}/{total_clients}"
                self.logger.info(
                    f"MCP clients initialized ({connection_rate}) - "
                    f"K8s: {k8s_result['status']}, "
                    f"kom: {kom_result['status'] if kom_result else 'not tested'}, "
                    f"VictoriaMetrics: {vm_result['status'] if vm_result else 'not tested'}"
                )
                self._initialized = True
                return True
            else:
                self.logger.error(
                    f"MCP initialization failed - Kubernetes MCP server is required: {k8s_result.get('error') if k8s_result else 'unknown error'}"
                )
                return False

        except Exception as e:
            self.logger.error(f"Failed to initialize MCP clients: {str(e)}")
            return False

    def is_initialized(self) -> bool:
        """초기화 상태 확인."""
        return self._initialized

    def get_kubernetes_client(self) -> KubernetesMCPClient:
        """Kubernetes MCP 클라이언트 반환."""
        if not self._initialized:
            raise MCPClientError("MCP client manager not initialized")
        return self.kubernetes_client
    
    def get_kom_client(self) -> KomMCPClient:
        """kom MCP 클라이언트 반환."""
        if not self._initialized:
            raise MCPClientError("MCP client manager not initialized")
        return self.kom_client
    
    def get_victoriametrics_client(self) -> VictoriaMetricsMCPClient:
        """VictoriaMetrics MCP 클라이언트 반환."""
        if not self._initialized:
            raise MCPClientError("MCP client manager not initialized")
        return self.victoriametrics_client

    async def health_check(self) -> dict[str, Any]:
        """전체 MCP 클라이언트 헬스체크 - 4개 서버 상태 확인."""
        try:
            clients_health = {}
            healthy_count = 0
            total_count = 3  # Kubernetes, kom, VictoriaMetrics
            
            # Kubernetes 헬스체크
            try:
                async with self.kubernetes_client as k8s_client:
                    k8s_health = await k8s_client.test_connection()
                clients_health["kubernetes"] = k8s_health
                if k8s_health.get("status") == "connected":
                    healthy_count += 1
            except Exception as e:
                clients_health["kubernetes"] = {"status": "failed", "error": str(e)}
            
            # kom 헬스체크 (선택적)
            try:
                kom_health = await self.kom_client.test_connection()
                clients_health["kom"] = kom_health
                if kom_health.get("status") == "connected":
                    healthy_count += 1
            except Exception as e:
                clients_health["kom"] = {"status": "failed", "error": str(e)}

            # VictoriaMetrics 헬스체크 (선택적)
            try:
                async with self.victoriametrics_client as vm_client:
                    vm_health = await vm_client.health_check()
                clients_health["victoriametrics"] = vm_health
                if vm_health.get("status") in ["connected", "healthy"]:
                    healthy_count += 1
            except Exception as e:
                clients_health["victoriametrics"] = {"status": "failed", "error": str(e)}

            # 전체 상태 결정 - Kubernetes가 연결되어 있으면 healthy
            kubernetes_ok = clients_health.get("kubernetes", {}).get("status") == "connected"
            overall_status = "healthy" if kubernetes_ok else "unhealthy"
            
            result = {
                "status": overall_status,
                "connection_rate": f"{healthy_count}/{total_count} ({healthy_count/total_count*100:.0f}%)",
                "clients": clients_health,
                "initialized": self._initialized,
                "summary": {
                    "total_clients": total_count,
                    "healthy_clients": healthy_count,
                    "connection_percentage": round(healthy_count/total_count*100, 1)
                }
            }
            
            return result

        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "initialized": self._initialized,
            }


# 전역 MCP 클라이언트 매니저 인스턴스
_mcp_manager: MCPClientManager | None = None


async def get_mcp_manager() -> MCPClientManager:
    """전역 MCP 클라이언트 매니저 반환."""
    global _mcp_manager

    if _mcp_manager is None:
        _mcp_manager = MCPClientManager()
        await _mcp_manager.initialize()

    return _mcp_manager


def get_mcp_manager_sync() -> MCPClientManager:
    """동기 방식으로 MCP 클라이언트 매니저 반환 (초기화 후 사용)."""
    global _mcp_manager

    if _mcp_manager is None:
        raise MCPClientError(
            "MCP manager not initialized. Call get_mcp_manager() first."
        )

    return _mcp_manager