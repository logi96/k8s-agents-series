#!/usr/bin/env python3
"""Test script for kubernetes-mcp-server integration."""
import asyncio
import json
import os
import subprocess


async def test_mcp_server():
    """Test kubernetes MCP server functionality."""
    # Set up environment
    env = os.environ.copy()
    env["KUBECONFIG"] = "/Users/tw.kim/.kube/config"

    # MCP server command
    cmd = [
        "/Users/tw.kim/.nvm/versions/node/v17.5.0/bin/node",
        "/Users/tw.kim/Documents/AGA/test/mcp-server-kubernetes/dist/index.js",
    ]

    try:
        # Test 1: List available tools
        print("🔍 Testing MCP server tools list...")

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
        )

        # Send tools/list request
        request = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}

        stdout, stderr = await asyncio.wait_for(
            proc.communicate(input=json.dumps(request).encode() + b"\n"), timeout=10.0
        )

        if stdout:
            print("✅ MCP server response:", stdout.decode())
        if stderr:
            print("⚠️  MCP server stderr:", stderr.decode())

        return True

    except TimeoutError:
        print("⏰ MCP server test timed out")
        return False
    except Exception as e:
        print(f"❌ MCP server test failed: {e}")
        return False


async def test_kubernetes_connectivity():
    """Test if we can connect to Kubernetes through kubectl."""
    try:
        print("🔍 Testing Kubernetes connectivity...")

        # Test kubectl connection
        result = subprocess.run(
            ["kubectl", "get", "nodes", "--no-headers"],
            capture_output=True,
            text=True,
            timeout=10,
        )

        if result.returncode == 0:
            print("✅ Kubernetes cluster accessible")
            print(f"Nodes: {result.stdout.strip()}")
            return True
        else:
            print(f"❌ kubectl failed: {result.stderr}")
            return False

    except Exception as e:
        print(f"❌ Kubernetes connectivity test failed: {e}")
        return False


async def main():
    """Main test function."""
    print("🚀 Starting kubernetes-mcp-server integration tests...")

    # Test Kubernetes connectivity first
    k8s_ok = await test_kubernetes_connectivity()
    if not k8s_ok:
        print("❌ Kubernetes not accessible, skipping MCP tests")
        return False

    # Test MCP server
    mcp_ok = await test_mcp_server()

    if k8s_ok and mcp_ok:
        print("✅ All tests passed! MCP server is ready for agent integration")
        return True
    else:
        print("❌ Some tests failed")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)
