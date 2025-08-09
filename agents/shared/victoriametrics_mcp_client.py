"""VictoriaMetrics MCP Client for K8s Agents.

VictoriaMetrics MCP 서버와 HTTP 통신하여 시계열 메트릭 데이터를 수집합니다.
"""

import asyncio
import logging
from datetime import datetime
from typing import Any, Dict, Optional

import aiohttp

from .mcp_errors import (
    MCPClientError,
    classify_and_create_error_info,
    create_typed_exception,
)


class VictoriaMetricsMCPClient:
    """VictoriaMetrics MCP 서버 클라이언트.
    
    HTTP 기반 MCP 프로토콜로 VictoriaMetrics와 통신하여
    시계열 메트릭 데이터를 수집하고 분석합니다.
    """

    def __init__(self, mcp_url: str = "http://localhost:8080/mcp") -> None:
        """VictoriaMetrics MCP 클라이언트 초기화.
        
        Args:
            mcp_url: VictoriaMetrics MCP 서버 URL
        """
        self.logger = logging.getLogger(__name__)
        self.mcp_url = mcp_url
        self.session_id: Optional[str] = None
        self.session: Optional[aiohttp.ClientSession] = None
        self._initialized = False
        
        # 요청 카운터
        self.request_id_counter = 0
        
        # 타임아웃 설정
        self.timeout_seconds = 30.0
        self.retry_count = 3
        
    async def __aenter__(self):
        """Context Manager 진입 - HTTP 세션 시작."""
        await self._start_session()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context Manager 종료 - HTTP 세션 종료."""
        await self._stop_session()
        
    async def _start_session(self) -> None:
        """HTTP 세션 시작 및 MCP 초기화."""
        try:
            # aiohttp 세션 생성
            timeout = aiohttp.ClientTimeout(total=self.timeout_seconds)
            self.session = aiohttp.ClientSession(timeout=timeout)
            
            # MCP 초기화 요청
            init_request = {
                "jsonrpc": "2.0",
                "id": self._next_request_id(),
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "clientInfo": {
                        "name": "k8s-agents-vm-client",
                        "version": "1.0.0"
                    }
                }
            }
            
            async with self.session.post(self.mcp_url, json=init_request) as response:
                if response.status == 200:
                    self.session_id = response.headers.get('Mcp-Session-Id')
                    if not self.session_id:
                        raise MCPClientError("VictoriaMetrics MCP server did not provide session ID")
                    
                    init_data = await response.json()
                    self.logger.info(f"VictoriaMetrics MCP initialized with session: {self.session_id}")
                    self._initialized = True
                else:
                    error_text = await response.text()
                    raise MCPClientError(f"VictoriaMetrics MCP initialization failed: {response.status} - {error_text}")
                    
        except Exception as e:
            error_info = classify_and_create_error_info(
                f"Failed to start VictoriaMetrics MCP session: {str(e)}",
                context={"operation": "start_session", "mcp_url": self.mcp_url}
            )
            raise create_typed_exception(error_info)
    
    async def _stop_session(self) -> None:
        """HTTP 세션 종료."""
        if self.session:
            try:
                await self.session.close()
                self.logger.info("VictoriaMetrics MCP session closed")
            except Exception as e:
                self.logger.warning(f"Error closing VictoriaMetrics MCP session: {e}")
            finally:
                self.session = None
                self.session_id = None
                self._initialized = False
    
    def _next_request_id(self) -> int:
        """다음 요청 ID 생성."""
        self.request_id_counter += 1
        return self.request_id_counter
    
    async def _send_mcp_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """MCP 요청 전송."""
        if not self.session or not self.session_id or not self._initialized:
            raise MCPClientError("VictoriaMetrics MCP client not initialized")
        
        try:
            headers = {"Mcp-Session-Id": self.session_id}
            
            async with self.session.post(self.mcp_url, json=request, headers=headers) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    error_text = await response.text()
                    raise MCPClientError(f"VictoriaMetrics MCP request failed: {response.status} - {error_text}")
                    
        except aiohttp.ClientError as e:
            error_info = classify_and_create_error_info(
                f"VictoriaMetrics MCP communication error: {str(e)}",
                context={"operation": "send_mcp_request", "error_type": type(e).__name__}
            )
            raise create_typed_exception(error_info)
        except Exception as e:
            error_info = classify_and_create_error_info(
                f"VictoriaMetrics MCP unexpected error: {str(e)}",
                context={"operation": "send_mcp_request", "request": request}
            )
            raise create_typed_exception(error_info)
    
    async def test_connection(self) -> Dict[str, Any]:
        """VictoriaMetrics MCP 연결 테스트."""
        if not self._initialized:
            raise MCPClientError("VictoriaMetrics MCP client not initialized")
        
        try:
            # 도구 목록 조회로 연결 테스트
            tools_request = {
                "jsonrpc": "2.0",
                "id": self._next_request_id(),
                "method": "tools/list",
                "params": {}
            }
            
            response = await self._send_mcp_request(tools_request)
            
            tools = response.get("result", {}).get("tools", [])
            
            return {
                "status": "connected",
                "mcp_url": self.mcp_url,
                "session_id": self.session_id,
                "available_tools": len(tools),
                "tools": [tool.get("name", "unknown") for tool in tools[:10]],  # 처음 10개만
                "version": "1.0.0"
            }
            
        except Exception as e:
            self.logger.error(f"VictoriaMetrics MCP connection test failed: {str(e)}")
            return {
                "status": "failed",
                "error": str(e),
                "mcp_url": self.mcp_url
            }
    
    async def health_check(self) -> Dict[str, Any]:
        """헬스체크 수행."""
        try:
            return await self.test_connection()
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def query_metrics(self, query: str, time: Optional[str] = None) -> Dict[str, Any]:
        """메트릭 쿼리 실행."""
        if not self._initialized:
            raise MCPClientError("VictoriaMetrics MCP client not initialized")
        
        try:
            query_request = {
                "jsonrpc": "2.0",
                "id": self._next_request_id(),
                "method": "tools/call",
                "params": {
                    "name": "query",
                    "arguments": {
                        "query": query,
                        "time": time or datetime.now().isoformat()
                    }
                }
            }
            
            response = await self._send_mcp_request(query_request)
            
            return {
                "status": "success",
                "query": query,
                "result": response.get("result", {}),
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"VictoriaMetrics query failed: {str(e)}")
            return {
                "status": "error",
                "query": query,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def query_range(self, query: str, start: str, end: str, step: str = "1m") -> Dict[str, Any]:
        """시간 범위 메트릭 쿼리."""
        if not self._initialized:
            raise MCPClientError("VictoriaMetrics MCP client not initialized")
        
        try:
            range_request = {
                "jsonrpc": "2.0",
                "id": self._next_request_id(),
                "method": "tools/call",
                "params": {
                    "name": "query_range",
                    "arguments": {
                        "query": query,
                        "start": start,
                        "end": end,
                        "step": step
                    }
                }
            }
            
            response = await self._send_mcp_request(range_request)
            
            return {
                "status": "success",
                "query": query,
                "start": start,
                "end": end,
                "step": step,
                "result": response.get("result", {}),
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"VictoriaMetrics range query failed: {str(e)}")
            return {
                "status": "error",
                "query": query,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def get_metrics_list(self) -> Dict[str, Any]:
        """사용 가능한 메트릭 목록 조회."""
        if not self._initialized:
            raise MCPClientError("VictoriaMetrics MCP client not initialized")
        
        try:
            metrics_request = {
                "jsonrpc": "2.0",
                "id": self._next_request_id(),
                "method": "tools/call",
                "params": {
                    "name": "metrics",
                    "arguments": {}
                }
            }
            
            response = await self._send_mcp_request(metrics_request)
            
            return {
                "status": "success",
                "metrics": response.get("result", {}),
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"VictoriaMetrics metrics list failed: {str(e)}")
            return {
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def get_labels(self, label_name: Optional[str] = None) -> Dict[str, Any]:
        """레이블 정보 조회."""
        if not self._initialized:
            raise MCPClientError("VictoriaMetrics MCP client not initialized")
        
        try:
            labels_request = {
                "jsonrpc": "2.0",
                "id": self._next_request_id(),
                "method": "tools/call",
                "params": {
                    "name": "labels",
                    "arguments": {} if not label_name else {"label": label_name}
                }
            }
            
            response = await self._send_mcp_request(labels_request)
            
            return {
                "status": "success",
                "labels": response.get("result", {}),
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"VictoriaMetrics labels query failed: {str(e)}")
            return {
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def get_series(self, match: str) -> Dict[str, Any]:
        """시리즈 정보 조회."""
        if not self._initialized:
            raise MCPClientError("VictoriaMetrics MCP client not initialized")
        
        try:
            series_request = {
                "jsonrpc": "2.0",
                "id": self._next_request_id(),
                "method": "tools/call",
                "params": {
                    "name": "series",
                    "arguments": {"match": match}
                }
            }
            
            response = await self._send_mcp_request(series_request)
            
            return {
                "status": "success",
                "series": response.get("result", {}),
                "match": match,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"VictoriaMetrics series query failed: {str(e)}")
            return {
                "status": "error",
                "match": match,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }