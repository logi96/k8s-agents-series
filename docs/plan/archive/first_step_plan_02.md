# CLI ↔ Agent ↔ MCP 연결 완성 - Phase 2.1~2.3 실행 계획서

## 🎯 Phase 2: 에러 처리 및 복원력 강화

**목표**: 모든 에러 시나리오에 대한 체계적 처리 및 사용자 친화적 경험 제공  
**우선순위**: 높음 (사용자 경험 핵심)  
**예상 소요시간**: 8-12시간  
**전제조건**: Phase 1.3 완료 (ChatSession 통합 테스트 통과)

---

## 📋 Phase 2 전체 개요

### Phase 2.1: MCP 에러 시나리오별 처리 구현
- MCP 서버 연결 실패, 권한 부족, 리소스 없음, 타임아웃 등 체계적 분류
- 각 에러 타입별 적절한 예외 처리 및 복구 전략

### Phase 2.2: 사용자 친화적 에러 메시지 구현
- 기술적 에러를 이해하기 쉬운 한국어 메시지로 변환
- Rich 포맷팅을 활용한 시각적 개선 및 해결책 제시

### Phase 2.3: Graceful Degradation 구현
- MCP 서버 비활성화 시에도 기본 기능 제공
- 오프라인 모드 도움말 및 문제 해결 가이드

---

## 🚨 Phase 2.1: MCP 에러 시나리오별 처리 구현

### 작업 1: 에러 분류 시스템 구축

#### 신규 파일 생성: `agents/shared/mcp_errors.py`

```python
"""MCP 에러 처리 전용 모듈.

K8s MCP 서버와의 통신에서 발생할 수 있는 모든 에러를 분류하고
적절한 처리 방법을 제공합니다.
"""

from enum import Enum
from typing import Dict, List, Optional
from dataclasses import dataclass


class MCPErrorType(Enum):
    """MCP 에러 유형 분류"""
    CONNECTION_FAILED = "connection_failed"
    TIMEOUT = "timeout"
    AUTHENTICATION_FAILED = "auth_failed"
    PERMISSION_DENIED = "permission_denied"
    RESOURCE_NOT_FOUND = "resource_not_found"
    INVALID_REQUEST = "invalid_request"
    SERVER_ERROR = "server_error"
    CLUSTER_UNAVAILABLE = "cluster_unavailable"
    NETWORK_ERROR = "network_error"
    UNKNOWN_ERROR = "unknown_error"


@dataclass
class MCPErrorInfo:
    """MCP 에러 정보"""
    error_type: MCPErrorType
    original_message: str
    user_message: str
    solution_steps: List[str]
    is_recoverable: bool = True
    retry_recommended: bool = False
    estimated_fix_time: str = "즉시"


class MCPErrorClassifier:
    """MCP 에러 분류기"""
    
    ERROR_PATTERNS = {
        MCPErrorType.CONNECTION_FAILED: [
            "connection refused",
            "connection reset",
            "connection timeout",
            "연결할 수 없습니다",
            "connection error"
        ],
        MCPErrorType.TIMEOUT: [
            "timeout",
            "timed out",
            "request timeout",
            "시간 초과"
        ],
        MCPErrorType.AUTHENTICATION_FAILED: [
            "authentication failed",
            "unauthorized",
            "401",
            "인증 실패"
        ],
        MCPErrorType.PERMISSION_DENIED: [
            "permission denied",
            "forbidden",
            "403",
            "권한이 없습니다",
            "access denied"
        ],
        MCPErrorType.RESOURCE_NOT_FOUND: [
            "not found",
            "404",
            "does not exist",
            "찾을 수 없습니다"
        ],
        MCPErrorType.SERVER_ERROR: [
            "internal server error",
            "500",
            "server error",
            "서버 오류"
        ],
        MCPErrorType.CLUSTER_UNAVAILABLE: [
            "cluster unreachable",
            "cluster connection failed",
            "kubectl: command not found",
            "클러스터에 연결할 수 없습니다"
        ]
    }

    @classmethod
    def classify_error(cls, error_message: str) -> MCPErrorType:
        """에러 메시지를 분석하여 적절한 에러 타입 반환"""
        error_lower = error_message.lower()
        
        for error_type, patterns in cls.ERROR_PATTERNS.items():
            if any(pattern in error_lower for pattern in patterns):
                return error_type
        
        return MCPErrorType.UNKNOWN_ERROR

    @classmethod
    def get_error_info(cls, error_message: str) -> MCPErrorInfo:
        """에러 메시지에 대한 상세 정보 반환"""
        error_type = cls.classify_error(error_message)
        
        return ERROR_INFO_MAP.get(error_type, ERROR_INFO_MAP[MCPErrorType.UNKNOWN_ERROR])


# 각 에러 타입별 상세 정보 매핑
ERROR_INFO_MAP: Dict[MCPErrorType, MCPErrorInfo] = {
    MCPErrorType.CONNECTION_FAILED: MCPErrorInfo(
        error_type=MCPErrorType.CONNECTION_FAILED,
        original_message="MCP 서버 연결 실패",
        user_message="🔌 K8s 클러스터와 연결할 수 없습니다",
        solution_steps=[
            "1. Docker Desktop이 실행 중인지 확인하세요",
            "2. Kubernetes가 활성화되어 있는지 확인하세요 (Docker Desktop → Settings → Kubernetes)",
            "3. MCP 서버가 실행 중인지 확인하세요: docker ps | grep kubernetes-mcp-server",
            "4. 네트워크 연결을 확인하세요"
        ],
        is_recoverable=True,
        retry_recommended=True,
        estimated_fix_time="1-2분"
    ),
    
    MCPErrorType.TIMEOUT: MCPErrorInfo(
        error_type=MCPErrorType.TIMEOUT,
        original_message="요청 시간 초과",
        user_message="⏱️ 요청 처리 시간이 초과되었습니다",
        solution_steps=[
            "1. 클러스터가 과부하 상태인지 확인하세요",
            "2. 잠시 후 다시 시도해보세요",
            "3. 더 간단한 쿼리로 시도해보세요"
        ],
        is_recoverable=True,
        retry_recommended=True,
        estimated_fix_time="즉시 재시도 가능"
    ),
    
    MCPErrorType.PERMISSION_DENIED: MCPErrorInfo(
        error_type=MCPErrorType.PERMISSION_DENIED,
        original_message="권한 부족",
        user_message="🔒 해당 리소스에 접근할 권한이 없습니다",
        solution_steps=[
            "1. kubectl 설정을 확인하세요: kubectl config current-context",
            "2. 현재 사용자의 권한을 확인하세요: kubectl auth can-i --list",
            "3. 관리자에게 필요한 권한을 요청하세요"
        ],
        is_recoverable=False,
        retry_recommended=False,
        estimated_fix_time="관리자 승인 필요"
    ),
    
    MCPErrorType.RESOURCE_NOT_FOUND: MCPErrorInfo(
        error_type=MCPErrorType.RESOURCE_NOT_FOUND,
        original_message="리소스를 찾을 수 없음",
        user_message="🔍 요청한 리소스를 찾을 수 없습니다",
        solution_steps=[
            "1. 네임스페이스 이름을 확인하세요",
            "2. 리소스 이름의 철자를 확인하세요",
            "3. 리소스가 실제로 존재하는지 확인하세요: kubectl get all -A"
        ],
        is_recoverable=True,
        retry_recommended=False,
        estimated_fix_time="즉시"
    ),
    
    MCPErrorType.CLUSTER_UNAVAILABLE: MCPErrorInfo(
        error_type=MCPErrorType.CLUSTER_UNAVAILABLE,
        original_message="클러스터 사용 불가",
        user_message="🚫 Kubernetes 클러스터를 사용할 수 없습니다",
        solution_steps=[
            "1. Docker Desktop에서 Kubernetes를 재시작하세요",
            "2. kubectl 명령어가 작동하는지 확인하세요: kubectl version",
            "3. 클러스터 컨텍스트를 확인하세요: kubectl config get-contexts"
        ],
        is_recoverable=True,
        retry_recommended=True,
        estimated_fix_time="2-5분"
    ),
    
    MCPErrorType.UNKNOWN_ERROR: MCPErrorInfo(
        error_type=MCPErrorType.UNKNOWN_ERROR,
        original_message="알 수 없는 오류",
        user_message="❓ 예상치 못한 오류가 발생했습니다",
        solution_steps=[
            "1. 잠시 후 다시 시도해보세요",
            "2. 다른 명령어로 시도해보세요",
            "3. 문제가 지속되면 시스템 상태를 확인하세요"
        ],
        is_recoverable=True,
        retry_recommended=True,
        estimated_fix_time="알 수 없음"
    )
}


class MCPClientError(Exception):
    """MCP 클라이언트 기본 에러"""
    
    def __init__(self, message: str, error_type: MCPErrorType = MCPErrorType.UNKNOWN_ERROR):
        super().__init__(message)
        self.error_type = error_type
        self.error_info = ERROR_INFO_MAP.get(error_type)


class MCPConnectionError(MCPClientError):
    """MCP 서버 연결 실패"""
    
    def __init__(self, message: str):
        super().__init__(message, MCPErrorType.CONNECTION_FAILED)


class MCPTimeoutError(MCPClientError):
    """MCP 요청 타임아웃"""
    
    def __init__(self, message: str):
        super().__init__(message, MCPErrorType.TIMEOUT)


class MCPAuthError(MCPClientError):
    """MCP 인증/권한 에러"""
    
    def __init__(self, message: str):
        super().__init__(message, MCPErrorType.PERMISSION_DENIED)


class MCPResourceNotFoundError(MCPClientError):
    """MCP 리소스 없음 에러"""
    
    def __init__(self, message: str):
        super().__init__(message, MCPErrorType.RESOURCE_NOT_FOUND)
```

### 작업 2: KubernetesMCPClient 에러 처리 강화

#### 파일 수정: `agents/shared/mcp_client.py`

```python
# 기존 import에 추가
from .mcp_errors import (
    MCPConnectionError, MCPTimeoutError, MCPAuthError, 
    MCPResourceNotFoundError, MCPClientError, MCPErrorType
)
import asyncio

class KubernetesMCPClient:
    def __init__(self) -> None:
        # 기존 코드...
        self.timeout_seconds = 30  # 기본 타임아웃 30초
        self.retry_count = 3       # 기본 재시도 횟수
        self.retry_delay = 1.0     # 재시도 간격 (초)

    async def _execute_with_error_handling(
        self, 
        operation_name: str, 
        operation_func,
        *args, 
        **kwargs
    ) -> Any:
        """에러 처리가 포함된 MCP 작업 실행"""
        
        for attempt in range(self.retry_count):
            try:
                # 타임아웃과 함께 작업 실행
                result = await asyncio.wait_for(
                    operation_func(*args, **kwargs),
                    timeout=self.timeout_seconds
                )
                return result
                
            except asyncio.TimeoutError:
                if attempt == self.retry_count - 1:
                    raise MCPTimeoutError(
                        f"{operation_name} 작업이 {self.timeout_seconds}초 내에 완료되지 않았습니다"
                    )
                await asyncio.sleep(self.retry_delay)
                
            except ConnectionError as e:
                if attempt == self.retry_count - 1:
                    raise MCPConnectionError(
                        f"MCP 서버 연결 실패: {str(e)}"
                    )
                await asyncio.sleep(self.retry_delay)
                
            except PermissionError as e:
                # 권한 오류는 재시도하지 않음
                raise MCPAuthError(f"권한 부족: {str(e)}")
                
            except FileNotFoundError as e:
                raise MCPResourceNotFoundError(f"리소스를 찾을 수 없습니다: {str(e)}")
                
            except Exception as e:
                error_message = str(e).lower()
                
                # 에러 메시지 패턴 분석
                if "not found" in error_message or "404" in error_message:
                    raise MCPResourceNotFoundError(f"리소스 없음: {str(e)}")
                elif "permission" in error_message or "forbidden" in error_message:
                    raise MCPAuthError(f"권한 부족: {str(e)}")
                elif "connection" in error_message:
                    if attempt == self.retry_count - 1:
                        raise MCPConnectionError(f"연결 실패: {str(e)}")
                    await asyncio.sleep(self.retry_delay)
                else:
                    if attempt == self.retry_count - 1:
                        raise MCPClientError(f"{operation_name} 실행 중 오류: {str(e)}")
                    await asyncio.sleep(self.retry_delay)

    async def list_nodes(self) -> dict[str, Any]:
        """노드 목록 조회 - 에러 처리 강화"""
        return await self._execute_with_error_handling(
            "노드 목록 조회",
            self._raw_list_nodes
        )

    async def _raw_list_nodes(self) -> dict[str, Any]:
        """실제 노드 목록 조회 로직"""
        # 기존 list_nodes 구현 내용
        try:
            cmd = ["kubectl", "get", "nodes", "-o", "json"]
            result = await self._run_kubectl_command(cmd)
            
            if not result or "items" not in result:
                raise MCPResourceNotFoundError("노드 정보를 가져올 수 없습니다")
                
            return {
                "status": "success",
                "data": result,
                "count": len(result.get("items", []))
            }
            
        except subprocess.CalledProcessError as e:
            if e.returncode == 1:
                raise MCPConnectionError("kubectl 명령어 실행 실패 - 클러스터 연결을 확인하세요")
            else:
                raise MCPClientError(f"kubectl 오류 (코드 {e.returncode}): {e.stderr}")

    async def list_namespaces(self) -> dict[str, Any]:
        """네임스페이스 목록 조회 - 에러 처리 강화"""
        return await self._execute_with_error_handling(
            "네임스페이스 목록 조회",
            self._raw_list_namespaces
        )

    async def _raw_list_namespaces(self) -> dict[str, Any]:
        """실제 네임스페이스 목록 조회 로직"""
        # 기존 구현 + 에러 처리 강화
        # ... (노드 목록과 유사한 패턴)

    async def get_resource_usage(self, namespace: str = "default") -> dict[str, Any]:
        """리소스 사용량 조회 - 에러 처리 강화"""
        return await self._execute_with_error_handling(
            f"{namespace} 네임스페이스 리소스 사용량 조회",
            self._raw_get_resource_usage,
            namespace
        )

    async def _raw_get_resource_usage(self, namespace: str) -> dict[str, Any]:
        """실제 리소스 사용량 조회 로직"""
        # 기존 구현 + 네임스페이스 존재 확인
        try:
            # 먼저 네임스페이스 존재 확인
            ns_check_cmd = ["kubectl", "get", "namespace", namespace]
            await self._run_kubectl_command(ns_check_cmd)
            
            # 리소스 사용량 조회
            cmd = ["kubectl", "top", "pods", "-n", namespace]
            result = await self._run_kubectl_command(cmd)
            
            return {
                "status": "success",
                "namespace": namespace,
                "data": result
            }
            
        except subprocess.CalledProcessError as e:
            if "NotFound" in e.stderr:
                raise MCPResourceNotFoundError(f"네임스페이스 '{namespace}'를 찾을 수 없습니다")
            else:
                raise MCPClientError(f"리소스 사용량 조회 실패: {e.stderr}")
```

### 작업 3: CLI에서 MCP 에러 처리 개선

#### 파일 수정: `interfaces/cli/main.py`

```python
# 기존 import에 추가
from agents.shared.mcp_errors import MCPClientError, MCPErrorClassifier, MCPErrorType

class K8sOpsCLI:
    async def process_query(
        self, query: str, context: dict[str, Any] | None = None
    ) -> str:
        """쿼리 처리 - MCP 에러 처리 강화"""
        try:
            # Master Agent 초기화
            await self._init_master()
            
            if self.master_agent is None:
                error_msg = "Master agent not initialized"
                self._add_to_history(query, context, error_msg, "error")
                return self._format_system_error(error_msg)

            # 실제 Orchestrator를 통한 쿼리 처리
            result = await self.master_agent.process(
                query=query,
                context=context or {},
                execute=False,
                auto_approve=False
            )

            # 응답 포맷팅
            formatted_response = self._format_agent_response(result)
            
            # 히스토리에 추가
            self._add_to_history(query, context, formatted_response, "success")
            
            return formatted_response

        except MCPClientError as e:
            # MCP 전용 에러 처리
            return self._handle_mcp_error(e, query, context)
            
        except Exception as e:
            # 일반 에러 처리
            error_msg = f"쿼리 처리 중 예상치 못한 오류가 발생했습니다: {str(e)}"
            self._add_to_history(query, context, error_msg, "error")
            return self._format_system_error(error_msg)

    def _handle_mcp_error(self, error: MCPClientError, query: str, context: dict[str, Any] | None) -> str:
        """MCP 에러 전용 처리"""
        error_info = error.error_info
        
        if error_info:
            formatted_error = self._format_mcp_error(error_info)
        else:
            # Fallback: 에러 분류기 사용
            error_info = MCPErrorClassifier.get_error_info(str(error))
            formatted_error = self._format_mcp_error(error_info)
        
        # 히스토리에 추가
        self._add_to_history(query, context, formatted_error, "mcp_error")
        
        return formatted_error

    def _format_mcp_error(self, error_info) -> str:
        """MCP 에러를 사용자 친화적으로 포맷팅"""
        from rich.panel import Panel
        from rich.text import Text
        
        # 기본 에러 메시지
        error_parts = [f"{error_info.user_message}"]
        
        # 해결 방법 추가
        if error_info.solution_steps:
            error_parts.append("\n\n🔧 해결 방법:")
            for step in error_info.solution_steps:
                error_parts.append(f"\n  {step}")
        
        # 예상 해결 시간
        if error_info.estimated_fix_time != "즉시":
            error_parts.append(f"\n\n⏱️ 예상 해결 시간: {error_info.estimated_fix_time}")
        
        # 재시도 권장 여부
        if error_info.retry_recommended:
            error_parts.append("\n\n🔄 잠시 후 다시 시도해보세요")
        elif not error_info.is_recoverable:
            error_parts.append("\n\n⚠️ 관리자의 도움이 필요한 문제입니다")
        
        return "".join(error_parts)

    def _format_system_error(self, error_message: str) -> str:
        """시스템 에러 메시지 포맷팅"""
        return f"❌ 시스템 오류: {error_message}\n\n🔧 해결 방법:\n  1. 잠시 후 다시 시도해보세요\n  2. 문제가 지속되면 시스템 관리자에게 문의하세요"
```

---

## 💬 Phase 2.2: 사용자 친화적 에러 메시지 구현

### 작업 1: 에러 메시지 템플릿 시스템

#### 신규 파일 생성: `interfaces/cli/error_messages.py`

```python
"""CLI 에러 메시지 템플릿 시스템.

다양한 에러 상황에 대한 한국어 메시지와 해결 방법을 제공합니다.
Rich 포맷팅을 활용하여 시각적으로 개선된 에러 메시지를 생성합니다.
"""

from typing import Dict, List, Any
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.table import Table
from agents.shared.mcp_errors import MCPErrorType

console = Console()

class ErrorMessageFormatter:
    """에러 메시지 포맷터"""
    
    @staticmethod
    def format_connection_error() -> str:
        """연결 오류 메시지 포맷팅"""
        panel = Panel.fit(
            "[red]🔌 K8s 클러스터 연결 실패[/red]\n\n"
            "[yellow]원인:[/yellow] MCP 서버 또는 Kubernetes 클러스터에 연결할 수 없습니다\n\n"
            "[green]해결 방법:[/green]\n"
            "  1️⃣ Docker Desktop 실행 확인\n"
            "  2️⃣ Kubernetes 활성화 확인 (Settings → Kubernetes)\n"
            "  3️⃣ MCP 서버 실행 확인: [code]docker ps | grep kubernetes-mcp-server[/code]\n"
            "  4️⃣ 네트워크 연결 상태 확인\n\n"
            "[blue]💡 팁:[/blue] 보통 1-2분 내에 해결됩니다",
            title="연결 오류",
            border_style="red"
        )
        return str(panel)

    @staticmethod
    def format_timeout_error(timeout_seconds: int = 30) -> str:
        """타임아웃 오류 메시지 포맷팅"""
        panel = Panel.fit(
            f"[yellow]⏱️ 요청 시간 초과 ({timeout_seconds}초)[/yellow]\n\n"
            "[yellow]원인:[/yellow] 클러스터 응답이 너무 느립니다\n\n"
            "[green]해결 방법:[/green]\n"
            "  1️⃣ 클러스터 상태 확인: [code]kubectl get nodes[/code]\n"
            "  2️⃣ 더 간단한 명령어로 시도\n"
            "  3️⃣ 잠시 후 다시 시도\n\n"
            "[blue]💡 제안:[/blue] \"노드 상태는?\" 처럼 간단한 질문부터 시작해보세요",
            title="시간 초과",
            border_style="yellow"
        )
        return str(panel)

    @staticmethod
    def format_permission_error(resource: str = "") -> str:
        """권한 오류 메시지 포맷팅"""
        resource_text = f" '{resource}'" if resource else ""
        
        panel = Panel.fit(
            f"[red]🔒 권한 부족{resource_text}[/red]\n\n"
            "[yellow]원인:[/yellow] 해당 리소스에 접근할 권한이 없습니다\n\n"
            "[green]해결 방법:[/green]\n"
            "  1️⃣ 현재 컨텍스트 확인: [code]kubectl config current-context[/code]\n"
            "  2️⃣ 권한 확인: [code]kubectl auth can-i --list[/code]\n"
            "  3️⃣ 관리자에게 권한 요청\n\n"
            "[blue]💡 참고:[/blue] 일반적으로 클러스터 관리자만 모든 리소스에 접근할 수 있습니다",
            title="권한 오류",
            border_style="red"
        )
        return str(panel)

    @staticmethod
    def format_resource_not_found(resource_type: str = "", resource_name: str = "") -> str:
        """리소스 없음 오류 메시지 포맷팅"""
        if resource_type and resource_name:
            title_text = f"{resource_type} '{resource_name}' 없음"
        else:
            title_text = "리소스 없음"
        
        panel = Panel.fit(
            "[yellow]🔍 요청한 리소스를 찾을 수 없습니다[/yellow]\n\n"
            "[yellow]가능한 원인:[/yellow]\n"
            "  • 네임스페이스 이름 오타\n"
            "  • 리소스 이름 오타\n"
            "  • 리소스가 실제로 존재하지 않음\n\n"
            "[green]해결 방법:[/green]\n"
            "  1️⃣ 네임스페이스 목록 확인: [code]kubectl get ns[/code]\n"
            "  2️⃣ 모든 리소스 확인: [code]kubectl get all -A[/code]\n"
            "  3️⃣ 철자 및 대소문자 확인\n\n"
            "[blue]💡 팁:[/blue] \"네임스페이스 목록 보여줘\" 로 시작해보세요",
            title=title_text,
            border_style="yellow"
        )
        return str(panel)

    @staticmethod
    def format_cluster_unavailable() -> str:
        """클러스터 사용 불가 메시지 포맷팅"""
        panel = Panel.fit(
            "[red]🚫 Kubernetes 클러스터 사용 불가[/red]\n\n"
            "[yellow]원인:[/yellow] 클러스터가 실행되지 않거나 설정에 문제가 있습니다\n\n"
            "[green]해결 방법:[/green]\n"
            "  1️⃣ Docker Desktop에서 Kubernetes 재시작\n"
            "  2️⃣ kubectl 작동 확인: [code]kubectl version[/code]\n"
            "  3️⃣ 컨텍스트 확인: [code]kubectl config get-contexts[/code]\n"
            "  4️⃣ Docker Desktop 재시작 (필요시)\n\n"
            "[blue]⏱️ 예상 복구 시간:[/blue] 2-5분",
            title="클러스터 오류",
            border_style="red"
        )
        return str(panel)

    @staticmethod
    def create_error_summary_table(errors: List[Dict[str, Any]]) -> str:
        """에러 요약 테이블 생성"""
        table = Table(title="🚨 발생한 오류 요약")
        table.add_column("시간", style="cyan")
        table.add_column("오류 유형", style="red")
        table.add_column("상태", style="yellow")
        
        for error in errors[-5:]:  # 최근 5개만 표시
            table.add_row(
                error.get("timestamp", "알 수 없음"),
                error.get("type", "일반 오류"),
                "🔄 재시도 권장" if error.get("retry_recommended") else "⚠️ 조치 필요"
            )
            
        return str(table)

    @staticmethod
    def format_help_message() -> str:
        """도움말 메시지 포맷팅"""
        panel = Panel.fit(
            "[green]🤖 K8s Operations Assistant 도움말[/green]\n\n"
            "[blue]기본 명령어:[/blue]\n"
            "  • 노드 목록 보여줘\n"
            "  • default 네임스페이스 Pod 상태는?\n"
            "  • 리소스 사용량은?\n"
            "  • 네임스페이스 목록 알려줘\n\n"
            "[blue]특수 명령어:[/blue]\n"
            "  • [code]/stats[/code] - 세션 통계\n"
            "  • [code]/test[/code] - 연결 테스트\n"
            "  • [code]/help[/code] - 이 도움말\n"
            "  • [code]/exit[/code] - 종료\n\n"
            "[yellow]💡 팁:[/yellow] 자연어로 질문하세요! '쿠버네티스 노드 개수는?' 같이 편하게 물어보세요",
            title="도움말",
            border_style="green"
        )
        return str(panel)


# 에러 타입별 포맷터 매핑
ERROR_FORMATTERS = {
    MCPErrorType.CONNECTION_FAILED: ErrorMessageFormatter.format_connection_error,
    MCPErrorType.TIMEOUT: ErrorMessageFormatter.format_timeout_error,
    MCPErrorType.PERMISSION_DENIED: ErrorMessageFormatter.format_permission_error,
    MCPErrorType.RESOURCE_NOT_FOUND: ErrorMessageFormatter.format_resource_not_found,
    MCPErrorType.CLUSTER_UNAVAILABLE: ErrorMessageFormatter.format_cluster_unavailable,
}
```

### 작업 2: CLI에서 Rich 포맷팅 적용

#### 파일 수정: `interfaces/cli/main.py` (_format_agent_response 메서드 개선)

```python
from interfaces.cli.error_messages import ErrorMessageFormatter, ERROR_FORMATTERS
from agents.shared.mcp_errors import MCPErrorType

class K8sOpsCLI:
    def _format_mcp_error(self, error_info) -> str:
        """MCP 에러를 Rich 포맷팅으로 표시"""
        try:
            # 에러 타입별 전용 포맷터 사용
            if error_info.error_type in ERROR_FORMATTERS:
                formatter = ERROR_FORMATTERS[error_info.error_type]
                return formatter()
            else:
                # 일반 에러 포맷팅
                return self._format_generic_error(error_info)
                
        except Exception as e:
            # 포맷팅 실패 시 기본 메시지
            return f"❌ 오류 발생: {error_info.user_message}\n해결 방법을 확인하려면 /help를 입력하세요"

    def _format_generic_error(self, error_info) -> str:
        """일반 에러 포맷팅"""
        from rich.panel import Panel
        
        error_text = f"[red]{error_info.user_message}[/red]\n\n"
        
        if error_info.solution_steps:
            error_text += "[green]해결 방법:[/green]\n"
            for i, step in enumerate(error_info.solution_steps, 1):
                error_text += f"  {i}️⃣ {step}\n"
        
        if error_info.retry_recommended:
            error_text += "\n[blue]🔄 다시 시도해보세요[/blue]"
        
        panel = Panel.fit(
            error_text,
            title="오류",
            border_style="red"
        )
        return str(panel)

    def _format_agent_response(self, result: dict[str, Any]) -> str:
        """에이전트 응답을 사용자 친화적으로 포맷팅 - Rich 적용"""
        try:
            status = result.get("status", "unknown")
            agent_name = result.get("agent_name", "unknown")
            summary = result.get("summary", "")
            
            # 성공 응답 포맷팅
            if status == "success":
                from rich.panel import Panel
                
                response_text = f"[green]✅ {agent_name}[/green]\n"
                if summary:
                    response_text += f"{summary}\n"
                
                # MCP 연결 상태 표시
                data = result.get("data", {})
                if data and isinstance(data, dict):
                    if "mcp_connection" in data:
                        mcp_status = data["mcp_connection"]
                        if mcp_status == "active":
                            response_text += "\n[blue]🔗 MCP 연결: 정상[/blue]"
                        else:
                            response_text += f"\n[yellow]🔄 MCP 연결: {mcp_status}[/yellow]"
                
                # 추천사항 표시
                recommendations = result.get("recommendations", [])
                if recommendations:
                    response_text += "\n\n[cyan]💡 추천사항:[/cyan]"
                    for i, rec in enumerate(recommendations[:3], 1):
                        response_text += f"\n  {i}. {rec}"
                
                panel = Panel.fit(
                    response_text,
                    title="성공",
                    border_style="green"
                )
                return str(panel)
            
            # 에러 응답은 MCP 에러 핸들러에서 처리
            elif status == "error":
                return self._format_system_error(summary or "알 수 없는 오류")
            
            # 경고 응답
            elif status == "warning":
                from rich.panel import Panel
                panel = Panel.fit(
                    f"[yellow]⚠️ {summary}[/yellow]",
                    title="경고",
                    border_style="yellow"
                )
                return str(panel)
            
            # 기본 응답
            else:
                return f"🤖 {agent_name}: {summary}"
                
        except Exception as e:
            return f"🤖 응답 포맷팅 오류: {str(e)}"
```

---

## 🛡️ Phase 2.3: Graceful Degradation 구현

### 작업 1: 오프라인 모드 구현

#### 신규 파일 생성: `interfaces/cli/fallback_responses.py`

```python
"""오프라인 모드 및 Fallback 응답 시스템.

MCP 서버 연결 실패 시에도 기본적인 도움말과 안내를 제공합니다.
"""

from typing import Dict, List, Any
from rich.panel import Panel
from rich.table import Table

class FallbackResponseSystem:
    """Fallback 응답 시스템"""
    
    FALLBACK_RESPONSES = {
        # K8s 리소스 관련
        "node": {
            "message": "노드 정보를 확인하려면 다음 명령어를 사용하세요:",
            "commands": [
                "kubectl get nodes",
                "kubectl describe nodes",
                "kubectl top nodes"
            ],
            "description": "클러스터의 모든 노드 상태와 리소스 사용량을 확인할 수 있습니다"
        },
        
        "pod": {
            "message": "Pod 정보를 확인하려면 다음 명령어를 사용하세요:",
            "commands": [
                "kubectl get pods -A",
                "kubectl get pods -n [네임스페이스]",
                "kubectl describe pod [Pod명] -n [네임스페이스]"
            ],
            "description": "모든 네임스페이스 또는 특정 네임스페이스의 Pod 상태를 확인할 수 있습니다"
        },
        
        "namespace": {
            "message": "네임스페이스 정보를 확인하려면 다음 명령어를 사용하세요:",
            "commands": [
                "kubectl get namespaces",
                "kubectl get ns",
                "kubectl describe namespace [네임스페이스명]"
            ],
            "description": "클러스터의 모든 네임스페이스를 확인할 수 있습니다"
        },
        
        "service": {
            "message": "서비스 정보를 확인하려면 다음 명령어를 사용하세요:",
            "commands": [
                "kubectl get services -A",
                "kubectl get svc -n [네임스페이스]",
                "kubectl describe service [서비스명]"
            ],
            "description": "클러스터의 서비스 목록과 엔드포인트를 확인할 수 있습니다"
        },
        
        "deployment": {
            "message": "배포 정보를 확인하려면 다음 명령어를 사용하세요:",
            "commands": [
                "kubectl get deployments -A",
                "kubectl get deploy -n [네임스페이스]",
                "kubectl rollout status deployment/[배포명]"
            ],
            "description": "애플리케이션 배포 상태와 롤아웃 상황을 확인할 수 있습니다"
        }
    }
    
    DIAGNOSTIC_STEPS = [
        {
            "step": "1. Docker Desktop 상태 확인",
            "commands": ["docker --version", "docker ps"],
            "description": "Docker가 정상적으로 실행되고 있는지 확인"
        },
        {
            "step": "2. Kubernetes 클러스터 상태 확인", 
            "commands": ["kubectl version", "kubectl cluster-info"],
            "description": "K8s 클러스터 연결 및 버전 확인"
        },
        {
            "step": "3. MCP 서버 상태 확인",
            "commands": ["docker ps | grep kubernetes-mcp-server"],
            "description": "MCP 서버 컨테이너 실행 상태 확인"
        },
        {
            "step": "4. 네트워크 연결 확인",
            "commands": ["ping 8.8.8.8", "curl -I https://kubernetes.io"],
            "description": "기본 네트워크 연결 상태 확인"
        }
    ]

    @classmethod
    def get_fallback_response(cls, query: str) -> str:
        """쿼리에 대한 fallback 응답 생성"""
        query_lower = query.lower()
        
        # 키워드 매칭
        for keyword, response_info in cls.FALLBACK_RESPONSES.items():
            if keyword in query_lower or keyword in query_lower.replace("s", ""):
                return cls._format_fallback_response(keyword, response_info)
        
        # 일반적인 도움말
        return cls._format_general_help()

    @classmethod
    def _format_fallback_response(cls, resource_type: str, response_info: Dict[str, Any]) -> str:
        """리소스별 fallback 응답 포맷팅"""
        panel_content = f"[yellow]🔌 MCP 서버 연결 불가 - 오프라인 모드[/yellow]\n\n"
        panel_content += f"[blue]{response_info['message']}[/blue]\n\n"
        
        panel_content += "[green]📝 직접 실행 명령어:[/green]\n"
        for i, cmd in enumerate(response_info['commands'], 1):
            panel_content += f"  {i}. [code]{cmd}[/code]\n"
        
        panel_content += f"\n[cyan]💡 설명:[/cyan] {response_info['description']}\n\n"
        panel_content += "[yellow]🔧 연결 복구 후 다시 시도해보세요[/yellow]"
        
        panel = Panel.fit(
            panel_content,
            title=f"오프라인 가이드 - {resource_type.upper()}",
            border_style="yellow"
        )
        return str(panel)

    @classmethod
    def _format_general_help(cls) -> str:
        """일반 도움말 포맷팅"""
        panel_content = "[yellow]🔌 MCP 서버 연결 불가 - 오프라인 모드[/yellow]\n\n"
        panel_content += "[blue]💡 현재 사용 가능한 기능:[/blue]\n"
        panel_content += "  • 기본 kubectl 명령어 안내\n"
        panel_content += "  • 시스템 진단 가이드\n"
        panel_content += "  • 문제 해결 단계별 안내\n\n"
        
        panel_content += "[green]🔧 연결 복구 방법:[/green]\n"
        panel_content += "  1. Docker Desktop 재시작\n"
        panel_content += "  2. Kubernetes 재활성화\n"
        panel_content += "  3. MCP 서버 재시작\n\n"
        
        panel_content += "[cyan]📞도움이 필요하면 '/diagnose' 를 입력하세요[/cyan]"
        
        panel = Panel.fit(
            panel_content,
            title="오프라인 모드",
            border_style="yellow"
        )
        return str(panel)

    @classmethod
    def get_diagnostic_guide(cls) -> str:
        """진단 가이드 생성"""
        table = Table(title="🔍 시스템 진단 가이드")
        table.add_column("단계", style="cyan", width=30)
        table.add_column("명령어", style="green", width=40)
        table.add_column("설명", style="yellow")
        
        for step_info in cls.DIAGNOSTIC_STEPS:
            commands_str = "\n".join(step_info["commands"])
            table.add_row(
                step_info["step"],
                commands_str,
                step_info["description"]
            )
        
        return str(table)

    @classmethod
    def check_system_health(cls) -> Dict[str, Any]:
        """시스템 상태 기본 체크"""
        import subprocess
        import shutil
        
        health_status = {
            "docker": False,
            "kubectl": False,
            "cluster_connection": False,
            "recommendations": []
        }
        
        # Docker 체크
        try:
            subprocess.run(["docker", "--version"], check=True, capture_output=True)
            health_status["docker"] = True
        except (subprocess.CalledProcessError, FileNotFoundError):
            health_status["recommendations"].append("Docker Desktop을 설치하고 실행하세요")
        
        # kubectl 체크
        if shutil.which("kubectl"):
            health_status["kubectl"] = True
            
            # 클러스터 연결 체크
            try:
                result = subprocess.run(
                    ["kubectl", "cluster-info"], 
                    check=True, 
                    capture_output=True, 
                    timeout=5
                )
                if b"running" in result.stdout:
                    health_status["cluster_connection"] = True
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                health_status["recommendations"].append("Kubernetes 클러스터 연결을 확인하세요")
        else:
            health_status["recommendations"].append("kubectl 명령어를 설치하세요")
        
        return health_status
```

### 작업 2: ChatSession에 Graceful Degradation 통합

#### 파일 수정: `interfaces/cli/main.py`

```python
from interfaces.cli.fallback_responses import FallbackResponseSystem

class ChatSession:
    def __init__(self, timeout_minutes: int = 30) -> None:
        # 기존 코드...
        self.offline_mode = False
        self.fallback_system = FallbackResponseSystem()

    async def process_user_input(self, user_input: str) -> str:
        """사용자 입력 처리 - Graceful Degradation 포함"""
        
        # 특수 명령어 처리
        if user_input.strip().lower() == "/diagnose":
            return self.fallback_system.get_diagnostic_guide()
            
        if user_input.strip().lower() == "/health":
            health_status = self.fallback_system.check_system_health()
            return self._format_health_status(health_status)
            
        if user_input.strip().lower() == "/offline":
            self.offline_mode = not self.offline_mode
            mode = "활성화" if self.offline_mode else "비활성화"
            return f"🔌 오프라인 모드가 {mode}되었습니다"
        
        # 오프라인 모드이거나 MCP 연결 실패 시
        if self.offline_mode:
            return self.fallback_system.get_fallback_response(user_input)
        
        try:
            # 정상 처리 시도
            response, response_time, status = await self._measure_response_time_with_context(
                user_input, {**self.context, **self.conversation_context}
            )
            
            # 컨텍스트 업데이트
            self._update_conversation_context(user_input, response)
            
            return response
            
        except Exception as e:
            # MCP 에러 시 자동으로 fallback 모드로 전환
            error_msg = str(e).lower()
            if any(keyword in error_msg for keyword in ["connection", "timeout", "server", "mcp"]):
                self.offline_mode = True
                fallback_response = self.fallback_system.get_fallback_response(user_input)
                return f"{fallback_response}\n\n[red]⚠️ 연결 문제로 인해 오프라인 모드로 전환되었습니다[/red]"
            else:
                return f"처리 중 오류가 발생했습니다: {str(e)}"

    def _format_health_status(self, health_status: Dict[str, Any]) -> str:
        """시스템 상태 포맷팅"""
        from rich.panel import Panel
        
        status_text = "[blue]🏥 시스템 상태 점검[/blue]\n\n"
        
        # 각 컴포넌트 상태
        components = [
            ("Docker", health_status["docker"]),
            ("kubectl", health_status["kubectl"]),
            ("클러스터 연결", health_status["cluster_connection"])
        ]
        
        for name, status in components:
            if status:
                status_text += f"[green]✅ {name}: 정상[/green]\n"
            else:
                status_text += f"[red]❌ {name}: 문제[/red]\n"
        
        # 권장사항
        if health_status["recommendations"]:
            status_text += "\n[yellow]🔧 권장사항:[/yellow]\n"
            for i, rec in enumerate(health_status["recommendations"], 1):
                status_text += f"  {i}. {rec}\n"
        
        panel = Panel.fit(
            status_text,
            title="시스템 상태",
            border_style="blue"
        )
        return str(panel)

# start_interactive_chat 함수에 새로운 명령어 안내 추가
def start_interactive_chat() -> None:
    """대화형 채팅 모드 시작 - Graceful Degradation 포함"""
    session = ChatSession()
    
    # 시작 시 안내 메시지
    console.print(CHAT_MESSAGES["chat_start"])
    console.print("[dim]💡 새로운 명령어: /diagnose (진단), /health (상태), /offline (오프라인 모드)[/dim]")
    
    try:
        _run_chat_loop(session)
    except KeyboardInterrupt:
        console.print(session.handle_keyboard_interrupt())
    finally:
        session.cleanup()
```

---

## 🧪 통합 테스트 시나리오

### 시나리오 1: MCP 연결 실패 대응 테스트

```bash
# MCP 서버 중단
docker stop kubernetes-mcp-server

# CLI 실행 및 테스트
uv run k8s-ops chat

# 테스트 쿼리들
사용자 입력: "노드 목록을 보여주세요"
예상 응답: 🔌 연결 오류 메시지 + 해결 방법 + 자동 오프라인 모드 전환

사용자 입력: "/diagnose"
예상 응답: 시스템 진단 가이드 테이블

사용자 입력: "/health"
예상 응답: 시스템 상태 점검 결과
```

### 시나리오 2: 에러 복구 및 재연결 테스트

```bash
# MCP 서버 재시작
docker start kubernetes-mcp-server

사용자 입력: "/offline"
예상 응답: 오프라인 모드 비활성화

사용자 입력: "노드 목록을 보여주세요"
예상 응답: ✅ 정상 MCP 응답 + 연결 상태 정보
```

### 시나리오 3: 다양한 에러 타입 테스트

```bash
# 권한 에러 시뮬레이션 (특정 리소스 접근)
사용자 입력: "cluster-admin secrets를 보여주세요"
예상 응답: 🔒 권한 부족 오류 + 해결 방법

# 리소스 없음 에러 
사용자 입력: "non-existent-namespace의 Pod는?"
예상 응답: 🔍 리소스 없음 오류 + 확인 방법

# 타임아웃 시뮬레이션 (복잡한 쿼리)
사용자 입력: "모든 네임스페이스의 상세한 리소스 사용량과 로그를 분석해주세요"
예상 응답: ⏱️ 시간 초과 오류 + 간단한 대안 제시
```

---

## ✅ Phase 2 전체 성공 기준

### 필수 성공 기준
- [ ] **체계적 에러 분류**: 8가지 주요 에러 타입별 명확한 분류 및 처리
- [ ] **사용자 친화적 메시지**: 모든 에러에 대한 한국어 메시지 + 해결 방법
- [ ] **Rich 포맷팅**: 시각적으로 개선된 에러 메시지 (색상, 패널, 아이콘)
- [ ] **Graceful Degradation**: MCP 서버 중단 시에도 기본 기능 제공
- [ ] **자동 복구**: 연결 문제 시 자동 재시도 및 오프라인 모드 전환

### 추가 성공 기준
- [ ] **진단 도구**: /diagnose, /health 명령어를 통한 시스템 상태 확인
- [ ] **사용자 교육**: 각 에러 상황에서 적절한 학습 기회 제공
- [ ] **성능 유지**: 에러 처리 로직이 정상 동작에 영향을 주지 않음
- [ ] **로깅 개선**: 에러 발생 시 디버깅에 필요한 정보 수집

---

## 🔧 기술적 요구사항

### 코드 품질
```bash
# 필수 품질 검증
uv run ruff check agents/shared/mcp_errors.py interfaces/cli/error_messages.py interfaces/cli/fallback_responses.py
uv run mypy agents/shared/mcp_errors.py interfaces/cli/error_messages.py interfaces/cli/fallback_responses.py
```

### 의존성 관리
```bash
# Rich 라이브러리 버전 확인
uv show rich
# 필요시 업데이트: uv add rich>=13.0.0
```

### 테스트 환경
- MCP 서버 start/stop 제어 가능
- Docker Desktop 환경에서 K8s 클러스터 구성
- 다양한 권한 레벨 테스트 가능

---

## 📊 완료 후 다음 단계

Phase 2 완료 후 진행 사항:
- **Phase 3.1**: End-to-End 테스트 시나리오 실행
- **Phase 3.2**: 성능 검증 (응답 시간 <3초)
- **Phase 3.3**: 사용자 경험 검증

**예상 연계 효과**:
- Phase 1.3에서 구현한 응답 시간 측정과 연동
- Phase 3에서 수행할 성능 테스트에 에러 처리 성능 포함
- 전체 시스템의 안정성 및 사용자 만족도 크게 향상

---

## 📝 작업 완료 체크리스트

### Phase 2.1 체크리스트
- [ ] `agents/shared/mcp_errors.py` 생성 및 8가지 에러 타입 정의
- [ ] `MCPErrorClassifier` 클래스 구현 및 패턴 매칭 로직
- [ ] `KubernetesMCPClient` 에러 처리 강화 (재시도, 타임아웃)
- [ ] CLI에서 MCP 에러 전용 처리 로직 구현

### Phase 2.2 체크리스트  
- [ ] `interfaces/cli/error_messages.py` 생성 및 Rich 포맷터 구현
- [ ] 에러 타입별 전용 메시지 템플릿 (한국어)
- [ ] CLI 응답 포맷팅에 Rich 패널/테이블 적용
- [ ] 에러 요약 테이블 및 도움말 시스템 구현

### Phase 2.3 체크리스트
- [ ] `interfaces/cli/fallback_responses.py` 생성 및 오프라인 응답 시스템
- [ ] ChatSession에 Graceful Degradation 통합
- [ ] 진단 도구 (/diagnose, /health) 구현
- [ ] 자동 오프라인 모드 전환 로직 구현

### 통합 테스트 체크리스트
- [ ] 3가지 주요 시나리오 모두 통과
- [ ] ruff 0에러/mypy 0에러 달성
- [ ] MCP 서버 중단/재시작 시나리오 검증
- [ ] 에러 복구 자동화 동작 확인

**완료 예상일**: 이 계획서 기준 1-2일 내 완료 가능