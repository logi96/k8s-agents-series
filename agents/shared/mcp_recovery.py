"""MCP 자동 복구 메커니즘.

Phase 2.1: MCP 에러 발생 시 자동으로 복구를 시도하는 시스템입니다.
연결 재시도, 서버 상태 확인, 대안 작업 제안 등을 자동으로 수행합니다.
"""

import asyncio
import json
import logging
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .mcp_errors import (
    MCPErrorType,
    MCPErrorInfo,
    MCPClientError,
    MCPConnectionError,
    get_error_classifier
)


class MCPRecoveryManager:
    """MCP 자동 복구 관리자.
    
    다양한 MCP 에러 상황에서 자동 복구를 시도하고 결과를 제공합니다.
    """
    
    def __init__(self) -> None:
        """MCPRecoveryManager 초기화."""
        self.logger = logging.getLogger(__name__)
        self.recovery_attempts_log: List[Dict[str, Any]] = []
        self.max_recovery_attempts = 2  # 최대 복구 시도 횟수
        self.recovery_timeout = 15  # 복구 시도 타임아웃 (초)
        
        # 복구 성공률 추적
        self.recovery_stats = {
            "total_attempts": 0,
            "successful_recoveries": 0,
            "failed_recoveries": 0,
            "by_error_type": {}
        }
    
    async def attempt_recovery(
        self,
        error_info: MCPErrorInfo,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """자동 복구 시도.
        
        Args:
            error_info: 분류된 에러 정보
            context: 추가 컨텍스트 (쿼리, 사용자 정보 등)
            
        Returns:
            복구 시도 결과 상세 정보
        """
        recovery_result = {
            "attempted": True,
            "successful": False,
            "recovery_time": 0.0,
            "actions_taken": [],
            "alternative_suggestion": None,
            "recovered_data": None,
            "next_steps": [],
            "error_type": error_info.error_type.value
        }
        
        start_time = datetime.now()
        
        try:
            # 복구 시도 로깅 시작
            self.logger.info(f"Starting recovery attempt for {error_info.error_type.value}")
            self._log_recovery_attempt(error_info, context, "started")
            
            # 에러 타입별 복구 전략 실행
            if error_info.error_type == MCPErrorType.CONNECTION_FAILED:
                recovery_result.update(await self._recover_connection_failed(error_info, context))
                
            elif error_info.error_type == MCPErrorType.TIMEOUT:
                recovery_result.update(await self._recover_timeout(error_info, context))
                
            elif error_info.error_type == MCPErrorType.RESOURCE_NOT_FOUND:
                recovery_result.update(await self._recover_resource_not_found(error_info, context))
                
            elif error_info.error_type == MCPErrorType.PERMISSION_DENIED:
                recovery_result.update(await self._recover_permission_denied(error_info, context))
                
            elif error_info.error_type == MCPErrorType.AUTHENTICATION_FAILED:
                recovery_result.update(await self._recover_authentication_failed(error_info, context))
                
            elif error_info.error_type == MCPErrorType.SERVER_ERROR:
                recovery_result.update(await self._recover_server_error(error_info, context))
                
            elif error_info.error_type == MCPErrorType.CLUSTER_UNAVAILABLE:
                recovery_result.update(await self._recover_cluster_unavailable(error_info, context))
                
            elif error_info.error_type == MCPErrorType.NETWORK_ERROR:
                recovery_result.update(await self._recover_network_error(error_info, context))
                
            else:
                # 기타 에러의 경우 기본 복구 시도
                recovery_result.update(await self._recover_unknown_error(error_info, context))
            
            # 복구 시간 계산
            end_time = datetime.now()
            recovery_result["recovery_time"] = (end_time - start_time).total_seconds()
            
            # 복구 성공률 업데이트
            self._update_recovery_stats(error_info.error_type, recovery_result["successful"])
            
            # 복구 시도 로깅 완료
            self._log_recovery_attempt(error_info, context, "completed", recovery_result)
            
            return recovery_result
            
        except Exception as e:
            # 복구 과정에서 오류 발생
            self.logger.error(f"Recovery attempt failed: {str(e)}")
            recovery_result.update({
                "successful": False,
                "actions_taken": [f"복구 시도 중 오류 발생: {str(e)}"],
                "alternative_suggestion": "수동으로 문제를 해결해주세요"
            })
            
            end_time = datetime.now()
            recovery_result["recovery_time"] = (end_time - start_time).total_seconds()
            
            self._update_recovery_stats(error_info.error_type, False)
            self._log_recovery_attempt(error_info, context, "failed", recovery_result)
            
            return recovery_result
    
    async def _recover_connection_failed(
        self, 
        error_info: MCPErrorInfo, 
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """연결 실패 복구 시도."""
        result = {
            "actions_taken": [],
            "next_steps": ["MCP 서버 재시작", "네트워크 설정 확인", "방화벽 설정 점검"]
        }
        
        try:
            # 1. MCP 서버 프로세스 상태 확인
            result["actions_taken"].append("MCP 서버 프로세스 상태 확인")
            server_status = await self._check_mcp_server_status()
            
            if not server_status["running"]:
                # 2. MCP 서버 재시작 시도
                result["actions_taken"].append("MCP 서버 재시작 시도")
                restart_success = await self._attempt_mcp_server_restart()
                
                if restart_success:
                    # 3. 연결 재테스트
                    result["actions_taken"].append("연결 재테스트")
                    connection_test = await self._test_mcp_connection()
                    
                    if connection_test["success"]:
                        result.update({
                            "successful": True,
                            "alternative_suggestion": "MCP 서버가 복구되었습니다. 다시 시도해보세요.",
                            "recovered_data": connection_test
                        })
                        return result
            
            # 복구 실패 시 대안 제안
            result.update({
                "successful": False,
                "alternative_suggestion": "MCP 서버 수동 재시작이 필요합니다: docker restart kubernetes-mcp-server"
            })
            
        except Exception as e:
            result["actions_taken"].append(f"연결 복구 시도 중 오류: {str(e)}")
        
        return result
    
    async def _recover_timeout(
        self, 
        error_info: MCPErrorInfo, 
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """타임아웃 복구 시도."""
        result = {
            "actions_taken": [],
            "next_steps": ["더 단순한 쿼리 시도", "네트워크 상태 확인", "클러스터 부하 점검"]
        }
        
        try:
            # 1. 단순한 연결 테스트 수행
            result["actions_taken"].append("간단한 연결 테스트 수행")
            simple_test = await asyncio.wait_for(
                self._simple_mcp_test(), 
                timeout=5.0
            )
            
            if simple_test["success"]:
                result.update({
                    "successful": True,
                    "alternative_suggestion": "연결은 정상입니다. 더 간단한 명령어로 시도해보세요 (예: '노드 목록')",
                    "recovered_data": {"connection_status": "healthy"}
                })
            else:
                result.update({
                    "successful": False,
                    "alternative_suggestion": "네트워크 연결이 불안정합니다. 잠시 후 다시 시도해보세요."
                })
                
        except asyncio.TimeoutError:
            result["actions_taken"].append("간단한 테스트도 타임아웃")
            result.update({
                "successful": False,
                "alternative_suggestion": "심각한 네트워크 문제가 있습니다. 시스템 관리자에게 문의하세요."
            })
        except Exception as e:
            result["actions_taken"].append(f"타임아웃 복구 시도 중 오류: {str(e)}")
            result["successful"] = False
        
        return result
    
    async def _recover_resource_not_found(
        self, 
        error_info: MCPErrorInfo, 
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """리소스 미발견 복구 시도."""
        result = {
            "actions_taken": [],
            "next_steps": ["리소스 이름 확인", "네임스페이스 확인", "사용 가능한 리소스 조회"]
        }
        
        try:
            # 1. 사용 가능한 네임스페이스 조회 시도
            result["actions_taken"].append("사용 가능한 네임스페이스 조회")
            namespaces = await self._get_available_namespaces()
            
            if namespaces["success"]:
                available_ns = namespaces.get("namespaces", [])
                if available_ns:
                    result.update({
                        "successful": True,
                        "alternative_suggestion": f"사용 가능한 네임스페이스: {', '.join(available_ns[:3])}",
                        "recovered_data": {"available_namespaces": available_ns}
                    })
                else:
                    result.update({
                        "successful": False,
                        "alternative_suggestion": "접근 가능한 네임스페이스가 없습니다. 권한을 확인하세요."
                    })
            else:
                result.update({
                    "successful": False,
                    "alternative_suggestion": "리소스 정보를 조회할 수 없습니다. 클러스터 연결을 확인하세요."
                })
                
        except Exception as e:
            result["actions_taken"].append(f"리소스 복구 시도 중 오류: {str(e)}")
            result["successful"] = False
        
        return result
    
    async def _recover_permission_denied(
        self, 
        error_info: MCPErrorInfo, 
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """권한 거부 복구 시도."""
        result = {
            "actions_taken": [],
            "next_steps": ["RBAC 권한 확인", "서비스 계정 점검", "클러스터 관리자 문의"]
        }
        
        try:
            # 1. 현재 사용자의 권한 확인
            result["actions_taken"].append("현재 사용자 권한 확인")
            permissions = await self._check_current_permissions()
            
            if permissions["success"]:
                allowed_actions = permissions.get("allowed_actions", [])
                result.update({
                    "successful": False,  # 권한 문제는 자동 복구 불가
                    "alternative_suggestion": f"현재 허용된 작업: {', '.join(allowed_actions[:3])}" if allowed_actions else "권한이 매우 제한적입니다",
                    "recovered_data": {"current_permissions": allowed_actions}
                })
            else:
                result.update({
                    "successful": False,
                    "alternative_suggestion": "권한 정보를 확인할 수 없습니다. kubectl auth can-i --list 명령어를 사용하세요."
                })
                
        except Exception as e:
            result["actions_taken"].append(f"권한 복구 시도 중 오류: {str(e)}")
            result["successful"] = False
        
        return result
    
    async def _recover_authentication_failed(
        self, 
        error_info: MCPErrorInfo, 
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """인증 실패 복구 시도."""
        result = {
            "actions_taken": [],
            "next_steps": ["kubeconfig 확인", "토큰 갱신", "클러스터 컨텍스트 확인"]
        }
        
        try:
            # 1. kubeconfig 상태 확인
            result["actions_taken"].append("kubeconfig 상태 확인")
            kubeconfig_status = await self._check_kubeconfig_status()
            
            if kubeconfig_status["valid"]:
                result.update({
                    "successful": False,  # 인증 문제는 자동 복구 어려움
                    "alternative_suggestion": "kubeconfig는 유효하지만 인증에 실패했습니다. 토큰이 만료되었을 수 있습니다.",
                    "recovered_data": kubeconfig_status
                })
            else:
                result.update({
                    "successful": False,
                    "alternative_suggestion": "kubeconfig 파일에 문제가 있습니다. 클러스터 관리자에게 문의하세요."
                })
                
        except Exception as e:
            result["actions_taken"].append(f"인증 복구 시도 중 오류: {str(e)}")
            result["successful"] = False
        
        return result
    
    async def _recover_server_error(
        self, 
        error_info: MCPErrorInfo, 
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """서버 에러 복구 시도."""
        result = {
            "actions_taken": [],
            "next_steps": ["잠시 대기 후 재시도", "MCP 서버 로그 확인", "시스템 관리자 문의"]
        }
        
        try:
            # 1. 잠시 대기 후 재시도
            result["actions_taken"].append("잠시 대기 후 연결 재시도")
            await asyncio.sleep(2)  # 2초 대기
            
            retry_test = await self._simple_mcp_test()
            if retry_test["success"]:
                result.update({
                    "successful": True,
                    "alternative_suggestion": "서버가 복구되었습니다. 다시 시도해보세요.",
                    "recovered_data": retry_test
                })
            else:
                result.update({
                    "successful": False,
                    "alternative_suggestion": "서버 문제가 지속되고 있습니다. 잠시 후 다시 시도하세요."
                })
                
        except Exception as e:
            result["actions_taken"].append(f"서버 에러 복구 시도 중 오류: {str(e)}")
            result["successful"] = False
        
        return result
    
    async def _recover_cluster_unavailable(
        self, 
        error_info: MCPErrorInfo, 
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """클러스터 접근 불가 복구 시도."""
        result = {
            "actions_taken": [],
            "next_steps": ["클러스터 상태 확인", "네트워크 연결 점검", "클러스터 관리자 문의"]
        }
        
        try:
            # 1. 클러스터 기본 연결성 테스트
            result["actions_taken"].append("클러스터 기본 연결성 테스트")
            cluster_test = await self._test_cluster_connectivity()
            
            if cluster_test["reachable"]:
                result.update({
                    "successful": False,  # 접근은 되지만 클러스터 문제
                    "alternative_suggestion": "클러스터에 연결되지만 서비스가 불안정합니다.",
                    "recovered_data": cluster_test
                })
            else:
                result.update({
                    "successful": False,
                    "alternative_suggestion": "클러스터에 전혀 접근할 수 없습니다. 네트워크나 클러스터 상태를 확인하세요."
                })
                
        except Exception as e:
            result["actions_taken"].append(f"클러스터 복구 시도 중 오류: {str(e)}")
            result["successful"] = False
        
        return result
    
    async def _recover_network_error(
        self, 
        error_info: MCPErrorInfo, 
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """네트워크 에러 복구 시도."""
        result = {
            "actions_taken": [],
            "next_steps": ["네트워크 연결 확인", "DNS 설정 점검", "프록시 설정 확인"]
        }
        
        try:
            # 1. 기본 네트워크 연결성 테스트
            result["actions_taken"].append("기본 네트워크 연결성 테스트")
            network_test = await self._test_network_connectivity()
            
            if network_test["connected"]:
                result.update({
                    "successful": True,
                    "alternative_suggestion": "네트워크 연결이 복구되었습니다. 다시 시도해보세요.",
                    "recovered_data": network_test
                })
            else:
                result.update({
                    "successful": False,
                    "alternative_suggestion": "네트워크 연결에 문제가 있습니다. 인터넷 연결을 확인하세요."
                })
                
        except Exception as e:
            result["actions_taken"].append(f"네트워크 복구 시도 중 오류: {str(e)}")
            result["successful"] = False
        
        return result
    
    async def _recover_unknown_error(
        self, 
        error_info: MCPErrorInfo, 
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """알 수 없는 에러 복구 시도."""
        result = {
            "actions_taken": ["기본 연결 테스트 수행"],
            "next_steps": ["로그 확인", "시스템 관리자 문의", "재시도"]
        }
        
        try:
            # 기본적인 연결 테스트만 수행
            basic_test = await self._simple_mcp_test()
            if basic_test["success"]:
                result.update({
                    "successful": True,
                    "alternative_suggestion": "기본 연결은 정상입니다. 다시 시도해보세요.",
                    "recovered_data": basic_test
                })
            else:
                result.update({
                    "successful": False,
                    "alternative_suggestion": "문제의 원인을 파악할 수 없습니다. 로그를 확인하거나 지원팀에 문의하세요."
                })
                
        except Exception as e:
            result["actions_taken"].append(f"기본 복구 시도 중 오류: {str(e)}")
            result["successful"] = False
        
        return result
    
    # 유틸리티 메서드들
    async def _check_mcp_server_status(self) -> Dict[str, Any]:
        """MCP 서버 상태 확인."""
        try:
            # 프로세스 확인 (예시)
            proc = await asyncio.create_subprocess_exec(
                "pgrep", "-f", "mcp-server",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await proc.communicate()
            
            return {
                "running": proc.returncode == 0,
                "process_id": stdout.decode().strip() if stdout else None
            }
            
        except Exception as e:
            return {"running": False, "error": str(e)}
    
    async def _attempt_mcp_server_restart(self) -> bool:
        """MCP 서버 재시작 시도."""
        try:
            # Docker 컨테이너 재시작 시도 (예시)
            proc = await asyncio.create_subprocess_exec(
                "docker", "restart", "kubernetes-mcp-server",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            await proc.communicate()
            return proc.returncode == 0
            
        except Exception:
            return False
    
    async def _test_mcp_connection(self) -> Dict[str, Any]:
        """MCP 연결 테스트."""
        try:
            # 실제 MCP 클라이언트를 사용한 연결 테스트
            from .mcp_client import KubernetesMCPClient
            
            client = KubernetesMCPClient()
            result = await client.test_connection()
            
            return {
                "success": result.get("status") == "connected",
                "details": result
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _simple_mcp_test(self) -> Dict[str, Any]:
        """간단한 MCP 테스트."""
        try:
            # 가장 기본적인 연결 테스트
            from .mcp_client import KubernetesMCPClient
            
            client = KubernetesMCPClient()
            result = await asyncio.wait_for(client.test_connection(), timeout=5.0)
            
            return {
                "success": result.get("status") == "connected",
                "response_time": "< 5s"
            }
            
        except asyncio.TimeoutError:
            return {"success": False, "error": "timeout"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _get_available_namespaces(self) -> Dict[str, Any]:
        """사용 가능한 네임스페이스 조회."""
        try:
            from .mcp_client import KubernetesMCPClient
            
            client = KubernetesMCPClient()
            result = await client.list_namespaces()
            
            if result.get("status") == "success":
                namespaces = []
                for ns_data in result.get("namespaces", []):
                    if isinstance(ns_data, dict) and "metadata" in ns_data:
                        namespaces.append(ns_data["metadata"]["name"])
                
                return {"success": True, "namespaces": namespaces}
            else:
                return {"success": False, "error": result.get("error")}
                
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _check_current_permissions(self) -> Dict[str, Any]:
        """현재 사용자 권한 확인."""
        try:
            # kubectl auth can-i --list 실행
            proc = await asyncio.create_subprocess_exec(
                "kubectl", "auth", "can-i", "--list",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await proc.communicate()
            
            if proc.returncode == 0:
                # 출력 파싱하여 허용된 작업 목록 생성
                output = stdout.decode()
                allowed_actions = []
                for line in output.split('\n'):
                    if 'get' in line or 'list' in line:
                        allowed_actions.append(line.strip())
                
                return {"success": True, "allowed_actions": allowed_actions[:10]}  # 최대 10개
            else:
                return {"success": False, "error": stderr.decode()}
                
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _check_kubeconfig_status(self) -> Dict[str, Any]:
        """kubeconfig 상태 확인."""
        try:
            # kubectl config view 실행
            proc = await asyncio.create_subprocess_exec(
                "kubectl", "config", "view", "--output=json",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await proc.communicate()
            
            if proc.returncode == 0:
                config_data = json.loads(stdout.decode())
                return {
                    "valid": True,
                    "current_context": config_data.get("current-context"),
                    "clusters": len(config_data.get("clusters", [])),
                    "users": len(config_data.get("users", []))
                }
            else:
                return {"valid": False, "error": stderr.decode()}
                
        except Exception as e:
            return {"valid": False, "error": str(e)}
    
    async def _test_cluster_connectivity(self) -> Dict[str, Any]:
        """클러스터 연결성 테스트."""
        try:
            # kubectl cluster-info 실행
            proc = await asyncio.create_subprocess_exec(
                "kubectl", "cluster-info",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await proc.communicate()
            
            return {
                "reachable": proc.returncode == 0,
                "info": stdout.decode() if stdout else stderr.decode()
            }
            
        except Exception as e:
            return {"reachable": False, "error": str(e)}
    
    async def _test_network_connectivity(self) -> Dict[str, Any]:
        """네트워크 연결성 테스트."""
        try:
            # 간단한 DNS 테스트
            proc = await asyncio.create_subprocess_exec(
                "nslookup", "kubernetes.default.svc.cluster.local",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await proc.communicate()
            
            return {
                "connected": proc.returncode == 0,
                "dns_resolution": stdout.decode() if stdout else None
            }
            
        except Exception as e:
            return {"connected": False, "error": str(e)}
    
    def _log_recovery_attempt(
        self, 
        error_info: MCPErrorInfo, 
        context: Optional[Dict[str, Any]], 
        status: str,
        result: Optional[Dict[str, Any]] = None
    ) -> None:
        """복구 시도 로깅."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "error_type": error_info.error_type.value,
            "status": status,
            "context": context,
            "result": result
        }
        
        self.recovery_attempts_log.append(log_entry)
        
        # 로그 크기 제한 (최대 100개)
        if len(self.recovery_attempts_log) > 100:
            self.recovery_attempts_log = self.recovery_attempts_log[-100:]
    
    def _update_recovery_stats(self, error_type: MCPErrorType, successful: bool) -> None:
        """복구 통계 업데이트."""
        self.recovery_stats["total_attempts"] += 1
        
        if successful:
            self.recovery_stats["successful_recoveries"] += 1
        else:
            self.recovery_stats["failed_recoveries"] += 1
        
        error_type_key = error_type.value
        if error_type_key not in self.recovery_stats["by_error_type"]:
            self.recovery_stats["by_error_type"][error_type_key] = {
                "attempts": 0, "successes": 0
            }
        
        self.recovery_stats["by_error_type"][error_type_key]["attempts"] += 1
        if successful:
            self.recovery_stats["by_error_type"][error_type_key]["successes"] += 1
    
    def get_recovery_stats(self) -> Dict[str, Any]:
        """복구 통계 조회."""
        stats = self.recovery_stats.copy()
        
        # 성공률 계산
        if stats["total_attempts"] > 0:
            stats["success_rate"] = stats["successful_recoveries"] / stats["total_attempts"]
        else:
            stats["success_rate"] = 0.0
        
        # 에러 타입별 성공률 계산
        for error_type, type_stats in stats["by_error_type"].items():
            if type_stats["attempts"] > 0:
                type_stats["success_rate"] = type_stats["successes"] / type_stats["attempts"]
            else:
                type_stats["success_rate"] = 0.0
        
        return stats


# 전역 복구 관리자 인스턴스
_recovery_manager: Optional[MCPRecoveryManager] = None


def get_recovery_manager() -> MCPRecoveryManager:
    """전역 복구 관리자 인스턴스 반환."""
    global _recovery_manager
    
    if _recovery_manager is None:
        _recovery_manager = MCPRecoveryManager()
    
    return _recovery_manager