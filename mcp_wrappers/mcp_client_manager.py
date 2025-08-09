"""Enhanced MCP Client Manager with Kubescape Integration.

Phase 2.1: 3개 MCP 서버 완전 통합 및 헬스 모니터링 연동.
TeamB Security Agent를 위한 Kubescape MCP 클라이언트 통합 완료.

모든 MCP 클라이언트를 통합 관리하고 K8s 에이전트들에게 
통합된 인터페이스를 제공합니다.
"""

import asyncio
import logging
from datetime import datetime
from typing import Any, Dict, Optional

# MCP 클라이언트들 임포트 (절대 import로 수정)
from agents.shared.mcp_client import KubernetesMCPClient, KomMCPClient
from agents.shared.victoriametrics_mcp_client import VictoriaMetricsMCPClient
from mcp_wrappers.kubescape_mcp.client import KubescapeMCPClient

logger = logging.getLogger(__name__)


class EnhancedMCPClientManager:
    """Enhanced MCP 클라이언트 매니저 (4개 서버 완전 지원)
    
    - kubernetes-mcp-server (Node.js v2.7.0): 21개 kubectl 도구
    - kom-mcp-server (Go v0.0.1): 50개 DevOps 도구  
    - kubescape-mcp-server (v1.0.0): 보안 스캔 및 컴플라이언스
    - victoriametrics-mcp-server (v1.0.0): 시계열 메트릭 및 성능 분석
    """

    def __init__(self) -> None:
        """Initialize enhanced MCP client manager."""
        self.logger = logging.getLogger(__name__)
        
        # MCP 클라이언트들
        self.kubernetes_client = KubernetesMCPClient()
        self.kom_client = KomMCPClient()
        self.kubescape_client = KubescapeMCPClient()
        self.victoriametrics_client = VictoriaMetricsMCPClient()
        
        # 헬스 모니터 (lazy initialization)
        self.health_monitor = None
        
        self._initialized = False
        self._initialization_time: Optional[datetime] = None
        
        # 클라이언트 우선순위 (Critical Path 기준)
        self.client_priority = {
            "kubernetes-mcp": "CRITICAL",      # TeamA, TeamC 블로킹
            "kom-mcp": "HIGH",                 # TeamA 성능 최적화
            "kubescape-mcp": "HIGH",           # TeamB 보안 스캔
            "victoriametrics-mcp": "HIGH"      # 시계열 메트릭 분석
        }

    async def initialize(self) -> bool:
        """MCP 클라이언트들 초기화 (모든 4개 서버 지원)."""
        try:
            self.logger.info("Initializing enhanced MCP client manager...")
            
            # 각 클라이언트 초기화 결과
            initialization_results = {}
            
            # 1. Kubernetes MCP (CRITICAL - 필수)
            try:
                # async context manager 사용
                async with self.kubernetes_client:
                    k8s_result = await self.kubernetes_client.test_connection()
                    initialization_results["kubernetes-mcp"] = {
                        "status": k8s_result.get("status"),
                        "details": k8s_result,
                        "priority": "CRITICAL"
                    }
                    self.logger.info(f"Kubernetes MCP initialized: {k8s_result.get('status')}")
            except Exception as e:
                initialization_results["kubernetes-mcp"] = {
                    "status": "failed",
                    "error": str(e),
                    "priority": "CRITICAL"
                }
                self.logger.error(f"Kubernetes MCP initialization failed: {str(e)}")
            
            # 2. kom MCP (HIGH priority)
            try:
                # async context manager 사용
                async with self.kom_client:
                    kom_result = await self.kom_client.test_connection()
                    initialization_results["kom-mcp"] = {
                        "status": kom_result.get("status"),
                        "details": kom_result,
                        "priority": "HIGH"
                    }
                    self.logger.info(f"kom MCP initialized: {kom_result.get('status')} - {kom_result.get('tools_count', 0)} tools")
            except Exception as e:
                initialization_results["kom-mcp"] = {
                    "status": "failed",
                    "error": str(e),
                    "priority": "HIGH"
                }
                self.logger.warning(f"kom MCP initialization failed: {str(e)}")
            
            # 3. Kubescape MCP (HIGH priority)
            try:
                # async context manager 사용
                async with self.kubescape_client:
                    kubescape_result = await self.kubescape_client.test_connection()
                    initialization_results["kubescape-mcp"] = {
                        "status": kubescape_result.get("status"),
                        "details": kubescape_result,
                        "priority": "HIGH"
                    }
                    self.logger.info(f"Kubescape MCP initialized: {kubescape_result.get('status')} - {len(kubescape_result.get('frameworks_supported', []))} frameworks")
            except Exception as e:
                initialization_results["kubescape-mcp"] = {
                    "status": "failed", 
                    "error": str(e),
                    "priority": "HIGH"
                }
                self.logger.warning(f"Kubescape MCP initialization failed: {str(e)}")
            
            # 4. VictoriaMetrics MCP (HIGH priority) - 새로 추가
            try:
                # async context manager 사용
                async with self.victoriametrics_client:
                    vm_result = await self.victoriametrics_client.test_connection()
                    initialization_results["victoriametrics-mcp"] = {
                        "status": vm_result.get("status"),
                        "details": vm_result,
                        "priority": "HIGH"
                    }
                    self.logger.info(f"VictoriaMetrics MCP initialized: {vm_result.get('status')} - {vm_result.get('available_tools', 0)} tools")
            except Exception as e:
                initialization_results["victoriametrics-mcp"] = {
                    "status": "failed", 
                    "error": str(e),
                    "priority": "HIGH"
                }
                self.logger.warning(f"VictoriaMetrics MCP initialization failed: {str(e)}")

            # 초기화 성공 조건 판단
            kubernetes_ok = initialization_results["kubernetes-mcp"]["status"] in ["connected", "healthy"]
            
            if kubernetes_ok:
                self._initialized = True
                self._initialization_time = datetime.now()
                
                # 헬스 모니터 시작 (백그라운드에서)
                asyncio.create_task(self._initialize_health_monitor())
                
                # 초기화 요약
                successful_clients = sum(1 for r in initialization_results.values() 
                                       if r["status"] in ["connected", "healthy"])
                total_clients = len(initialization_results)
                
                self.logger.info(
                    f"Enhanced MCP client manager initialized successfully: "
                    f"{successful_clients}/{total_clients} clients online. "
                    f"Critical Path: {'✅ UNBLOCKED' if kubernetes_ok else '❌ BLOCKED'}"
                )
                
                # 상세 상태 로그
                for client_name, result in initialization_results.items():
                    status_emoji = "✅" if result["status"] in ["connected", "healthy"] else "❌"
                    self.logger.info(f"  {status_emoji} {client_name}: {result['status']} ({result['priority']})")
                
                return True
            else:
                self.logger.error(
                    "MCP initialization failed - Kubernetes MCP server is CRITICAL for TeamA/TeamC operations"
                )
                return False

        except Exception as e:
            self.logger.error(f"Failed to initialize enhanced MCP clients: {str(e)}")
            return False

    async def _initialize_health_monitor(self) -> None:
        """헬스 모니터 초기화 (백그라운드)"""
        try:
            from mcp_wrappers.health_monitor import MCPHealthMonitor
            
            self.health_monitor = MCPHealthMonitor(
                check_interval=60,           # 1분마다 헬스체크
                performance_check_interval=300,  # 5분마다 성능 체크
                max_recovery_attempts=3
            )
            
            await self.health_monitor.start_monitoring()
            self.logger.info("MCP health monitoring started successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize health monitor: {str(e)}")

    def is_initialized(self) -> bool:
        """초기화 상태 확인."""
        return self._initialized

    def get_kubernetes_client(self) -> KubernetesMCPClient:
        """Kubernetes MCP 클라이언트 반환."""
        if not self._initialized:
            raise Exception("Enhanced MCP client manager not initialized")
        return self.kubernetes_client
    
    def get_kom_client(self) -> KomMCPClient:
        """kom MCP 클라이언트 반환."""
        if not self._initialized:
            raise Exception("Enhanced MCP client manager not initialized")
        return self.kom_client
    
    def get_kubescape_client(self) -> KubescapeMCPClient:
        """Kubescape MCP 클라이언트 반환."""
        if not self._initialized:
            raise Exception("Enhanced MCP client manager not initialized")
        return self.kubescape_client
    
    def get_victoriametrics_client(self) -> VictoriaMetricsMCPClient:
        """VictoriaMetrics MCP 클라이언트 반환."""
        if not self._initialized:
            raise Exception("Enhanced MCP client manager not initialized")
        return self.victoriametrics_client

    async def health_check(self) -> Dict[str, Any]:
        """전체 MCP 클라이언트 헬스체크 (4개 서버 완전 지원)."""
        if not self._initialized:
            return {
                "status": "not_initialized",
                "error": "MCP client manager not initialized",
                "timestamp": datetime.now().isoformat()
            }
        
        try:
            # 모든 클라이언트 헬스체크 병렬 실행
            health_tasks = {
                "kubernetes-mcp": self._check_client_health(self.kubernetes_client, "kubernetes-mcp"),
                "kom-mcp": self._check_client_health(self.kom_client, "kom-mcp"),
                "kubescape-mcp": self._check_kubescape_health(),
                "victoriametrics-mcp": self._check_victoriametrics_health()
            }
            
            results = await asyncio.gather(*health_tasks.values(), return_exceptions=True)
            
            # 결과 집계
            health_status = {}
            overall_status = "healthy"
            critical_failures = []
            
            for i, (client_name, task) in enumerate(health_tasks.items()):
                result = results[i]
                
                if isinstance(result, Exception):
                    health_status[client_name] = {
                        "status": "error",
                        "error": str(result),
                        "priority": self.client_priority.get(client_name, "UNKNOWN"),
                        "response_time_ms": 0
                    }
                    
                    if self.client_priority.get(client_name) == "CRITICAL":
                        critical_failures.append(client_name)
                        overall_status = "critical"
                    elif overall_status not in ["critical", "degraded"]:
                        overall_status = "degraded"
                        
                else:
                    health_status[client_name] = result
                    if result["status"] not in ["connected", "healthy"]:
                        if self.client_priority.get(client_name) == "CRITICAL":
                            critical_failures.append(client_name)
                            overall_status = "critical"
                        elif overall_status == "healthy":
                            overall_status = "degraded"

            # 헬스 모니터 상태 추가
            health_monitor_status = None
            if self.health_monitor:
                try:
                    health_monitor_status = self.health_monitor.get_health_status()
                except Exception as e:
                    health_monitor_status = {"error": f"Health monitor error: {str(e)}"}

            return {
                "status": overall_status,
                "clients": health_status,
                "critical_failures": critical_failures,
                "health_monitor": health_monitor_status,
                "initialization_time": self._initialization_time.isoformat() if self._initialization_time else None,
                "uptime_seconds": (datetime.now() - self._initialization_time).total_seconds() if self._initialization_time else 0,
                "timestamp": datetime.now().isoformat()
            }

        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

    async def _check_client_health(self, client: Any, client_name: str) -> Dict[str, Any]:
        """개별 클라이언트 헬스체크 (Context Manager 패턴 사용)"""
        start_time = datetime.now()
        
        try:
            # Context Manager를 사용하여 클라이언트 헬스체크
            async with client:
                if hasattr(client, 'health_check'):
                    result = await client.health_check()
                elif hasattr(client, 'test_connection'):
                    result = await client.test_connection()
                else:
                    return {
                        "status": "unsupported",
                        "error": "No health check method available",
                        "priority": self.client_priority.get(client_name, "UNKNOWN"),
                        "response_time_ms": 0
                    }
            
            response_time = (datetime.now() - start_time).total_seconds() * 1000
            
            return {
                "status": result.get("status", "unknown"),
                "details": result,
                "priority": self.client_priority.get(client_name, "UNKNOWN"),
                "response_time_ms": response_time
            }
            
        except Exception as e:
            response_time = (datetime.now() - start_time).total_seconds() * 1000
            return {
                "status": "failed",
                "error": str(e),
                "priority": self.client_priority.get(client_name, "UNKNOWN"),
                "response_time_ms": response_time
            }

    async def _check_kubescape_health(self) -> Dict[str, Any]:
        """Kubescape MCP 클라이언트 헬스체크 (특별 처리)"""
        start_time = datetime.now()
        
        try:
            async with self.kubescape_client:
                result = await self.kubescape_client.health_check()
                
            response_time = (datetime.now() - start_time).total_seconds() * 1000
            
            return {
                "status": result.get("status", "unknown"),
                "details": result,
                "priority": "HIGH",
                "response_time_ms": response_time
            }
            
        except Exception as e:
            response_time = (datetime.now() - start_time).total_seconds() * 1000
            return {
                "status": "failed",
                "error": str(e),
                "priority": "HIGH",
                "response_time_ms": response_time
            }
    
    async def _check_victoriametrics_health(self) -> Dict[str, Any]:
        """VictoriaMetrics MCP 클라이언트 헬스체크 (특별 처리)"""
        start_time = datetime.now()
        
        try:
            async with self.victoriametrics_client:
                result = await self.victoriametrics_client.health_check()
                
            response_time = (datetime.now() - start_time).total_seconds() * 1000
            
            return {
                "status": result.get("status", "unknown"),
                "details": result,
                "priority": "HIGH",
                "response_time_ms": response_time
            }
            
        except Exception as e:
            response_time = (datetime.now() - start_time).total_seconds() * 1000
            return {
                "status": "failed",
                "error": str(e),
                "priority": "HIGH",
                "response_time_ms": response_time
            }

    async def get_performance_report(self) -> Dict[str, Any]:
        """성능 리포트 생성 (헬스 모니터 연동)"""
        if not self.health_monitor:
            return {
                "status": "unavailable",
                "message": "Health monitor not initialized"
            }
        
        try:
            return self.health_monitor.get_performance_report()
        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }

    async def get_mcp_capabilities(self) -> Dict[str, Any]:
        """전체 MCP 서버 기능 요약"""
        capabilities = {
            "kubernetes-mcp": {
                "version": "v2.7.0",
                "type": "kubectl_operations",
                "tools_count": 21,
                "key_features": [
                    "Pod management",
                    "Node operations", 
                    "Namespace management",
                    "Resource monitoring",
                    "Cluster info"
                ],
                "priority": "CRITICAL"
            },
            "kom-mcp": {
                "version": "v0.0.1", 
                "type": "devops_tools",
                "tools_count": 50,
                "key_features": [
                    "Multi-cluster management",
                    "50 built-in DevOps tools",
                    "Resource distribution analysis",
                    "Performance optimization",
                    "Workflow automation"
                ],
                "priority": "HIGH"
            },
            "kubescape-mcp": {
                "version": "v1.0.0",
                "type": "security_compliance", 
                "tools_count": 3,
                "key_features": [
                    "Security scanning (NSA, MITRE, CIS)",
                    "Compliance checking",
                    "Vulnerability assessment",
                    "Risk scoring",
                    "Framework support (4 frameworks)"
                ],
                "priority": "HIGH"
            },
            "victoriametrics-mcp": {
                "version": "v1.0.0",
                "type": "time_series_metrics",
                "tools_count": 7,
                "key_features": [
                    "Time-series metrics collection",
                    "Performance trend analysis", 
                    "AI-powered anomaly detection",
                    "Query optimization (3x faster)",
                    "Alerting rules management"
                ],
                "priority": "HIGH"
            }
        }
        
        # 실시간 가용성 상태 추가
        if self._initialized:
            health_status = await self.health_check()
            
            for server_name in capabilities:
                client_health = health_status.get("clients", {}).get(server_name, {})
                capabilities[server_name]["availability"] = {
                    "status": client_health.get("status", "unknown"),
                    "response_time_ms": client_health.get("response_time_ms", 0)
                }
        
        return {
            "total_servers": len(capabilities),
            "total_tools": sum(cap["tools_count"] for cap in capabilities.values()),
            "critical_servers": sum(1 for cap in capabilities.values() if cap["priority"] == "CRITICAL"),
            "capabilities": capabilities,
            "integration_status": "complete" if self._initialized else "pending"
        }

    async def shutdown(self) -> None:
        """MCP 클라이언트 매니저 종료"""
        try:
            self.logger.info("Shutting down enhanced MCP client manager...")
            
            # 헬스 모니터 중지
            if self.health_monitor:
                await self.health_monitor.stop_monitoring()
            
            # Kubescape 세션 정리
            if hasattr(self.kubescape_client, 'session') and self.kubescape_client.session:
                await self.kubescape_client.session.close()
            
            # VictoriaMetrics 세션 정리
            if hasattr(self.victoriametrics_client, 'session') and self.victoriametrics_client.session:
                await self.victoriametrics_client.session.close()
            
            self._initialized = False
            self.logger.info("Enhanced MCP client manager shutdown completed")
            
        except Exception as e:
            self.logger.error(f"Error during shutdown: {str(e)}")


# 전역 Enhanced MCP 클라이언트 매니저 인스턴스
_enhanced_mcp_manager: Optional[EnhancedMCPClientManager] = None


async def get_enhanced_mcp_manager() -> EnhancedMCPClientManager:
    """전역 Enhanced MCP 클라이언트 매니저 반환."""
    global _enhanced_mcp_manager

    if _enhanced_mcp_manager is None:
        _enhanced_mcp_manager = EnhancedMCPClientManager()
        await _enhanced_mcp_manager.initialize()

    return _enhanced_mcp_manager


def get_enhanced_mcp_manager_sync() -> Optional[EnhancedMCPClientManager]:
    """동기 방식으로 Enhanced MCP 클라이언트 매니저 반환 (초기화 후 사용)."""
    global _enhanced_mcp_manager
    return _enhanced_mcp_manager