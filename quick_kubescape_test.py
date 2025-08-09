#!/usr/bin/env python3
"""Quick kubescape-mcp connectivity test."""

import asyncio
import logging
import sys
import time

# Add project root to path
sys.path.insert(0, '/Users/tw.kim/Documents/AGA/test/k8s-agents-series')

from agents.security_agent import SecurityAgent

# Configure minimal logging
logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)

async def quick_test():
    """Quick test of kubescape integration."""
    print("🚀 Quick kubescape-mcp Integration Test")
    print("="*50)
    
    try:
        # Test SecurityAgent initialization
        print("1️⃣ Initializing SecurityAgent...")
        security_agent = SecurityAgent()
        print("✅ SecurityAgent initialized successfully")
        
        # Test health check
        print("2️⃣ Testing kubescape connectivity...")
        start_time = time.time()
        health = await asyncio.wait_for(
            security_agent._test_kubescape_connectivity(),
            timeout=10.0  # 10 second timeout
        )
        test_time = (time.time() - start_time) * 1000
        
        print(f"⏱️ Health check completed in {test_time:.1f}ms")
        
        if health.get("status") == "connected":
            print("✅ kubescape-mcp-server: CONNECTED")
            print(f"   📋 Available tools: {health.get('available_tools', 0)}")
            print(f"   🛡️ Frameworks: {health.get('supported_frameworks', [])}")
            print("🎉 kubescape integration is working!")
            return True
        else:
            print("❌ kubescape-mcp-server: DISCONNECTED")
            print(f"   Error: {health.get('error', 'Unknown')}")
            return False
            
    except asyncio.TimeoutError:
        print("⏰ Test timed out - kubescape server may be starting")
        return False
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        return False

if __name__ == "__main__":
    try:
        success = asyncio.run(quick_test())
        print("\n" + "="*50)
        if success:
            print("🎯 RESULT: kubescape-mcp integration SUCCESSFUL")
        else:
            print("⚠️ RESULT: kubescape-mcp integration NEEDS ATTENTION")
        print("="*50)
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n⏹️ Test interrupted")
        sys.exit(1)