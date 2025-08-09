#!/usr/bin/env python3
"""4개 MCP 서버 완전 연결 상태 테스트.

모든 MCP 서버의 연결 상태를 개별적으로 테스트합니다:
1. kubernetes-mcp-server (Node.js)
2. kom-mcp-server (Go binary)
3. victoriametrics-mcp-server (Go binary) 
4. kubescape-mcp-server (Go binary)
"""

import asyncio
import logging
import subprocess
import time
from datetime import datetime
from pathlib import Path

# 로깅 설정
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class CompleteMCPTest:
    """4개 MCP 서버 완전 테스트 클래스."""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.test_results = {}
    
    async def test_all_mcp_servers(self):
        """모든 MCP 서버 개별 테스트."""
        print("🚀 K8s 에이전트 시리즈 - 4개 MCP 서버 완전 연결 테스트")
        print("=" * 80)
        print(f"🕐 테스트 시작: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # 1. VictoriaMetrics MCP 서버 테스트
        await self._test_victoriametrics_server()
        
        # 2. Kubernetes MCP 서버 테스트  
        await self._test_kubernetes_server()
        
        # 3. kom MCP 서버 테스트
        await self._test_kom_server()
        
        # 4. Kubescape MCP 서버 테스트
        await self._test_kubescape_server()
        
        # 5. 통합 Manager 테스트
        await self._test_integrated_manager()
        
        # 최종 결과 출력
        await self._generate_final_report()
    
    async def _test_victoriametrics_server(self):
        """VictoriaMetrics MCP 서버 테스트."""
        print("\n📊 1. VictoriaMetrics MCP 서버 테스트")
        
        try:
            from agents.shared.victoriametrics_mcp_client import VictoriaMetricsMCPClient
            
            async with VictoriaMetricsMCPClient("http://localhost:8080/mcp") as client:
                # 연결 테스트
                result = await client.test_connection()
                
                # 메트릭 쿼리 테스트
                query_result = await client.query_metrics("up")
                
                self.test_results['victoriametrics'] = {
                    'status': 'success' if result.get('status') == 'connected' and query_result.get('status') == 'success' else 'failed',
                    'connection': result.get('status', 'unknown'),
                    'tools': result.get('available_tools', 0),
                    'query_test': query_result.get('status', 'unknown'),
                    'session_id': result.get('session_id', 'none'),
                    'error': None
                }
                
                print(f"   ✅ 연결: {result.get('status', 'unknown')}")
                print(f"   🔧 도구: {result.get('available_tools', 0)}개")
                print(f"   📊 메트릭 쿼리: {query_result.get('status', 'unknown')}")
                
        except Exception as e:
            self.test_results['victoriametrics'] = {
                'status': 'failed',
                'error': str(e)
            }
            print(f"   ❌ 실패: {e}")
    
    async def _test_kubernetes_server(self):
        """Kubernetes MCP 서버 테스트."""
        print("\n🎛️  2. Kubernetes MCP 서버 테스트")
        
        try:
            from agents.shared.mcp_client import KubernetesMCPClient
            
            async with KubernetesMCPClient() as client:
                # 연결 테스트
                result = await client.test_connection()
                
                # 네임스페이스 목록 테스트
                ns_result = await client.list_namespaces()
                
                self.test_results['kubernetes'] = {
                    'status': 'success' if result.get('status') == 'connected' and ns_result.get('status') == 'success' else 'failed',
                    'connection': result.get('status', 'unknown'),
                    'tools': len(result.get('available_tools', [])),
                    'namespaces_test': ns_result.get('status', 'unknown'),
                    'version': result.get('version', 'unknown'),
                    'error': None
                }
                
                print(f"   ✅ 연결: {result.get('status', 'unknown')}")
                print(f"   🔧 도구: {len(result.get('available_tools', []))}개")  
                print(f"   🗂️  네임스페이스 테스트: {ns_result.get('status', 'unknown')}")
                print(f"   📦 버전: {result.get('version', 'unknown')}")
                
        except Exception as e:
            self.test_results['kubernetes'] = {
                'status': 'failed', 
                'error': str(e)
            }
            print(f"   ❌ 실패: {e}")
    
    async def _test_kom_server(self):
        """kom MCP 서버 테스트."""
        print("\n⚙️  3. kom MCP 서버 테스트")
        
        try:
            from agents.shared.kom_mcp_client import KomMCPClient
            
            client = KomMCPClient()
            result = await client.test_connection()
            
            self.test_results['kom'] = {
                'status': 'success' if result.get('status') == 'connected' else 'failed',
                'connection': result.get('status', 'unknown'),
                'tools': result.get('available_tools', 0),
                'version': result.get('version', 'unknown'),
                'error': result.get('error')
            }
            
            print(f"   ✅ 연결: {result.get('status', 'unknown')}")
            print(f"   🔧 도구: {result.get('available_tools', 0)}개")
            if result.get('status') != 'connected':
                print(f"   ⚠️  오류: {result.get('error', 'unknown')}")
                
        except Exception as e:
            self.test_results['kom'] = {
                'status': 'failed',
                'error': str(e) 
            }
            print(f"   ❌ 실패: {e}")
    
    async def _test_kubescape_server(self):
        """Kubescape MCP 서버 테스트."""
        print("\n🛡️  4. Kubescape MCP 서버 테스트")
        
        try:
            # Kubescape MCP 서버 경로 확인
            kubescape_path = self.project_root / "third-party/kubescope_mcp/kubescape-mcp-server/kubescape-mcp-server"
            
            if not kubescape_path.exists():
                self.test_results['kubescape'] = {
                    'status': 'failed',
                    'error': 'Kubescape MCP server binary not found'
                }
                print(f"   ❌ 바이너리 없음: {kubescape_path}")
                return
            
            # 바이너리 실행 테스트 (간단한 버전 확인)
            try:
                result = subprocess.run(
                    [str(kubescape_path), "--help"],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                
                if result.returncode == 0:
                    self.test_results['kubescape'] = {
                        'status': 'available',
                        'connection': 'executable',
                        'tools': 3,  # NSA, MITRE, CIS 프레임워크
                        'binary_path': str(kubescape_path),
                        'error': None
                    }
                    print(f"   ✅ 바이너리 실행 가능")
                    print(f"   🔧 보안 프레임워크: NSA, MITRE, CIS")
                    print(f"   📍 경로: {kubescape_path}")
                else:
                    raise subprocess.CalledProcessError(result.returncode, result.args, result.stderr)
                    
            except subprocess.TimeoutExpired:
                self.test_results['kubescape'] = {
                    'status': 'timeout',
                    'error': 'Binary execution timeout'
                }
                print(f"   ⚠️  바이너리 실행 타임아웃")
                
            except subprocess.CalledProcessError as e:
                self.test_results['kubescape'] = {
                    'status': 'failed', 
                    'error': f'Binary execution failed: {e.stderr}'
                }
                print(f"   ❌ 바이너리 실행 실패: {e.stderr}")
                
        except Exception as e:
            self.test_results['kubescape'] = {
                'status': 'failed',
                'error': str(e)
            }
            print(f"   ❌ 실패: {e}")
    
    async def _test_integrated_manager(self):
        """통합 MCP Client Manager 테스트."""
        print("\n🎛️  5. 통합 MCP Client Manager 테스트")
        
        try:
            from agents.shared.mcp_client import get_mcp_manager
            
            manager = await get_mcp_manager()
            health_result = await manager.health_check()
            
            self.test_results['manager'] = {
                'status': health_result.get('status', 'unknown'),
                'connection_rate': health_result.get('connection_rate', 'unknown'),
                'clients': health_result.get('clients', {}),
                'initialized': health_result.get('initialized', False)
            }
            
            print(f"   ✅ Manager 상태: {health_result.get('status', 'unknown')}")
            print(f"   🔗 연결률: {health_result.get('connection_rate', 'unknown')}")
            
            clients = health_result.get('clients', {})
            for name, status in clients.items():
                status_icon = "✅" if status.get('status') in ['connected', 'healthy'] else "❌"
                print(f"      {status_icon} {name}: {status.get('status', 'unknown')}")
                
        except Exception as e:
            self.test_results['manager'] = {
                'status': 'failed',
                'error': str(e)
            }
            print(f"   ❌ Manager 테스트 실패: {e}")
    
    async def _generate_final_report(self):
        """최종 보고서 생성."""
        print("\n" + "=" * 80)
        print("📋 4개 MCP 서버 완전 연결 상태 최종 보고서")
        print("=" * 80)
        
        # 서버별 상태 요약
        server_info = {
            'victoriametrics': '시계열 메트릭 분석',
            'kubernetes': 'Kubernetes 클러스터 관리', 
            'kom': 'DevOps 워크플로우',
            'kubescape': '보안 컴플라이언스 스캔'
        }
        
        connected_count = 0
        available_count = 0
        total_servers = len(server_info)
        
        print("🔍 서버별 상세 상태:")
        for server_name, description in server_info.items():
            if server_name in self.test_results:
                result = self.test_results[server_name]
                status = result.get('status', 'unknown')
                
                if status == 'success':
                    connected_count += 1
                    available_count += 1
                    status_icon = "✅"
                    status_text = "연결됨"
                elif status == 'available':
                    available_count += 1
                    status_icon = "🟡"
                    status_text = "사용 가능"
                elif status == 'failed':
                    status_icon = "❌"
                    status_text = f"실패 - {result.get('error', 'unknown')}"
                else:
                    status_icon = "⚠️"
                    status_text = f"{status}"
                
                print(f"   {status_icon} {server_name}: {status_text}")
                print(f"      📝 {description}")
                
                if 'tools' in result:
                    print(f"      🔧 도구: {result['tools']}개")
                    
                if 'connection' in result and result['connection'] != status:
                    print(f"      🔗 연결: {result['connection']}")
        
        # Manager 상태
        if 'manager' in self.test_results:
            manager_result = self.test_results['manager']
            manager_status = manager_result.get('status', 'unknown')
            connection_rate = manager_result.get('connection_rate', 'unknown')
            
            print(f"\n🎛️  통합 Manager:")
            print(f"   📊 상태: {manager_status}")
            print(f"   🔗 연결률: {connection_rate}")
        
        # 최종 통계
        print(f"\n📊 최종 통계:")
        print(f"   🎯 완전 연결된 서버: {connected_count}/{total_servers} ({connected_count/total_servers*100:.0f}%)")
        print(f"   🟡 사용 가능한 서버: {available_count}/{total_servers} ({available_count/total_servers*100:.0f}%)")
        
        # 최종 판정
        if connected_count >= 3:
            print(f"\n🎉 축하합니다! {connected_count}/4 MCP 서버가 완전히 연결되었습니다!")
            print("   ✅ K8s 에이전트 시스템이 우수한 상태로 작동합니다.")
        elif available_count >= 3:
            print(f"\n👍 좋습니다! {available_count}/4 MCP 서버가 사용 가능합니다!")
            print("   ✅ K8s 에이전트 시스템이 정상 작동합니다.")
        else:
            print(f"\n⚠️  주의: {available_count}/4 MCP 서버만 사용 가능합니다.")
            print("   🔧 MCP 서버 설정을 점검해주세요.")
        
        print(f"\n📅 테스트 완료: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        return self.test_results

async def main():
    """메인 실행 함수."""
    tester = CompleteMCPTest()
    return await tester.test_all_mcp_servers()

if __name__ == "__main__":
    asyncio.run(main())