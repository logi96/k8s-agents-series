#!/usr/bin/env python3
"""
kubescape MCP 서버 check_compliance 도구 검증 테스트
Phase 2 Day 4: check_compliance 도구 구현 완성도 검증
"""

import subprocess
import json
import time
import sys
import os

class KubescapeMCPTester:
    def __init__(self):
        self.server_process = None
        self.test_results = []
        
    def start_server(self):
        """MCP 서버 시작"""
        try:
            # PATH에 kubescape 추가
            env = os.environ.copy()
            env['PATH'] = env['PATH'] + ':/Users/tw.kim/.kubescape/bin'
            
            self.server_process = subprocess.Popen(
                ['./kubescape-mcp-server'],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env
            )
            time.sleep(1)  # 서버 시작 대기
            print("✓ kubescape MCP 서버 시작됨")
            return True
        except Exception as e:
            print(f"✗ 서버 시작 실패: {e}")
            return False
    
    def send_request(self, method, params=None):
        """MCP 요청 전송"""
        if not self.server_process:
            return None
            
        request = {
            "jsonrpc": "2.0",
            "id": int(time.time()),
            "method": method
        }
        
        if params:
            request["params"] = params
            
        request_json = json.dumps(request) + '\n'
        
        try:
            self.server_process.stdin.write(request_json)
            self.server_process.stdin.flush()
            
            response_line = self.server_process.stdout.readline()
            if response_line:
                return json.loads(response_line.strip())
        except Exception as e:
            print(f"요청 전송 오류: {e}")
            return None
    
    def test_initialize(self):
        """초기화 테스트"""
        print("\n=== 초기화 테스트 ===")
        response = self.send_request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {}
        })
        
        if response and response.get("result"):
            result = response["result"]
            protocol_version = result.get("protocolVersion")
            server_info = result.get("serverInfo", {})
            
            print(f"✓ 프로토콜 버전: {protocol_version}")
            print(f"✓ 서버 정보: {server_info.get('name')} v{server_info.get('version')}")
            return True
        else:
            print("✗ 초기화 실패")
            return False
    
    def test_tools_list(self):
        """도구 목록 테스트"""
        print("\n=== 도구 목록 테스트 ===")
        response = self.send_request("tools/list")
        
        if response and response.get("result"):
            tools = response["result"].get("tools", [])
            print(f"✓ 총 {len(tools)}개 도구 발견")
            
            compliance_tool = None
            for tool in tools:
                print(f"  - {tool['name']}: {tool['description'][:60]}...")
                if tool['name'] == 'check_compliance':
                    compliance_tool = tool
            
            if compliance_tool:
                print(f"\n✓ check_compliance 도구 발견")
                schema = compliance_tool.get('inputSchema', {})
                properties = schema.get('properties', {})
                required = schema.get('required', [])
                
                print("  파라미터:")
                for param, details in properties.items():
                    req_marker = "(필수)" if param in required else "(선택)"
                    enum_info = f" - 옵션: {details.get('enum', [])}" if details.get('enum') else ""
                    print(f"    - {param} {req_marker}: {details.get('description')}{enum_info}")
                
                return True
            else:
                print("✗ check_compliance 도구를 찾을 수 없음")
                return False
        else:
            print("✗ 도구 목록 조회 실패")
            return False
    
    def test_check_compliance_tool(self):
        """check_compliance 도구 테스트"""
        print("\n=== check_compliance 도구 테스트 ===")
        
        # 테스트 케이스들
        test_cases = [
            {
                "name": "CIS 프레임워크 전체 클러스터 컴플라이언스 체크",
                "args": {"framework": "cis"}
            },
            {
                "name": "NSA 프레임워크 특정 네임스페이스 컴플라이언스 체크", 
                "args": {"framework": "nsa", "namespace": "default"}
            },
            {
                "name": "MITRE 프레임워크 컴플라이언스 체크",
                "args": {"framework": "mitre"}
            },
            {
                "name": "잘못된 프레임워크 테스트 (에러 처리 확인)",
                "args": {"framework": "invalid-framework"}
            }
        ]
        
        success_count = 0
        for i, test_case in enumerate(test_cases, 1):
            print(f"\n--- 테스트 케이스 {i}: {test_case['name']} ---")
            
            response = self.send_request("tools/call", {
                "name": "check_compliance",
                "arguments": test_case['args']
            })
            
            if response:
                if response.get("result"):
                    result = response["result"]
                    content = result.get("content", [])
                    is_error = result.get("isError", False)
                    
                    if content and len(content) > 0:
                        output = content[0].get("text", "")
                        
                        if is_error:
                            print(f"⚠️  예상된 오류: {output[:100]}...")
                            if i == 4:  # 마지막 테스트는 에러가 예상됨
                                success_count += 1
                        else:
                            try:
                                # JSON 파싱 시도
                                compliance_data = json.loads(output)
                                print(f"✓ 컴플라이언스 결과 수신됨")
                                
                                # 주요 필드 검증
                                framework = compliance_data.get("framework")
                                score = compliance_data.get("compliance_score")
                                passed = compliance_data.get("passed_controls")
                                failed = compliance_data.get("failed_controls")
                                scan_time = compliance_data.get("scan_time")
                                
                                print(f"  프레임워크: {framework}")
                                print(f"  컴플라이언스 점수: {score}%")
                                print(f"  통과한 컨트롤: {passed}")
                                print(f"  실패한 컨트롤: {failed}")
                                print(f"  스캔 시간: {scan_time}")
                                
                                success_count += 1
                            except json.JSONDecodeError:
                                print(f"⚠️  JSON 파싱 실패: {output[:100]}...")
                    else:
                        print("✗ 응답 내용이 비어있음")
                elif response.get("error"):
                    error = response["error"]
                    print(f"⚠️  MCP 오류: {error.get('message')}")
                    if i == 4:  # 마지막 테스트는 에러가 예상됨
                        success_count += 1
                else:
                    print("✗ 알 수 없는 응답 형식")
            else:
                print("✗ 응답 없음")
        
        print(f"\n=== 결과: {success_count}/{len(test_cases)} 테스트 성공 ===")
        return success_count >= 3  # 4개 중 최소 3개는 성공해야 함
    
    def test_spec_compliance(self):
        """스펙 준수도 검증"""
        print("\n=== 원래 계획 스펙 준수도 검증 ===")
        
        # 도구 목록에서 check_compliance 스펙 확인
        response = self.send_request("tools/list")
        if not response or not response.get("result"):
            print("✗ 도구 목록 조회 실패")
            return False
            
        tools = response["result"].get("tools", [])
        compliance_tool = None
        for tool in tools:
            if tool['name'] == 'check_compliance':
                compliance_tool = tool
                break
        
        if not compliance_tool:
            print("✗ check_compliance 도구를 찾을 수 없음")
            return False
        
        schema = compliance_tool.get('inputSchema', {})
        properties = schema.get('properties', {})
        required = schema.get('required', [])
        
        # 필수 요구사항 검증
        checks = []
        
        # 1. framework 파라미터 (필수)
        if 'framework' in properties and 'framework' in required:
            framework_enum = properties['framework'].get('enum', [])
            expected_frameworks = {'nsa', 'mitre', 'cis', 'pci-dss'}
            if expected_frameworks.issubset(set(framework_enum)):
                checks.append("✓ framework 파라미터: 필수, 모든 프레임워크 지원")
            else:
                checks.append("⚠️ framework 파라미터: 일부 프레임워크 누락")
        else:
            checks.append("✗ framework 파라미터: 누락 또는 필수 아님")
        
        # 2. namespace 파라미터 (선택사항)
        if 'namespace' in properties and 'namespace' not in required:
            checks.append("✓ namespace 파라미터: 선택사항으로 구현됨")
        elif 'namespace' in properties:
            checks.append("⚠️ namespace 파라미터: 선택사항이어야 하는데 필수로 설정됨")
        else:
            checks.append("✗ namespace 파라미터: 누락")
        
        # 3. 추가 기능: controls 파라미터
        if 'controls' in properties:
            checks.append("✓ controls 파라미터: 추가 기능으로 구현됨")
        else:
            checks.append("ℹ️ controls 파라미터: 미구현 (원래 계획에 없었음)")
        
        for check in checks:
            print(f"  {check}")
        
        success_checks = sum(1 for check in checks if check.startswith("✓"))
        total_checks = len([check for check in checks if not check.startswith("ℹ️")])
        
        print(f"\n스펙 준수도: {success_checks}/{total_checks} ({success_checks/total_checks*100:.1f}%)")
        return success_checks >= total_checks * 0.8  # 80% 이상 준수
    
    def stop_server(self):
        """서버 종료"""
        if self.server_process:
            self.server_process.terminate()
            self.server_process.wait()
            print("✓ 서버 종료됨")
    
    def run_all_tests(self):
        """모든 테스트 실행"""
        print("🚀 kubescape MCP 서버 check_compliance 도구 검증 시작")
        print("=" * 60)
        
        if not self.start_server():
            return False
        
        try:
            tests = [
                ("초기화", self.test_initialize),
                ("도구 목록", self.test_tools_list), 
                ("check_compliance 도구", self.test_check_compliance_tool),
                ("스펙 준수도", self.test_spec_compliance)
            ]
            
            results = []
            for test_name, test_func in tests:
                print(f"\n{'='*20} {test_name} 테스트 {'='*20}")
                success = test_func()
                results.append((test_name, success))
                print(f"결과: {'✓ 성공' if success else '✗ 실패'}")
            
            # 최종 결과
            print("\n" + "="*60)
            print("🎯 최종 검증 결과")
            print("="*60)
            
            success_count = sum(1 for _, success in results if success)
            total_tests = len(results)
            
            for test_name, success in results:
                status = "✅ PASS" if success else "❌ FAIL"
                print(f"{status} {test_name}")
            
            overall_success = success_count >= total_tests * 0.75  # 75% 이상 성공
            print(f"\n총점: {success_count}/{total_tests} ({success_count/total_tests*100:.1f}%)")
            print(f"전체 평가: {'🎉 SUCCESS' if overall_success else '⚠️ NEEDS IMPROVEMENT'}")
            
            return overall_success
            
        finally:
            self.stop_server()

if __name__ == "__main__":
    tester = KubescapeMCPTester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)