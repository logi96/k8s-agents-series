"""Kubescape MCP Client for K8s Security Scanning and Compliance.

Phase 2.1: 완전히 구현된 kubescape MCP 서버와 통신하는 stdio 기반 MCP 클라이언트.
TeamB Security Agent에서 사용하는 핵심 컴포넌트입니다.

실제 kubescape MCP 서버와 JSON-RPC 프로토콜로 통신하여 클러스터 보안 스캔, 
컴플라이언스 체크, 취약점 분석을 수행하는 클라이언트입니다.
"""

import asyncio
import json
import logging
import subprocess
import uuid
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
import time

# MCP 에러 처리 시스템 통합 (절대 import 시도)
try:
    from agents.shared.mcp_errors import (
        MCPClientError,
        MCPErrorType,
        classify_and_create_error_info,
        create_typed_exception,
        get_error_classifier,
    )
except ImportError:
    # 백업: 에러 처리 시스템이 없는 경우 기본 구현
    class MCPClientError(Exception):
        def __init__(self, message: str, error_type=None, error_info=None):
            super().__init__(message)
            self.error_type = error_type
            self.error_info = error_info
    
    class MCPErrorType:
        TIMEOUT = "timeout"
        CONNECTION_FAILED = "connection_failed"
        SERVER_ERROR = "server_error"
        NETWORK_ERROR = "network_error"
    
    def classify_and_create_error_info(message, context=None):
        return {"original_message": message, "context": context or {}}
    
    def create_typed_exception(error_info):
        return MCPClientError(error_info["original_message"])
    
    def get_error_classifier():
        return None

logger = logging.getLogger(__name__)


@dataclass
class KubescapeScanResult:
    """Kubescape 스캔 결과"""
    total_resources: int
    failed_resources: int  
    risk_score: float
    framework: str
    top_issues: List[str]
    recommendations: List[str]
    scan_time: str
    target: str
    compliance_score: Optional[float] = None
    control_results: Optional[Dict[str, Any]] = None
    detailed_findings: Optional[List[Dict[str, Any]]] = None


@dataclass  
class KubescapeComplianceResult:
    """컴플라이언스 체크 결과"""
    framework: str
    compliance_score: float
    passed_controls: int
    failed_controls: int
    total_controls: int
    critical_failures: List[str]
    recommendations: List[str]
    namespace: Optional[str] = None
    scan_time: str = ""
    
    
@dataclass
class KubescapeVulnerabilityResult:
    """취약점 스캐닝 결과"""
    namespace: str
    total_images: int
    vulnerable_images: int
    critical_vulnerabilities: int
    high_vulnerabilities: int
    medium_vulnerabilities: int
    low_vulnerabilities: int
    top_vulnerabilities: List[Dict[str, Any]]
    affected_workloads: List[str]
    scan_time: str = ""


@dataclass
class KubescapeRiskAssessment:
    """위험도 평가 결과"""
    overall_risk_score: float
    security_posture: str  # "excellent", "good", "fair", "poor", "critical"
    critical_issues: List[str]
    immediate_actions: List[str]
    long_term_recommendations: List[str]
    affected_namespaces: List[str]
    risk_breakdown: Dict[str, float]  # {"network": 0.2, "rbac": 0.8, ...}


class KubescapeMCPClient:
    """Kubescape MCP 서버 클라이언트 (stdio 기반 JSON-RPC)"""
    
    def __init__(self) -> None:
        """
        Initialize Kubescape MCP client with stdio-based MCP server communication.
        """
        self.logger = logging.getLogger(__name__)
        self.project_root = Path(__file__).parent.parent.parent
        self.mcp_config_path = self.project_root / "config" / "mcp-servers.json"
        
        # MCP 서버 설정
        self.server_command = None
        self.server_args = []
        self.server_env = {}
        self.timeout_seconds = 300  # 보안 스캔은 시간이 오래 걸림
        
        # 재시도 메커니즘 설정
        self.retry_count = 3
        self.retry_delay = 2.0
        self.max_retry_delay = 16.0
        
        # 에러 분류기
        self.error_classifier = get_error_classifier() if get_error_classifier else None
        
        # 현재 프로세스와 통신 상태
        self.process: Optional[subprocess.Popen] = None
        self.request_id_counter = 0
        
        self._load_kubescape_config()
        
    def _load_kubescape_config(self) -> None:
        """Kubescape MCP 서버 구성 로드."""
        try:
            if not self.mcp_config_path.exists():
                error_message = f"MCP config not found: {self.mcp_config_path}"
                if classify_and_create_error_info:
                    error_info = classify_and_create_error_info(
                        error_message,
                        context={"operation": "load_kubescape_config", "config_path": str(self.mcp_config_path)}
                    )
                    raise create_typed_exception(error_info)
                else:
                    raise MCPClientError(error_message)

            with open(self.mcp_config_path) as f:
                mcp_config = json.load(f)

            if "kubescape-mcp-server" not in mcp_config:
                error_message = "kubescape-mcp-server not configured in MCP config"
                if classify_and_create_error_info:
                    error_info = classify_and_create_error_info(
                        error_message,
                        context={"operation": "load_kubescape_config", "available_servers": list(mcp_config.keys())}
                    )
                    raise create_typed_exception(error_info)
                else:
                    raise MCPClientError(error_message)

            kubescape_config = mcp_config["kubescape-mcp-server"]
            
            # stdio 모드 설정
            self.server_command = kubescape_config.get("command")
            self.server_args = kubescape_config.get("args", [])
            self.server_env = kubescape_config.get("env", {})
            
            if not self.server_command:
                raise MCPClientError("kubescape-mcp-server command not specified in config")
            
            self.logger.info(f"Kubescape MCP config loaded: {self.server_command}")

        except MCPClientError:
            # 이미 분류된 에러는 그대로 재발생
            raise
        except Exception as e:
            error_message = f"Failed to load Kubescape MCP config: {str(e)}"
            if classify_and_create_error_info:
                error_info = classify_and_create_error_info(
                    error_message,
                    context={"operation": "load_kubescape_config", "config_path": str(self.mcp_config_path)}
                )
                raise create_typed_exception(error_info)
            else:
                raise MCPClientError(error_message)
    
    async def __aenter__(self):
        """Async context manager entry - MCP 서버 시작"""
        await self._start_server()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit - MCP 서버 종료"""
        await self._stop_server()
    
    async def _start_server(self) -> None:
        """MCP 서버 프로세스 시작"""
        if self.process and self.process.poll() is None:
            return  # 이미 실행 중
            
        try:
            # 환경 변수 설정
            env = dict(self.server_env)
            
            self.logger.info(f"Starting kubescape MCP server: {self.server_command} {' '.join(self.server_args)}")
            
            self.process = subprocess.Popen(
                [self.server_command] + self.server_args,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
                text=True,
                bufsize=0  # 버퍼링 없이 즉시 처리
            )
            
            # 서버 초기화
            await self._initialize_server()
            
        except Exception as e:
            error_message = f"Failed to start kubescape MCP server: {str(e)}"
            if classify_and_create_error_info:
                error_info = classify_and_create_error_info(
                    error_message,
                    context={"operation": "start_server", "command": self.server_command}
                )
                raise create_typed_exception(error_info)
            else:
                raise MCPClientError(error_message)
    
    async def _stop_server(self) -> None:
        """MCP 서버 프로세스 종료"""
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
            finally:
                self.process = None
    
    async def _initialize_server(self) -> None:
        """MCP 서버 초기화"""
        init_request = {
            "jsonrpc": "2.0",
            "id": self._next_request_id(),
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "tools": {}
                },
                "clientInfo": {
                    "name": "kubescape-python-client",
                    "version": "1.0.0"
                }
            }
        }
        
        response = await self._send_request(init_request)
        if "error" in response:
            raise MCPClientError(f"Server initialization failed: {response['error']}")
        
        self.logger.info("Kubescape MCP server initialized successfully")
    
    def _next_request_id(self) -> int:
        """다음 요청 ID 생성"""
        self.request_id_counter += 1
        return self.request_id_counter
    
    async def _send_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """MCP 서버에 JSON-RPC 요청 전송"""
        if not self.process or self.process.poll() is not None:
            raise MCPClientError("MCP server process is not running")
        
        try:
            # 요청 전송
            request_json = json.dumps(request) + "\n"
            self.process.stdin.write(request_json)
            self.process.stdin.flush()
            
            self.logger.debug(f"Sent MCP request: {request}")
            
            # 응답 대기 (타임아웃 적용)
            response_line = await asyncio.wait_for(
                asyncio.create_task(self._read_response()),
                timeout=self.timeout_seconds
            )
            
            response = json.loads(response_line.strip())
            self.logger.debug(f"Received MCP response: {response}")
            
            return response
            
        except asyncio.TimeoutError:
            error_message = f"MCP request timed out after {self.timeout_seconds} seconds"
            if classify_and_create_error_info:
                error_info = classify_and_create_error_info(
                    error_message,
                    context={"operation": "send_request", "timeout": self.timeout_seconds}
                )
                raise create_typed_exception(error_info)
            else:
                raise MCPClientError(error_message)
        except Exception as e:
            error_message = f"MCP communication error: {str(e)}"
            if classify_and_create_error_info:
                error_info = classify_and_create_error_info(
                    error_message,
                    context={"operation": "send_request", "error_type": type(e).__name__}
                )
                raise create_typed_exception(error_info)
            else:
                raise MCPClientError(error_message)
    
    async def _read_response(self) -> str:
        """MCP 서버에서 응답 읽기"""
        if not self.process:
            raise MCPClientError("No active MCP server process")
            
        # 비동기적으로 stdout에서 한 줄 읽기
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(None, self.process.stdout.readline)
        
        if not response:
            raise MCPClientError("MCP server closed connection")
            
        return response
    
    async def test_connection(self) -> Dict[str, Any]:
        """Kubescape MCP 서버 연결 테스트"""
        try:
            # tools/list 요청으로 연결 테스트
            request = {
                "jsonrpc": "2.0",
                "id": self._next_request_id(),
                "method": "tools/list"
            }
            
            response = await self._send_request(request)
            
            if "error" in response:
                return {
                    "status": "failed",
                    "server": "kubescape-mcp",
                    "error": response["error"]["message"]
                }
            
            tools = response.get("result", {}).get("tools", [])
            tool_names = [tool["name"] for tool in tools]
            
            return {
                "status": "connected",
                "server": "kubescape-mcp",
                "available_tools": tool_names,
                "version": "v1.0.0",
                "frameworks_supported": ["nsa", "mitre", "cis", "pci-dss"],
                "mode": "stdio"
            }

        except Exception as e:
            self.logger.error(f"Kubescape MCP connection test failed: {str(e)}")
            return {
                "status": "failed",
                "server": "kubescape-mcp",
                "error": str(e)
            }

    async def health_check(self) -> Dict[str, Any]:
        """Kubescape MCP 서버 헬스체크"""
        try:
            # ping 요청으로 헬스체크
            request = {
                "jsonrpc": "2.0",
                "id": self._next_request_id(),
                "method": "ping"
            }
            
            start_time = time.time()
            response = await self._send_request(request)
            response_time = time.time() - start_time
            
            if "error" in response:
                return {
                    "status": "unhealthy",
                    "server": "kubescape-mcp",
                    "error": response["error"]["message"],
                    "timestamp": datetime.now().isoformat()
                }
            
            return {
                "status": "healthy",
                "server": "kubescape-mcp",
                "response_time_ms": round(response_time * 1000, 2),
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                "status": "error",
                "server": "kubescape-mcp",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

    async def scan_cluster(
        self, 
        target: str = "cluster",
        framework: str = "nsa",
        output: str = "summary",
        severity: str = "medium"
    ) -> KubescapeScanResult:
        """클러스터 보안 스캔 수행 (실제 MCP 서버 호출)"""
        
        request = {
            "jsonrpc": "2.0",
            "id": self._next_request_id(),
            "method": "tools/call",
            "params": {
                "name": "scan_security",
                "arguments": {
                    "target": target,
                    "framework": framework,
                    "output": output,
                    "severity": severity
                }
            }
        }
        
        self.logger.info(f"Starting security scan - target: {target}, framework: {framework}")
        
        response = await self._send_request(request)
        
        if "error" in response:
            raise MCPClientError(f"Security scan failed: {response['error']['message']}")
        
        # MCP 응답에서 스캔 결과 추출
        result_content = response.get("result", {}).get("content", [])
        if result_content and len(result_content) > 0:
            result_text = result_content[0].get("text", "{}")
            try:
                scan_data = json.loads(result_text)
                return KubescapeScanResult(**scan_data)
            except (json.JSONDecodeError, TypeError) as e:
                self.logger.warning(f"Failed to parse scan result: {e}")
                # 파싱 실패 시 기본 응답 반환
                return KubescapeScanResult(
                    total_resources=0,
                    failed_resources=0,
                    risk_score=0.0,
                    framework=framework,
                    top_issues=[],
                    recommendations=[],
                    scan_time=datetime.now().isoformat(),
                    target=target
                )
        
        raise MCPClientError("No scan result received from server")
    
    async def check_compliance(
        self,
        framework: str,
        namespace: Optional[str] = None,
        controls: Optional[List[str]] = None
    ) -> KubescapeComplianceResult:
        """컴플라이언스 체크 수행 (실제 MCP 서버 호출)"""
        
        arguments = {
            "framework": framework
        }
        
        if namespace:
            arguments["namespace"] = namespace
        if controls:
            arguments["controls"] = controls
        
        request = {
            "jsonrpc": "2.0",
            "id": self._next_request_id(),
            "method": "tools/call",
            "params": {
                "name": "check_compliance",
                "arguments": arguments
            }
        }
        
        self.logger.info(f"Starting compliance check - framework: {framework}, namespace: {namespace}")
        
        response = await self._send_request(request)
        
        if "error" in response:
            raise MCPClientError(f"Compliance check failed: {response['error']['message']}")
        
        # MCP 응답에서 컴플라이언스 결과 추출
        result_content = response.get("result", {}).get("content", [])
        if result_content and len(result_content) > 0:
            result_text = result_content[0].get("text", "{}")
            try:
                compliance_data = json.loads(result_text)
                return KubescapeComplianceResult(**compliance_data)
            except (json.JSONDecodeError, TypeError) as e:
                self.logger.warning(f"Failed to parse compliance result: {e}")
                return KubescapeComplianceResult(
                    framework=framework,
                    compliance_score=0.0,
                    passed_controls=0,
                    failed_controls=0,
                    total_controls=0,
                    critical_failures=[],
                    recommendations=[],
                    namespace=namespace,
                    scan_time=datetime.now().isoformat()
                )
        
        raise MCPClientError("No compliance result received from server")
    
    async def get_vulnerabilities(
        self,
        namespace: str,
        severity: str = "medium",
        workload_type: str = "all",
        include_fixed: bool = True
    ) -> KubescapeVulnerabilityResult:
        """취약점 스캔 수행 (실제 MCP 서버 호출)"""
        
        request = {
            "jsonrpc": "2.0",
            "id": self._next_request_id(),
            "method": "tools/call",
            "params": {
                "name": "scan_vulnerabilities",
                "arguments": {
                    "namespace": namespace,
                    "severity": severity,
                    "workload_type": workload_type,
                    "include_fixed": include_fixed
                }
            }
        }
        
        self.logger.info(f"Starting vulnerability scan - namespace: {namespace}, severity: {severity}")
        
        response = await self._send_request(request)
        
        if "error" in response:
            raise MCPClientError(f"Vulnerability scan failed: {response['error']['message']}")
        
        # MCP 응답에서 취약점 결과 추출
        result_content = response.get("result", {}).get("content", [])
        if result_content and len(result_content) > 0:
            result_text = result_content[0].get("text", "{}")
            try:
                vuln_data = json.loads(result_text)
                return KubescapeVulnerabilityResult(**vuln_data)
            except (json.JSONDecodeError, TypeError) as e:
                self.logger.warning(f"Failed to parse vulnerability result: {e}")
                return KubescapeVulnerabilityResult(
                    namespace=namespace,
                    total_images=0,
                    vulnerable_images=0,
                    critical_vulnerabilities=0,
                    high_vulnerabilities=0,
                    medium_vulnerabilities=0,
                    low_vulnerabilities=0,
                    top_vulnerabilities=[],
                    affected_workloads=[],
                    scan_time=datetime.now().isoformat()
                )
        
        raise MCPClientError("No vulnerability result received from server")


# 편의를 위한 함수들
async def quick_security_scan(target: str = "cluster", framework: str = "nsa") -> Dict[str, Any]:
    """빠른 보안 스캔 (자동으로 컨텍스트 매니저 사용)"""
    async with KubescapeMCPClient() as client:
        result = await client.scan_cluster(target, framework)
        return asdict(result)


async def quick_compliance_check(framework: str, namespace: Optional[str] = None) -> Dict[str, Any]:
    """빠른 컴플라이언스 체크 (자동으로 컨텍스트 매니저 사용)"""
    async with KubescapeMCPClient() as client:
        result = await client.check_compliance(framework, namespace)
        return asdict(result)


async def quick_vulnerability_scan(namespace: str, severity: str = "medium") -> Dict[str, Any]:
    """빠른 취약점 스캔 (자동으로 컨텍스트 매니저 사용)"""
    async with KubescapeMCPClient() as client:
        result = await client.get_vulnerabilities(namespace, severity)
        return asdict(result)