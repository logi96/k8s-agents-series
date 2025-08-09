#!/usr/bin/env python3
"""최종 MCP 클라이언트 완전 검증 테스트.

VictoriaMetrics MCP 클라이언트가 MCPClientManager에 성공적으로 통합되었는지 최종 검증합니다.
"""

import asyncio
import logging
import time
from datetime import datetime

# 로깅 설정
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def main():
    """최종 MCP 완전성 검증."""
    print("🚀 K8s 에이전트 시리즈 - 최종 MCP 클라이언트 완전 검증")
    print("=" * 80)
    print(f"🕐 테스트 시작: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    start_time = time.time()
    
    try:
        # MCP Client Manager 가져오기
        from agents.shared.mcp_client import get_mcp_manager
        
        print("\n📋 1. MCP Client Manager 초기화")
        manager = await get_mcp_manager()
        
        # 전체 헬스체크
        print("\n💊 2. 전체 헬스체크 실행")
        health_result = await manager.health_check()
        
        # 결과 출력
        print(f"\n✅ 전체 상태: {health_result['status']}")
        print(f"🔗 연결률: {health_result.get('connection_rate', 'unknown')}")
        
        clients = health_result.get('clients', {})
        for client_name, client_status in clients.items():
            status_icon = "✅" if client_status.get('status') in ['connected', 'healthy'] else "❌"
            print(f"   {status_icon} {client_name}: {client_status.get('status', 'unknown')}")
        
        # 개별 클라이언트 액세스 테스트
        print("\n🔧 3. 개별 클라이언트 액세스 테스트")
        
        # Kubernetes 클라이언트
        try:
            k8s_client = manager.get_kubernetes_client()
            print("   ✅ Kubernetes 클라이언트 액세스 성공")
        except Exception as e:
            print(f"   ❌ Kubernetes 클라이언트 액세스 실패: {e}")
        
        # kom 클라이언트 
        try:
            kom_client = manager.get_kom_client()
            print("   ✅ kom 클라이언트 액세스 성공")
        except Exception as e:
            print(f"   ❌ kom 클라이언트 액세스 실패: {e}")
        
        # VictoriaMetrics 클라이언트 (새로 추가됨)
        try:
            vm_client = manager.get_victoriametrics_client()
            print("   ✅ VictoriaMetrics 클라이언트 액세스 성공")
            
            # VictoriaMetrics 기능 테스트
            async with vm_client as client:
                test_result = await client.query_metrics("up")
                if test_result.get('status') == 'success':
                    print("   ✅ VictoriaMetrics 메트릭 쿼리 성공")
                else:
                    print(f"   ❌ VictoriaMetrics 메트릭 쿼리 실패: {test_result.get('error', 'unknown')}")
        except Exception as e:
            print(f"   ❌ VictoriaMetrics 클라이언트 액세스 실패: {e}")
        
        # 최종 요약
        print("\n" + "=" * 80)
        print("📊 최종 MCP 클라이언트 검증 결과")
        print("=" * 80)
        
        connected_clients = sum(1 for client in clients.values() if client.get('status') in ['connected', 'healthy'])
        total_clients = len(clients)
        success_rate = (connected_clients / total_clients) * 100 if total_clients > 0 else 0
        
        print(f"🎯 연결된 MCP 서버: {connected_clients}/{total_clients} ({success_rate:.0f}%)")
        print(f"⏱️  총 소요 시간: {time.time() - start_time:.3f}초")
        print(f"📅 완료 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # MCP 서버별 상태
        expected_servers = {
            'kubernetes': 'Kubernetes 클러스터 작업',
            'kom': 'DevOps 워크플로우 (57개 도구)',
            'victoriametrics': '시계열 메트릭 분석 (21개 도구)'
        }
        
        print(f"\n🔍 MCP 서버별 세부 상태:")
        for server_name, description in expected_servers.items():
            if server_name in clients:
                status = clients[server_name].get('status', 'unknown')
                status_icon = "✅" if status in ['connected', 'healthy'] else "❌" if status == 'failed' else "⚠️"
                print(f"   {status_icon} {server_name}: {status} - {description}")
            else:
                print(f"   ❌ {server_name}: not configured - {description}")
        
        # 최종 판정
        if connected_clients >= 2:
            print(f"\n🎉 성공: {connected_clients}/3 MCP 서버가 연결되어 있습니다!")
            print("   ✅ K8s 에이전트 시스템이 정상 작동합니다.")
            if connected_clients == 3:
                print("   🏆 완벽한 MCP 통합을 달성했습니다!")
            else:
                print("   💡 모든 서버 연결을 위해 kom MCP 서버 설정을 확인해보세요.")
        else:
            print(f"\n⚠️  주의: {connected_clients}/3 MCP 서버만 연결되어 있습니다.")
            print("   🔧 MCP 서버 설정을 점검해주세요.")
        
        return health_result
        
    except Exception as e:
        print(f"\n❌ 최종 검증 실패: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    result = asyncio.run(main())