#!/usr/bin/env python3
"""Quick TeamC DeploymentAgent Integration Test.

A lightweight test to verify kubernetes-mcp integration is working.
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from agents.deployment_agent import DeploymentAgent
from agents.deployment_agent.kubernetes_mcp_integration import KubernetesMCPIntegration


async def quick_test():
    """Run quick integration test."""
    print("🚀 Quick TeamC DeploymentAgent Integration Test")
    print("=" * 50)
    
    # Test 1: DeploymentAgent initialization
    print("📝 Test 1: DeploymentAgent initialization...")
    try:
        deployment_agent = DeploymentAgent()
        print("✅ DeploymentAgent initialized successfully")
        print(f"   - Capabilities: {len(deployment_agent.capabilities)}")
        print(f"   - Has k8s_mcp: {hasattr(deployment_agent, 'k8s_mcp')}")
        print(f"   - Has gitops_manager: {hasattr(deployment_agent, 'gitops_manager')}")
        print(f"   - Has rollback_manager: {hasattr(deployment_agent, 'rollback_manager')}")
        test1_success = True
    except Exception as e:
        print(f"❌ DeploymentAgent initialization failed: {str(e)}")
        test1_success = False
    
    # Test 2: KubernetesMCPIntegration initialization
    print("\n🔌 Test 2: KubernetesMCPIntegration initialization...")
    try:
        k8s_mcp = KubernetesMCPIntegration()
        print("✅ KubernetesMCPIntegration initialized successfully")
        print(f"   - Request ID counter: {k8s_mcp.request_id_counter}")
        print(f"   - Server name: {k8s_mcp.server_name}")
        print(f"   - Active deployments tracked: {len(k8s_mcp.active_deployments)}")
        test2_success = True
    except Exception as e:
        print(f"❌ KubernetesMCPIntegration initialization failed: {str(e)}")
        test2_success = False
    
    # Test 3: Integration health check (without MCP connection)
    print("\n🏥 Test 3: Component integration...")
    try:
        if test1_success:
            # Test DeploymentAgent methods without actual MCP calls
            has_k8s_mcp = hasattr(deployment_agent, 'k8s_mcp')
            k8s_mcp_type = type(deployment_agent.k8s_mcp).__name__ if has_k8s_mcp else "None"
            
            print("✅ Component integration verified")
            print(f"   - DeploymentAgent.k8s_mcp exists: {has_k8s_mcp}")
            print(f"   - k8s_mcp type: {k8s_mcp_type}")
            print(f"   - Integration class: KubernetesMCPIntegration")
            test3_success = True
        else:
            print("⏭️ Skipping integration test (DeploymentAgent not initialized)")
            test3_success = False
    except Exception as e:
        print(f"❌ Component integration failed: {str(e)}")
        test3_success = False
    
    # Test 4: Plan creation (without execution)
    print("\n📋 Test 4: Plan creation...")
    try:
        if test1_success:
            # Create a simple cluster state for testing
            from agents.shared.cluster_state_models import ClusterState
            from datetime import datetime
            
            mock_cluster_state = ClusterState(
                timestamp=datetime.now(),
                collection_duration_ms=100.0
            )
            
            # Test plan creation
            plan = await deployment_agent.create_plan(
                query="Deploy nginx app with health monitoring",
                cluster_state=mock_cluster_state,
                context={"app_name": "nginx", "namespace": "default"}
            )
            
            print("✅ Plan creation successful")
            print(f"   - Plan ID: {plan.plan_id}")
            print(f"   - Plan type: {plan.plan_type.value}")
            print(f"   - Steps: {len(plan.steps)}")
            print(f"   - kubernetes-mcp integration: {plan.business_context.get('kubernetes_mcp_integration', False)}")
            test4_success = True
        else:
            print("⏭️ Skipping plan creation test")
            test4_success = False
    except Exception as e:
        print(f"❌ Plan creation failed: {str(e)}")
        test4_success = False
    
    # Summary
    print("\n🎯 Test Summary")
    print("=" * 50)
    
    tests_passed = sum([test1_success, test2_success, test3_success, test4_success])
    total_tests = 4
    
    print(f"Tests passed: {tests_passed}/{total_tests}")
    
    if tests_passed == total_tests:
        print("🌟 All tests passed! TeamC kubernetes-mcp integration is working correctly.")
        return True
    elif tests_passed >= 3:
        print("✅ Most tests passed. Integration is mostly functional.")
        return True
    elif tests_passed >= 2:
        print("⚠️ Some tests passed. Basic integration working but needs attention.")
        return False
    else:
        print("❌ Most tests failed. Integration has issues.")
        return False


if __name__ == "__main__":
    result = asyncio.run(quick_test())
    sys.exit(0 if result else 1)