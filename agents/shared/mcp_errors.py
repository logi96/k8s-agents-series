"""MCP Error Classification and Handling System.

Phase 2.1: 체계적인 MCP 에러 분류, 처리, 복구 시스템 구현.
TeamA Critical Path 컴포넌트 - TeamB/TeamC 에이전트 개발 블로킹 해제용.

이 모듈은 모든 MCP 관련 에러를 분류하고 적절한 복구 전략을 제공합니다.
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from re import Pattern as PatternType
from typing import Any


class MCPErrorType(Enum):
    """MCP 에러 타입 분류.

    common_interfaces_and_patterns.md의 에러 분류 체계를 구현합니다.
    """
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
    """MCP 에러 정보 구조체.

    Phase 2.2에서 사용자 친화적 메시지 생성을 위한 기본 구조입니다.
    """
    error_type: MCPErrorType
    original_message: str
    context: dict[str, Any]
    timestamp: datetime
    recovery_suggestions: list[str]
    is_recoverable: bool = True
    retry_recommended: bool = True
    estimated_fix_time: str = "1-2분"
    severity: str = "medium"  # "low" | "medium" | "high" | "critical"

    # Phase 2.2에서 사용될 사용자 친화적 메시지 필드들
    user_message: str = ""
    solution_steps: list[str] = field(default_factory=list)


class MCPErrorClassifier:
    """MCP 에러 분류기.

    에러 메시지를 분석하여 적절한 MCPErrorType으로 분류합니다.
    정규식 패턴 매칭과 키워드 분석을 통해 높은 정확도를 달성합니다.
    """

    # 에러 패턴 매핑 - 실제 kubectl/MCP 에러 메시지 기반
    ERROR_PATTERNS: dict[MCPErrorType, list[str]] = {
        MCPErrorType.CONNECTION_FAILED: [
            "connection refused", "connection reset", "connection failed",
            "connection timeout", "연결할 수 없습니다", "unable to connect",
            "connection error", "dial tcp", "no route to host",
            "network is unreachable", "connection timed out"
        ],
        MCPErrorType.TIMEOUT: [
            "timeout", "timed out", "deadline exceeded", "context deadline exceeded",
            "request timeout", "operation timeout", "시간 초과", "타임아웃",
            "i/o timeout", "read timeout", "write timeout"
        ],
        MCPErrorType.AUTHENTICATION_FAILED: [
            "authentication failed", "unauthorized", "401", "invalid credentials",
            "authentication error", "인증 실패", "권한이 없습니다", "login failed",
            "invalid token", "token expired", "credential error"
        ],
        MCPErrorType.PERMISSION_DENIED: [
            "permission denied", "access denied", "forbidden", "403",
            "insufficient privileges", "권한 부족", "접근 거부", "not allowed",
            "user \"system:anonymous\" cannot", "rbac", "unauthorized"
        ],
        MCPErrorType.RESOURCE_NOT_FOUND: [
            "not found", "404", "no such", "does not exist", "찾을 수 없습니다",
            "resource not found", "존재하지 않습니다", "no matches for kind",
            "the server could not find", "unable to retrieve"
        ],
        MCPErrorType.INVALID_REQUEST: [
            "invalid request", "bad request", "400", "malformed", "invalid syntax",
            "잘못된 요청", "invalid format", "parse error", "invalid json",
            "validation failed", "invalid parameter", "error validating",
            "validating data", "validation error"
        ],
        MCPErrorType.SERVER_ERROR: [
            "internal server error", "500", "server error", "service unavailable",
            "서버 오류", "internal error", "unexpected error", "server fault",
            "503 service unavailable", "502 bad gateway", "unable to handle",
            "server is currently unable", "internal error occurred"
        ],
        MCPErrorType.CLUSTER_UNAVAILABLE: [
            "cluster unreachable", "cluster down", "cluster unavailable",
            "클러스터 연결 불가", "apiserver unavailable", "control plane",
            "etcd cluster", "master node", "cluster connection failed"
        ],
        MCPErrorType.NETWORK_ERROR: [
            "network error", "dns resolution", "host unreachable", "network unreachable",
            "네트워크 오류", "connection lost", "network timeout", "socket error",
            "tcp connection", "network failure", "no such host", "lookup",
            "dial tcp"
        ]
    }

    # kubectl 특정 에러 코드 매핑
    KUBECTL_ERROR_CODES: dict[int, MCPErrorType] = {
        1: MCPErrorType.CONNECTION_FAILED,     # General kubectl error
        2: MCPErrorType.INVALID_REQUEST,       # Usage error
        126: MCPErrorType.PERMISSION_DENIED,   # Command not executable
        127: MCPErrorType.RESOURCE_NOT_FOUND,  # Command not found
        130: MCPErrorType.TIMEOUT,             # Script terminated by Control-C
    }

    # 복구 가능성 매핑
    RECOVERABLE_ERRORS: dict[MCPErrorType, bool] = {
        MCPErrorType.CONNECTION_FAILED: True,
        MCPErrorType.TIMEOUT: True,
        MCPErrorType.AUTHENTICATION_FAILED: False,  # 수동 개입 필요
        MCPErrorType.PERMISSION_DENIED: False,      # RBAC 설정 필요
        MCPErrorType.RESOURCE_NOT_FOUND: True,      # 리소스 존재 확인 후 재시도
        MCPErrorType.INVALID_REQUEST: False,        # 요청 수정 필요
        MCPErrorType.SERVER_ERROR: True,            # 서버 복구 후 재시도
        MCPErrorType.CLUSTER_UNAVAILABLE: True,     # 클러스터 복구 후 재시도
        MCPErrorType.NETWORK_ERROR: True,           # 네트워크 복구 후 재시도
        MCPErrorType.UNKNOWN_ERROR: True,           # 보수적으로 재시도
    }

    # 재시도 권장 여부
    RETRY_RECOMMENDED: dict[MCPErrorType, bool] = {
        MCPErrorType.CONNECTION_FAILED: True,
        MCPErrorType.TIMEOUT: True,
        MCPErrorType.AUTHENTICATION_FAILED: False,
        MCPErrorType.PERMISSION_DENIED: False,
        MCPErrorType.RESOURCE_NOT_FOUND: False,  # 한 번만 확인
        MCPErrorType.INVALID_REQUEST: False,
        MCPErrorType.SERVER_ERROR: True,
        MCPErrorType.CLUSTER_UNAVAILABLE: True,
        MCPErrorType.NETWORK_ERROR: True,
        MCPErrorType.UNKNOWN_ERROR: True,
    }

    def __init__(self) -> None:
        """MCPErrorClassifier 초기화."""
        self.logger = logging.getLogger(__name__)
        self._compiled_patterns: dict[MCPErrorType, list[PatternType[str]]] = {}
        self._compile_patterns()

    def _compile_patterns(self) -> None:
        """정규식 패턴들을 사전 컴파일하여 성능 최적화."""
        for error_type, patterns in self.ERROR_PATTERNS.items():
            compiled_patterns = []
            for pattern in patterns:
                try:
                    # 대소문자 구분 없이 컴파일
                    compiled_pattern = re.compile(pattern, re.IGNORECASE)
                    compiled_patterns.append(compiled_pattern)
                except re.error as e:
                    self.logger.warning(f"Invalid regex pattern '{pattern}': {e}")

            self._compiled_patterns[error_type] = compiled_patterns

    def classify_error(
        self,
        error_message: str,
        error_code: int | None = None,
        context: dict[str, Any] | None = None
    ) -> MCPErrorType:
        """에러 메시지를 분석하여 MCPErrorType으로 분류.

        Args:
            error_message: 원본 에러 메시지
            error_code: kubectl 에러 코드 (있는 경우)
            context: 추가 컨텍스트 정보

        Returns:
            분류된 MCPErrorType
        """
        if not error_message:
            return MCPErrorType.UNKNOWN_ERROR

        # 1. kubectl 에러 코드 우선 확인
        if error_code and error_code in self.KUBECTL_ERROR_CODES:
            classified_type = self.KUBECTL_ERROR_CODES[error_code]
            self.logger.debug(f"Classified by error code {error_code}: {classified_type}")
            return classified_type

        # 2. 컴파일된 정규식 패턴으로 분류
        error_message_lower = error_message.lower()

        for error_type, patterns in self._compiled_patterns.items():
            for pattern in patterns:
                if pattern.search(error_message_lower):
                    self.logger.debug(f"Classified by pattern '{pattern.pattern}': {error_type}")
                    return error_type

        # 3. 컨텍스트 기반 추가 분류 로직
        if context:
            context_based_type = self._classify_by_context(error_message, context)
            if context_based_type != MCPErrorType.UNKNOWN_ERROR:
                return context_based_type

        # 4. 분류되지 않은 경우 UNKNOWN_ERROR
        self.logger.warning(f"Unable to classify error: {error_message[:100]}...")
        return MCPErrorType.UNKNOWN_ERROR

    def _classify_by_context(
        self,
        error_message: str,
        context: dict[str, Any]
    ) -> MCPErrorType:
        """컨텍스트 정보를 이용한 추가 분류 로직."""
        # kubectl 명령어 종류에 따른 분류
        kubectl_command = context.get("kubectl_command", "")

        if "get" in kubectl_command and "not found" in error_message.lower():
            return MCPErrorType.RESOURCE_NOT_FOUND

        if "apply" in kubectl_command and "invalid" in error_message.lower():
            return MCPErrorType.INVALID_REQUEST

        # 네임스페이스 관련 에러
        if context.get("namespace") and "namespace" in error_message.lower():
            if "not found" in error_message.lower():
                return MCPErrorType.RESOURCE_NOT_FOUND

        return MCPErrorType.UNKNOWN_ERROR

    def create_error_info(
        self,
        error_type: MCPErrorType,
        original_message: str,
        context: dict[str, Any] | None = None
    ) -> MCPErrorInfo:
        """MCPErrorInfo 객체 생성.

        Args:
            error_type: 분류된 에러 타입
            original_message: 원본 에러 메시지
            context: 추가 컨텍스트 정보

        Returns:
            생성된 MCPErrorInfo 객체
        """
        recovery_suggestions = self._get_recovery_suggestions(error_type)
        is_recoverable = self.RECOVERABLE_ERRORS.get(error_type, True)
        retry_recommended = self.RETRY_RECOMMENDED.get(error_type, False)

        return MCPErrorInfo(
            error_type=error_type,
            original_message=original_message,
            context=context or {},
            timestamp=datetime.now(),
            recovery_suggestions=recovery_suggestions,
            is_recoverable=is_recoverable,
            retry_recommended=retry_recommended,
            estimated_fix_time=self._get_estimated_fix_time(error_type),
            severity=self._get_error_severity(error_type)
        )

    def _get_recovery_suggestions(self, error_type: MCPErrorType) -> list[str]:
        """에러 타입별 복구 제안사항 생성."""
        suggestions_map = {
            MCPErrorType.CONNECTION_FAILED: [
                "MCP 서버가 실행 중인지 확인하세요",
                "네트워크 연결 상태를 점검하세요",
                "방화벽 설정을 확인하세요"
            ],
            MCPErrorType.TIMEOUT: [
                "네트워크 연결 속도를 확인하세요",
                "더 단순한 쿼리로 다시 시도해보세요",
                "클러스터 부하 상태를 점검하세요"
            ],
            MCPErrorType.AUTHENTICATION_FAILED: [
                "kubectl 인증 설정을 확인하세요",
                "kubeconfig 파일을 검토하세요",
                "토큰이 만료되었는지 확인하세요"
            ],
            MCPErrorType.PERMISSION_DENIED: [
                "현재 사용자의 RBAC 권한을 확인하세요",
                "kubectl auth can-i 명령어로 권한을 점검하세요",
                "클러스터 관리자에게 권한 요청을 하세요"
            ],
            MCPErrorType.RESOURCE_NOT_FOUND: [
                "리소스 이름과 네임스페이스를 확인하세요",
                "kubectl get all 명령어로 사용 가능한 리소스를 확인하세요",
                "타이핑 오류가 있는지 점검하세요"
            ],
            MCPErrorType.INVALID_REQUEST: [
                "쿼리 문법을 확인하세요",
                "지원되는 명령어인지 확인하세요",
                "필수 매개변수가 빠졌는지 점검하세요"
            ],
            MCPErrorType.SERVER_ERROR: [
                "잠시 후 다시 시도하세요",
                "MCP 서버 로그를 확인하세요",
                "시스템 관리자에게 문의하세요"
            ],
            MCPErrorType.CLUSTER_UNAVAILABLE: [
                "클러스터 상태를 확인하세요",
                "kubectl cluster-info 명령어를 실행하세요",
                "마스터 노드 상태를 점검하세요"
            ],
            MCPErrorType.NETWORK_ERROR: [
                "네트워크 연결을 확인하세요",
                "DNS 설정을 점검하세요",
                "프록시 설정을 확인하세요"
            ],
            MCPErrorType.UNKNOWN_ERROR: [
                "에러 메시지를 자세히 확인하세요",
                "로그를 점검하여 추가 정보를 찾아보세요",
                "지원팀에 문의하세요"
            ]
        }

        return suggestions_map.get(error_type, ["전문가에게 문의하세요"])

    def _get_estimated_fix_time(self, error_type: MCPErrorType) -> str:
        """에러 타입별 예상 해결 시간."""
        time_map = {
            MCPErrorType.CONNECTION_FAILED: "1-2분",
            MCPErrorType.TIMEOUT: "즉시-1분",
            MCPErrorType.AUTHENTICATION_FAILED: "5-10분",
            MCPErrorType.PERMISSION_DENIED: "10-30분",
            MCPErrorType.RESOURCE_NOT_FOUND: "즉시",
            MCPErrorType.INVALID_REQUEST: "즉시-2분",
            MCPErrorType.SERVER_ERROR: "2-10분",
            MCPErrorType.CLUSTER_UNAVAILABLE: "5-30분",
            MCPErrorType.NETWORK_ERROR: "1-5분",
            MCPErrorType.UNKNOWN_ERROR: "알 수 없음"
        }

        return time_map.get(error_type, "알 수 없음")

    def _get_error_severity(self, error_type: MCPErrorType) -> str:
        """에러 타입별 심각도 판단."""
        severity_map = {
            MCPErrorType.CONNECTION_FAILED: "high",
            MCPErrorType.TIMEOUT: "medium",
            MCPErrorType.AUTHENTICATION_FAILED: "high",
            MCPErrorType.PERMISSION_DENIED: "medium",
            MCPErrorType.RESOURCE_NOT_FOUND: "low",
            MCPErrorType.INVALID_REQUEST: "low",
            MCPErrorType.SERVER_ERROR: "high",
            MCPErrorType.CLUSTER_UNAVAILABLE: "critical",
            MCPErrorType.NETWORK_ERROR: "high",
            MCPErrorType.UNKNOWN_ERROR: "medium"
        }

        return severity_map.get(error_type, "medium")


class MCPClientError(Exception):
    """Base MCP 클라이언트 에러 클래스.

    기존 MCPClientError를 확장하여 에러 분류 정보를 포함합니다.
    """

    def __init__(
        self,
        message: str,
        error_type: MCPErrorType | None = None,
        error_info: MCPErrorInfo | None = None
    ):
        super().__init__(message)
        self.error_type = error_type or MCPErrorType.UNKNOWN_ERROR
        self.error_info = error_info
        self.timestamp = datetime.now()


class MCPConnectionError(MCPClientError):
    """MCP 서버 연결 실패 에러."""

    def __init__(self, message: str, error_info: MCPErrorInfo | None = None):
        super().__init__(message, MCPErrorType.CONNECTION_FAILED, error_info)


class MCPTimeoutError(MCPClientError):
    """MCP 요청 타임아웃 에러."""

    def __init__(self, message: str, error_info: MCPErrorInfo | None = None):
        super().__init__(message, MCPErrorType.TIMEOUT, error_info)


class MCPAuthError(MCPClientError):
    """MCP 인증/권한 에러."""

    def __init__(self, message: str, error_info: MCPErrorInfo | None = None):
        error_type = (MCPErrorType.AUTHENTICATION_FAILED
                     if "auth" in message.lower() or "credential" in message.lower()
                     else MCPErrorType.PERMISSION_DENIED)
        super().__init__(message, error_type, error_info)


class MCPResourceNotFoundError(MCPClientError):
    """MCP 리소스 미발견 에러."""

    def __init__(self, message: str, error_info: MCPErrorInfo | None = None):
        super().__init__(message, MCPErrorType.RESOURCE_NOT_FOUND, error_info)


class MCPServerError(MCPClientError):
    """MCP 서버 내부 에러."""

    def __init__(self, message: str, error_info: MCPErrorInfo | None = None):
        super().__init__(message, MCPErrorType.SERVER_ERROR, error_info)


class MCPNetworkError(MCPClientError):
    """MCP 네트워크 에러."""

    def __init__(self, message: str, error_info: MCPErrorInfo | None = None):
        super().__init__(message, MCPErrorType.NETWORK_ERROR, error_info)


# 전역 에러 분류기 인스턴스
_error_classifier: MCPErrorClassifier | None = None


def get_error_classifier() -> MCPErrorClassifier:
    """전역 에러 분류기 인스턴스 반환."""
    global _error_classifier

    if _error_classifier is None:
        _error_classifier = MCPErrorClassifier()

    return _error_classifier


def classify_and_create_error_info(
    error_message: str,
    error_code: int | None = None,
    context: dict[str, Any] | None = None
) -> MCPErrorInfo:
    """편의 함수: 에러 분류 및 MCPErrorInfo 생성."""
    classifier = get_error_classifier()
    error_type = classifier.classify_error(error_message, error_code, context)
    return classifier.create_error_info(error_type, error_message, context)


def create_typed_exception(error_info: MCPErrorInfo) -> MCPClientError:
    """MCPErrorInfo를 기반으로 적절한 타입의 예외 생성."""
    error_type = error_info.error_type
    message = error_info.original_message

    exception_map = {
        MCPErrorType.CONNECTION_FAILED: MCPConnectionError,
        MCPErrorType.TIMEOUT: MCPTimeoutError,
        MCPErrorType.AUTHENTICATION_FAILED: MCPAuthError,
        MCPErrorType.PERMISSION_DENIED: MCPAuthError,
        MCPErrorType.RESOURCE_NOT_FOUND: MCPResourceNotFoundError,
        MCPErrorType.SERVER_ERROR: MCPServerError,
        MCPErrorType.NETWORK_ERROR: MCPNetworkError,
        MCPErrorType.CLUSTER_UNAVAILABLE: MCPConnectionError,
        MCPErrorType.INVALID_REQUEST: MCPClientError,
        MCPErrorType.UNKNOWN_ERROR: MCPClientError,
    }

    exception_class = exception_map.get(error_type, MCPClientError)

    # 각 에러 타입별로 직접 매핑하여 타입 안전성 확보
    if error_type == MCPErrorType.CONNECTION_FAILED:
        return MCPConnectionError(message, error_info)
    elif error_type == MCPErrorType.TIMEOUT:
        return MCPTimeoutError(message, error_info)
    elif error_type in [MCPErrorType.AUTHENTICATION_FAILED, MCPErrorType.PERMISSION_DENIED]:
        return MCPAuthError(message, error_info)
    elif error_type == MCPErrorType.RESOURCE_NOT_FOUND:
        return MCPResourceNotFoundError(message, error_info)
    elif error_type == MCPErrorType.SERVER_ERROR:
        return MCPServerError(message, error_info)
    elif error_type == MCPErrorType.NETWORK_ERROR:
        return MCPNetworkError(message, error_info)
    elif error_type == MCPErrorType.CLUSTER_UNAVAILABLE:
        return MCPConnectionError(message, error_info)  # 클러스터 접근 불가는 연결 에러로 처리
    else:
        # 기본 MCPClientError
        exception = MCPClientError(message, error_type)
        exception.error_info = error_info
        return exception
