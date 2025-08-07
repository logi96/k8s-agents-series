#!/usr/bin/env python3
"""Simple MCP Validation Script.

빠른 MCP 통합 검증을 위한 간단한 스크립트입니다.
"""

import asyncio
import importlib
import logging
import sys
from datetime import datetime

# 로깅 설정
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def safe_import(module_name, class_name=None):
    """안전한 모듈 import"""
    try:
        module = importlib.import_module(module_name)
        if class_name:
            return getattr(module, class_name)
        return module
    except Exception as e:
        logger.warning(f"Failed to import {module_name}.{class_name if class_name else ''}: {str(e)}")
        return None


async def validate_mcp_components():
    """MCP 컴포넌트들 검증"""
    print("=" * 80)
    print("🚀 MCP Integration Validation Started")
    print("=" * 80)
    
    validation_results = {}
    
    # 1. MCP 클라이언트 Import 테스트
    print("\n📦 Testing MCP Client Imports...")
    
    # Kubernetes MCP Client
    KubernetesMCPClient = safe_import("agents.shared.mcp_client", "KubernetesMCPClient")
    if KubernetesMCPClient:
        print("  ✅ KubernetesMCPClient imported successfully")
        validation_results["kubernetes_client_import"] = "✅ PASS"
    else:
        print("  ❌ KubernetesMCPClient import failed")
        validation_results["kubernetes_client_import"] = "❌ FAIL"
    
    # kom MCP Client
    KomMCPClient = safe_import("agents.shared.kom_mcp_client", "KomMCPClient")
    if KomMCPClient:
        print("  ✅ KomMCPClient imported successfully")
        validation_results["kom_client_import"] = "✅ PASS"
    else:
        print("  ❌ KomMCPClient import failed")
        validation_results["kom_client_import"] = "❌ FAIL"
    
    # Kubescape MCP Client
    KubescapeMCPClient = safe_import("mcp_wrappers.kubescape_mcp.client", "KubescapeMCPClient")
    if KubescapeMCPClient:
        print("  ✅ KubescapeMCPClient imported successfully")
        validation_results["kubescape_client_import"] = "✅ PASS"
    else:
        print("  ❌ KubescapeMCPClient import failed")
        validation_results["kubescape_client_import"] = "❌ FAIL"
    
    # Enhanced MCP Client Manager
    EnhancedMCPClientManager = safe_import("mcp_wrappers.mcp_client_manager", "EnhancedMCPClientManager")
    if EnhancedMCPClientManager:
        print("  ✅ EnhancedMCPClientManager imported successfully")
        validation_results["enhanced_manager_import"] = "✅ PASS"
    else:
        print("  ❌ EnhancedMCPClientManager import failed")
        validation_results["enhanced_manager_import"] = "❌ FAIL"
        
    # Import 테스트 통과 여부 확인
    import_failures = sum(1 for result in validation_results.values() if result.startswith("❌"))
    if import_failures > 0:
        print(f"  ⚠️  {import_failures} import failures detected. Continuing with available components...")
    
    # 2. Enhanced MCP Client Manager 테스트 (가능한 경우에만)
    if EnhancedMCPClientManager:
        print("\n🔧 Testing Enhanced MCP Client Manager...")
        try:
            manager = EnhancedMCPClientManager()
            print(f"  ✅ Enhanced MCP Client Manager created")
            
            # 초기화 시도
            print("  🔄 Attempting initialization...")
            initialized = await manager.initialize()
            
            if initialized:
                print(f"  ✅ MCP Client Manager initialized successfully")
                validation_results["manager_init"] = "✅ PASS"
                
                # 헬스체크 수행
                print("  🩺 Performing health check...")
                health_status = await manager.health_check()
                
                overall_status = health_status.get("status", "unknown")
                clients = health_status.get("clients", {})
                
                print(f"  📊 Overall Status: {overall_status}")
                
                # 각 클라이언트 상태 출력
                for client_name, client_status in clients.items():
                    status = client_status.get("status", "unknown")
                    response_time = client_status.get("response_time_ms", 0)
                    priority = client_status.get("priority", "UNKNOWN")
                    
                    status_icon = "✅" if status in ["connected", "healthy"] else "❌"
                    print(f"    {status_icon} {client_name}: {status} ({priority}) - {response_time:.1f}ms")
                    
                    validation_results[f"client_{client_name}"] = f"{status_icon} {status}"
                
                # 기능 보고서
                print("  📋 Getting capabilities report...")
                capabilities = await manager.get_mcp_capabilities()
                total_tools = capabilities.get("total_tools", 0)
                total_servers = capabilities.get("total_servers", 0)
                
                print(f"  🛠️  Total Tools: {total_tools} across {total_servers} servers")
                validation_results["capabilities"] = f"✅ {total_tools} tools, {total_servers} servers"
                
                # 정리
                await manager.shutdown()
                print("  🔚 Manager shutdown completed")
                
            else:
                print(f"  ❌ MCP Client Manager initialization failed")
                validation_results["manager_init"] = "❌ FAIL: Initialization failed"
                
        except Exception as e:
            print(f"  ❌ Enhanced MCP Client Manager test failed: {str(e)}")
            validation_results["manager_init"] = f"❌ FAIL: {str(e)[:50]}"
    else:
        validation_results["manager_init"] = "⚠️ SKIP: EnhancedMCPClientManager not available"
    
    # 3. Individual Client Tests (optional)
    print("\n🔍 Testing Individual Clients...")
    
    # Kubernetes MCP Client
    if KubernetesMCPClient:
        try:
            k8s_client = KubernetesMCPClient()
            k8s_result = await k8s_client.test_connection()
            
            if k8s_result.get("status") == "connected":
                print("  ✅ Kubernetes MCP: Connected")
                validation_results["kubernetes_mcp"] = "✅ CONNECTED"
            else:
                print(f"  ❌ Kubernetes MCP: {k8s_result.get('status', 'failed')}")
                validation_results["kubernetes_mcp"] = f"❌ {k8s_result.get('status', 'failed')}"
        except Exception as e:
            print(f"  ❌ Kubernetes MCP: Error - {str(e)[:50]}")
            validation_results["kubernetes_mcp"] = f"❌ ERROR: {str(e)[:50]}"
    else:
        validation_results["kubernetes_mcp"] = "⚠️ SKIP: Not available"
    
    # kom MCP Client
    if KomMCPClient:
        try:
            kom_client = KomMCPClient()
            kom_result = await kom_client.test_connection()
            
            if kom_result.get("status") == "connected":
                tools_count = kom_result.get("tools_count", 0)
                print(f"  ✅ kom MCP: Connected ({tools_count} tools)")
                validation_results["kom_mcp"] = f"✅ CONNECTED ({tools_count} tools)"
            else:
                print(f"  ❌ kom MCP: {kom_result.get('status', 'failed')}")
                validation_results["kom_mcp"] = f"❌ {kom_result.get('status', 'failed')}"
        except Exception as e:
            print(f"  ⚠️  kom MCP: Error - {str(e)[:50]} (optional)")
            validation_results["kom_mcp"] = f"⚠️ ERROR: {str(e)[:50]}"
    else:
        validation_results["kom_mcp"] = "⚠️ SKIP: Not available"
    
    # Kubescape MCP Client
    if KubescapeMCPClient:
        try:
            async with KubescapeMCPClient() as kubescape_client:
                kubescape_result = await kubescape_client.health_check()
                
                if kubescape_result.get("status") == "healthy":
                    print("  ✅ Kubescape MCP: Healthy")
                    validation_results["kubescape_mcp"] = "✅ HEALTHY"
                else:
                    print(f"  ❌ Kubescape MCP: {kubescape_result.get('status', 'failed')}")
                    validation_results["kubescape_mcp"] = f"❌ {kubescape_result.get('status', 'failed')}"
        except Exception as e:
            print(f"  ⚠️  Kubescape MCP: Error - {str(e)[:50]} (optional)")
            validation_results["kubescape_mcp"] = f"⚠️ ERROR: {str(e)[:50]}"
    else:
        validation_results["kubescape_mcp"] = "⚠️ SKIP: Not available"
    
    # 4. MCP 서버 구성 확인
    print("\n⚙️ Testing MCP Server Configuration...")
    try:
        from pathlib import Path
        import json
        
        config_path = Path("config/mcp-servers.json")
        if config_path.exists():
            with open(config_path) as f:
                mcp_config = json.load(f)
            
            servers = list(mcp_config.keys())
            print(f"  📄 MCP config found: {len(servers)} servers configured")
            print(f"  📋 Configured servers: {', '.join(servers)}")
            
            validation_results["mcp_config"] = f"✅ {len(servers)} servers configured"
        else:
            print(f"  ❌ MCP config not found: {config_path}")
            validation_results["mcp_config"] = "❌ Config not found"
            
    except Exception as e:
        print(f"  ⚠️  MCP config test failed: {str(e)[:50]}")
        validation_results["mcp_config"] = f"⚠️ ERROR: {str(e)[:50]}"
    
    return validation_results


def print_validation_summary(results):
    """검증 결과 요약 출력"""
    print("\n" + "=" * 80)
    print("📊 VALIDATION SUMMARY")
    print("=" * 80)
    
    total_tests = len(results)
    passed_tests = sum(1 for result in results.values() if result.startswith("✅"))
    failed_tests = sum(1 for result in results.values() if result.startswith("❌"))
    warning_tests = sum(1 for result in results.values() if result.startswith("⚠️"))
    
    print(f"Total Tests: {total_tests}")
    print(f"✅ Passed: {passed_tests}")
    print(f"❌ Failed: {failed_tests}")
    print(f"⚠️ Warnings: {warning_tests}")
    print()
    
    # 상세 결과
    for test_name, result in results.items():
        print(f"  {test_name}: {result}")
    
    # 전체 결과 평가
    print("\n" + "-" * 80)
    if failed_tests == 0:
        if warning_tests == 0:
            print("🎉 ALL TESTS PASSED - MCP Integration is fully operational!")
            return 0
        else:
            print("✅ CORE TESTS PASSED - MCP Integration is operational with warnings")
            print("   (Some optional components may not be available)")
            return 0
    else:
        # Critical failures 확인
        critical_failures = [name for name, result in results.items() 
                           if result.startswith("❌") and any(keyword in name for keyword in ["kubernetes", "manager_init"])]
        
        if critical_failures:
            print("❌ CRITICAL TESTS FAILED - MCP Integration has major issues")
            print(f"   Critical failures: {', '.join(critical_failures)}")
            return 1
        else:
            print("⚠️  SOME TESTS FAILED - MCP Integration is partially operational")
            print("   Core functionality appears to work, but some components have issues")
            return 0


async def main():
    """메인 실행 함수"""
    start_time = datetime.now()
    
    try:
        validation_results = await validate_mcp_components()
        
        # 검증 완료 시간
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        print(f"\n⏱️  Validation completed in {duration:.2f} seconds")
        
        # 결과 요약 출력
        exit_code = print_validation_summary(validation_results)
        
        return exit_code
        
    except KeyboardInterrupt:
        print("\n⚠️  Validation interrupted by user")
        return 2
    except Exception as e:
        print(f"\n❌ Validation failed with unexpected error: {str(e)}")
        logger.exception("Validation error details:")
        return 3


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except Exception as e:
        print(f"❌ Critical error: {str(e)}")
        sys.exit(4)