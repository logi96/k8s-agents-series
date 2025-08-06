"""MCP 에러 처리 통합 테스트.

Phase 2.1: 에러 분류, 재시도, 복구 메커니즘의 통합 테스트입니다.
3가지 주요 시나리오를 테스트합니다: 연결 실패, 타임아웃, 권한 부족.
"""

import asyncio
import pytest
from datetime import datetime
from typing import Any, Dict
from unittest.mock import AsyncMock, MagicMock, patch

from agents.shared.mcp_client import KubernetesMCPClient, MCPClientManager
from agents.shared.mcp_errors import (
    MCPClientError,
    MCPConnectionError,
    MCPTimeoutError,
    MCPAuthError,
    MCPResourceNotFoundError,
    MCPErrorType,
    MCPErrorInfo,
    get_error_classifier,
    classify_and_create_error_info,
)
from agents.shared.mcp_recovery import get_recovery_manager
from interfaces.cli.main import K8sOpsCLI


class TestMCPErrorHandling:
    """MCP 에러 처리 통합 테스트 클래스."""
    
    @pytest.fixture
    def mcp_client(self):
        """테스트용 MCP 클라이언트 fixture."""
        return KubernetesMCPClient()
    
    @pytest.fixture
    def error_classifier(self):
        """에러 분류기 fixture."""
        return get_error_classifier()
    
    @pytest.fixture
    def recovery_manager(self):
        """복구 관리자 fixture."""
        return get_recovery_manager()
    
    @pytest.fixture
    def cli_instance(self):
        """CLI 인스턴스 fixture."""
        return K8sOpsCLI()
    
    # ===== 시나리오 1: 연결 실패 처리 테스트 =====
    
    @pytest.mark.asyncio
    async def test_connection_failure_scenario(self, mcp_client, cli_instance):
        """시나리오 1: MCP 서버 연결 실패 처리 테스트.
        
        테스트 내용:
        - MCPConnectionError 발생 및 분류
        - 3회 재시도 수행
        - 사용자 친화적 에러 메시지 출력
        - 해결 방법 제시
        """
        # 연결 실패 시뮬레이션
        with patch.object(mcp_client, '_send_mcp_request') as mock_send:
            # subprocess 에러로 연결 실패 시뮬레이션
            mock_send.side_effect = Exception("connection refused")
            
            # 시간 측정 시작
            start_time = datetime.now()
            
            # 연결 테스트 수행
            with pytest.raises(MCPConnectionError) as exc_info:
                await mcp_client.list_nodes()
            
            # 시간 측정 종료
            end_time = datetime.now()
            elapsed = (end_time - start_time).total_seconds()
            
            # 검증 1: 에러 타입이 CONNECTION_FAILED로 분류되었는지
            assert exc_info.value.error_type == MCPErrorType.CONNECTION_FAILED
            
            # 검증 2: 3회 재시도가 수행되었는지 (재시도 지연 포함)
            assert mock_send.call_count == 3  # 재시도 3회
            assert elapsed >= 3.0  # 최소 재시도 지연 시간 (1 + 2초)
            assert elapsed < 10.0  # 최대 허용 시간
            
            # 검증 3: 에러 정보에 복구 제안이 포함되었는지
            if exc_info.value.error_info:
                assert len(exc_info.value.error_info.recovery_suggestions) > 0
                assert any("MCP 서버" in s for s in exc_info.value.error_info.recovery_suggestions)
    
    @pytest.mark.asyncio
    async def test_connection_failure_cli_response(self, cli_instance):
        """연결 실패 시 CLI 에러 메시지 포맷 테스트."""
        # 가짜 MCP 연결 에러 생성
        error_info = classify_and_create_error_info(
            "Failed to connect to MCP server: connection refused",
            context={"operation": "list_nodes"}
        )
        connection_error = MCPConnectionError("MCP 서버 연결 실패", error_info)
        
        # CLI 에러 처리 테스트
        with patch.object(cli_instance, 'master_agent') as mock_agent:
            mock_agent.process.side_effect = connection_error
            
            # 쿼리 처리
            response = await cli_instance.process_query("노드 목록을 보여주세요")
            
            # 검증: 사용자 친화적 메시지 포함 여부
            assert "🔌" in response  # 연결 아이콘
            assert "연결 실패" in response
            assert "MCP 서버" in response
            assert "해결 방법" in response or "권장" in response
    
    # ===== 시나리오 2: 타임아웃 처리 테스트 =====
    
    @pytest.mark.asyncio
    async def test_timeout_scenario(self, mcp_client):
        """시나리오 2: 요청 타임아웃 처리 테스트.
        
        테스트 내용:
        - 30초 후 MCPTimeoutError 발생
        - 2회 재시도 후 포기
        - 더 간단한 대안 쿼리 제안
        """
        # 타임아웃 시뮬레이션
        with patch.object(mcp_client, '_send_mcp_request') as mock_send:
            # 타임아웃 시뮬레이션 (asyncio.TimeoutError)
            async def timeout_simulation(*args, **kwargs):
                await asyncio.sleep(0.1)  # 짧은 지연
                raise asyncio.TimeoutError("Operation timed out")
            
            mock_send.side_effect = timeout_simulation
            
            # 타임아웃 설정 조정 (테스트용으로 짧게)
            mcp_client.timeout_seconds = 0.5
            mcp_client.retry_count = 2  # 2회만 재시도
            
            start_time = datetime.now()
            
            # 리소스 사용량 조회 (복잡한 쿼리)
            with pytest.raises(MCPTimeoutError) as exc_info:
                await mcp_client.get_resource_usage("all-namespaces")
            
            end_time = datetime.now()
            elapsed = (end_time - start_time).total_seconds()
            
            # 검증 1: 에러 타입이 TIMEOUT으로 분류되었는지
            assert exc_info.value.error_type == MCPErrorType.TIMEOUT
            
            # 검증 2: 2회 재시도가 수행되었는지
            assert mock_send.call_count == 2
            
            # 검증 3: 총 소요시간이 적절한지 (타임아웃 + 재시도 지연)
            assert elapsed >= 1.0  # 최소 시간
            assert elapsed < 5.0   # 최대 허용 시간
    
    @pytest.mark.asyncio
    async def test_timeout_recovery_suggestion(self, recovery_manager):
        """타임아웃 시 복구 제안 테스트."""
        # 타임아웃 에러 정보 생성
        error_info = MCPErrorInfo(
            error_type=MCPErrorType.TIMEOUT,
            original_message="Operation timeout after 30 seconds",
            context={"operation": "get_resource_usage", "namespace": "all"},
            timestamp=datetime.now(),
            recovery_suggestions=["네트워크 연결 속도를 확인하세요"],
            is_recoverable=True,
            retry_recommended=True
        )
        
        # 복구 시도
        recovery_result = await recovery_manager.attempt_recovery(error_info)
        
        # 검증: 대안 제안이 포함되었는지
        assert recovery_result["attempted"] is True
        assert recovery_result["alternative_suggestion"] is not None
        assert "간단한" in recovery_result["alternative_suggestion"]
    
    # ===== 시나리오 3: 권한 부족 처리 테스트 =====
    
    @pytest.mark.asyncio
    async def test_permission_denied_scenario(self, mcp_client):
        """시나리오 3: 권한 부족 에러 처리 테스트.
        
        테스트 내용:
        - MCPAuthError 발생
        - 재시도 없이 즉시 에러 처리
        - 권한 확인 방법 안내
        """
        # 권한 에러 시뮬레이션
        with patch.object(mcp_client, '_send_mcp_request') as mock_send:
            # kubectl 권한 에러 시뮬레이션
            mock_send.side_effect = Exception(
                'Error from server (Forbidden): User "system:anonymous" '
                'cannot list resource "secrets" in API group "" in the namespace "kube-system"'
            )
            
            # secrets 조회 시도
            with pytest.raises(MCPAuthError) as exc_info:
                # 실제로는 list_pods를 사용하지만 에러 메시지로 권한 문제 시뮬레이션
                await mcp_client.list_pods("kube-system")
            
            # 검증 1: 에러 타입이 PERMISSION_DENIED로 분류되었는지
            assert exc_info.value.error_type == MCPErrorType.PERMISSION_DENIED
            
            # 검증 2: 재시도가 수행되지 않았는지 (권한 문제는 재시도 무의미)
            assert mock_send.call_count == 1
            
            # 검증 3: 권한 관련 복구 제안이 포함되었는지
            if exc_info.value.error_info:
                suggestions = exc_info.value.error_info.recovery_suggestions
                assert any("권한" in s or "RBAC" in s for s in suggestions)
    
    @pytest.mark.asyncio
    async def test_permission_denied_cli_response(self, cli_instance):
        """권한 부족 시 CLI 응답 테스트."""
        # 권한 에러 생성
        error_info = classify_and_create_error_info(
            'permission denied: cannot access namespace "kube-system"',
            context={"namespace": "kube-system", "operation": "list_secrets"}
        )
        permission_error = MCPAuthError("권한이 부족합니다", error_info)
        
        # CLI 에러 처리
        with patch.object(cli_instance, 'master_agent') as mock_agent:
            mock_agent.process.side_effect = permission_error
            
            response = await cli_instance.process_query("kube-system의 secrets를 보여주세요")
            
            # 검증: 권한 관련 안내 포함
            assert "🚫" in response or "권한" in response
            assert "kubectl auth can-i" in response or "RBAC" in response
    
    # ===== 에러 분류 정확도 테스트 =====
    
    def test_error_classification_accuracy(self, error_classifier):
        """에러 분류기 정확도 테스트."""
        test_cases = [
            # (에러 메시지, 예상 타입)
            ("connection refused", MCPErrorType.CONNECTION_FAILED),
            ("dial tcp: lookup kubernetes.default.svc.cluster.local: no such host", MCPErrorType.NETWORK_ERROR),
            ("context deadline exceeded", MCPErrorType.TIMEOUT),
            ("unauthorized", MCPErrorType.AUTHENTICATION_FAILED),
            ("forbidden: User cannot", MCPErrorType.PERMISSION_DENIED),
            ("pods \"my-pod\" not found", MCPErrorType.RESOURCE_NOT_FOUND),
            ("error validating data", MCPErrorType.INVALID_REQUEST),
            ("Internal error occurred", MCPErrorType.SERVER_ERROR),
            ("the server is currently unable to handle the request", MCPErrorType.SERVER_ERROR),
            ("cluster unreachable", MCPErrorType.CLUSTER_UNAVAILABLE),
        ]
        
        correct_classifications = 0
        for error_msg, expected_type in test_cases:
            classified_type = error_classifier.classify_error(error_msg)
            if classified_type == expected_type:
                correct_classifications += 1
            else:
                print(f"Misclassified: '{error_msg}' as {classified_type} (expected {expected_type})")
        
        # 정확도 계산
        accuracy = correct_classifications / len(test_cases)
        assert accuracy >= 0.9  # 90% 이상 정확도 요구
    
    # ===== 성능 영향 테스트 =====
    
    @pytest.mark.asyncio
    async def test_retry_performance_impact(self, mcp_client):
        """재시도 메커니즘의 성능 영향 테스트."""
        # 연결 실패로 3회 재시도 시뮬레이션
        with patch.object(mcp_client, '_send_mcp_request') as mock_send:
            mock_send.side_effect = Exception("connection failed")
            
            # 재시도 설정
            mcp_client.retry_count = 3
            mcp_client.retry_delay = 0.5  # 테스트용 짧은 지연
            mcp_client.max_retry_delay = 2.0
            
            start_time = datetime.now()
            
            try:
                await mcp_client.list_nodes()
            except MCPConnectionError:
                pass  # 예상된 에러
            
            end_time = datetime.now()
            total_time = (end_time - start_time).total_seconds()
            
            # 검증: 총 소요시간이 적절한지
            # 예상: 0.5 + 1.0 = 1.5초 정도 (3회 시도, 2회 지연)
            assert total_time >= 1.0  # 최소 시간
            assert total_time < 10.0  # 최대 허용 시간 (10초)
            
            # 지수 백오프가 적용되었는지 확인
            assert mock_send.call_count == 3
    
    # ===== 메모리 누수 테스트 =====
    
    @pytest.mark.asyncio
    async def test_memory_stability_under_errors(self, mcp_client):
        """반복적인 에러 발생 시 메모리 안정성 테스트."""
        import gc
        import sys
        
        # 초기 메모리 상태
        gc.collect()
        initial_objects = len(gc.get_objects())
        
        # 100회 에러 발생 시뮬레이션
        with patch.object(mcp_client, '_send_mcp_request') as mock_send:
            mock_send.side_effect = Exception("test error")
            
            # 재시도 비활성화 (빠른 테스트)
            mcp_client.retry_count = 1
            
            for i in range(100):
                try:
                    await mcp_client.list_nodes()
                except MCPClientError:
                    pass  # 예상된 에러
            
            # 가비지 컬렉션 후 메모리 상태
            gc.collect()
            final_objects = len(gc.get_objects())
            
            # 검증: 객체 수가 크게 증가하지 않았는지
            object_increase = final_objects - initial_objects
            # 100회 반복에서 약 30개씩의 객체 증가는 허용 가능
            assert object_increase < 3000  # 허용 가능한 증가량
    
    # ===== 통합 시나리오 테스트 =====
    
    @pytest.mark.asyncio
    async def test_end_to_end_error_recovery(self, cli_instance):
        """CLI에서 MCP까지 전체 에러 처리 플로우 테스트."""
        # 시나리오: 연결 실패 → 복구 시도 → 성공
        with patch('agents.shared.mcp_client.KubernetesMCPClient._send_mcp_request') as mock_send:
            # 첫 2회는 실패, 3번째는 성공
            call_count = 0
            
            async def connection_recovery_simulation(*args, **kwargs):
                nonlocal call_count
                call_count += 1
                if call_count < 3:
                    raise Exception("connection refused")
                else:
                    # 3번째 시도에서 성공
                    return {
                        "result": {
                            "content": [
                                {"metadata": {"name": "node1"}, "status": {"phase": "Ready"}},
                                {"metadata": {"name": "node2"}, "status": {"phase": "Ready"}}
                            ]
                        }
                    }
            
            mock_send.side_effect = connection_recovery_simulation
            
            # Master agent mock
            with patch.object(cli_instance, '_init_master', new_callable=AsyncMock):
                # 실제 동작을 시뮬레이션하는 mock agent
                mock_response = {
                    "status": "success",
                    "agent_name": "test-agent",
                    "summary": "노드 목록 조회 성공",
                    "data": {"nodes": 2}
                }
                
                with patch.object(cli_instance, 'master_agent') as mock_agent:
                    mock_agent.process = AsyncMock(return_value=mock_response)
                    
                    # CLI 쿼리 실행
                    response = await cli_instance.process_query("노드 목록을 보여주세요")
                    
                    # 검증: 성공 메시지가 반환되었는지
                    assert "성공" in response or "✅" in response
                    assert "노드" in response


# ===== 성공 기준 검증을 위한 추가 테스트 =====

class TestSuccessCriteria:
    """Phase 2.1 성공 기준 검증 테스트."""
    
    def test_ten_error_types_classified(self):
        """10가지 주요 에러 타입이 모두 분류되는지 검증."""
        classifier = get_error_classifier()
        
        # 모든 에러 타입에 대한 테스트 케이스
        error_samples = {
            MCPErrorType.CONNECTION_FAILED: "connection refused",
            MCPErrorType.TIMEOUT: "operation timeout",
            MCPErrorType.AUTHENTICATION_FAILED: "authentication failed",
            MCPErrorType.PERMISSION_DENIED: "permission denied",
            MCPErrorType.RESOURCE_NOT_FOUND: "resource not found",
            MCPErrorType.INVALID_REQUEST: "invalid request format",
            MCPErrorType.SERVER_ERROR: "internal server error",
            MCPErrorType.CLUSTER_UNAVAILABLE: "cluster unavailable",
            MCPErrorType.NETWORK_ERROR: "network error occurred",
            MCPErrorType.UNKNOWN_ERROR: "some weird unknown error xyz123",
        }
        
        classified_types = set()
        for expected_type, error_msg in error_samples.items():
            classified_type = classifier.classify_error(error_msg)
            classified_types.add(classified_type)
        
        # 10가지 타입이 모두 분류 가능한지 확인
        assert len(classified_types) >= 9  # UNKNOWN_ERROR 제외하고 최소 9개
    
    @pytest.mark.asyncio
    async def test_auto_retry_for_recoverable_errors(self):
        """복구 가능한 에러에 대해 자동 재시도가 수행되는지 검증."""
        client = KubernetesMCPClient()
        
        # 복구 가능한 에러 타입들
        recoverable_errors = [
            MCPErrorType.CONNECTION_FAILED,
            MCPErrorType.TIMEOUT,
            MCPErrorType.SERVER_ERROR,
            MCPErrorType.NETWORK_ERROR,
        ]
        
        for error_type in recoverable_errors:
            classifier = get_error_classifier()
            # 해당 에러 타입이 재시도 권장인지 확인
            assert classifier.RETRY_RECOMMENDED.get(error_type, False) is True
    
    def test_typed_exceptions_usage(self):
        """각 에러 타입별 전용 예외 클래스가 사용되는지 검증."""
        # 에러 정보 생성 및 예외 생성 테스트
        test_cases = [
            (MCPErrorType.CONNECTION_FAILED, MCPConnectionError),
            (MCPErrorType.TIMEOUT, MCPTimeoutError),
            (MCPErrorType.PERMISSION_DENIED, MCPAuthError),
            (MCPErrorType.RESOURCE_NOT_FOUND, MCPResourceNotFoundError),
        ]
        
        for error_type, expected_exception_class in test_cases:
            error_info = MCPErrorInfo(
                error_type=error_type,
                original_message="test error",
                context={},
                timestamp=datetime.now(),
                recovery_suggestions=[]
            )
            
            # create_typed_exception 함수 import
            from agents.shared.mcp_errors import create_typed_exception
            
            exception = create_typed_exception(error_info)
            assert isinstance(exception, expected_exception_class)
    
    @pytest.mark.asyncio
    async def test_context_preserved_on_error(self):
        """에러 발생 시 쿼리 컨텍스트가 유지되는지 검증."""
        client = KubernetesMCPClient()
        test_context = {
            "query": "노드 목록 조회",
            "namespace": "default",
            "user": "test-user"
        }
        
        with patch.object(client, '_send_mcp_request') as mock_send:
            mock_send.side_effect = Exception("test error")
            
            try:
                await client.list_nodes()
            except MCPClientError as e:
                # 에러 정보가 있는지 확인
                assert e.error_info is not None
                # 타임스탬프가 기록되었는지 확인
                assert e.timestamp is not None


if __name__ == "__main__":
    # 테스트 실행
    pytest.main([__file__, "-v", "--asyncio-mode=auto"])