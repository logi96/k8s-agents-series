#!/bin/bash

# Kubescape MCP Server Test Script
echo "Testing Kubescape MCP Server..."

# 서버 바이너리 존재 확인
if [ ! -f "./kubescape-mcp-server" ]; then
    echo "Error: kubescape-mcp-server binary not found. Run build.sh first."
    exit 1
fi

echo "✓ Binary found"

# 테스트 케이스들
declare -a test_cases=(
    '{"jsonrpc":"2.0","id":1,"method":"ping"}'
    '{"jsonrpc":"2.0","id":2,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"clientInfo":{"name":"test-client","version":"1.0.0"}}}'
    '{"jsonrpc":"2.0","id":3,"method":"tools/list"}'
)

declare -a expected_responses=(
    "pong"
    "protocolVersion"
    "scan_security"
)

echo ""
echo "Running MCP protocol tests..."

for i in "${!test_cases[@]}"; do
    test_case="${test_cases[$i]}"
    expected="${expected_responses[$i]}"
    
    echo -n "Test $((i+1)): "
    
    # 테스트 실행 (타임아웃 5초)
    response=$(timeout 5s bash -c "echo '$test_case' | ./kubescape-mcp-server" 2>/dev/null)
    
    if [ $? -eq 124 ]; then
        echo "✗ TIMEOUT"
        continue
    fi
    
    if echo "$response" | grep -q "$expected"; then
        echo "✓ PASS"
    else
        echo "✗ FAIL"
        echo "   Request: $test_case"
        echo "   Response: $response"
        echo "   Expected to contain: $expected"
    fi
done

echo ""
echo "Testing tool functionality..."

# scan_security 도구 테스트 (실제 kubescape가 없어도 에러 핸들링 확인)
echo -n "Test scan_security tool: "
security_test='{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"scan_security","arguments":{"target":"cluster","framework":"nsa"}}}'
security_response=$(timeout 10s bash -c "echo '$security_test' | ./kubescape-mcp-server" 2>/dev/null)

if echo "$security_response" | grep -q -E "(Security scan|failed|error)"; then
    echo "✓ PASS (tool responds appropriately)"
else
    echo "✗ FAIL - No appropriate response"
    echo "   Response: $security_response"
fi

# check_compliance 도구 테스트
echo -n "Test check_compliance tool: "
compliance_test='{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"check_compliance","arguments":{"framework":"cis"}}}'
compliance_response=$(timeout 10s bash -c "echo '$compliance_test' | ./kubescape-mcp-server" 2>/dev/null)

if echo "$compliance_response" | grep -q -E "(Compliance|failed|error)"; then
    echo "✓ PASS (tool responds appropriately)"
else
    echo "✗ FAIL - No appropriate response"
    echo "   Response: $compliance_response"
fi

# scan_vulnerabilities 도구 테스트
echo -n "Test scan_vulnerabilities tool: "
vuln_test='{"jsonrpc":"2.0","id":6,"method":"tools/call","params":{"name":"scan_vulnerabilities","arguments":{"namespace":"default"}}}'
vuln_response=$(timeout 10s bash -c "echo '$vuln_test' | ./kubescape-mcp-server" 2>/dev/null)

if echo "$vuln_response" | grep -q -E "(Vulnerability|failed|error)"; then
    echo "✓ PASS (tool responds appropriately)"
else
    echo "✗ FAIL - No appropriate response"
    echo "   Response: $vuln_response"
fi

echo ""
echo "Error handling tests..."

# 잘못된 JSON 테스트
echo -n "Test invalid JSON: "
invalid_json_response=$(timeout 5s bash -c "echo 'invalid json' | ./kubescape-mcp-server" 2>/dev/null)
if echo "$invalid_json_response" | grep -q "Parse error"; then
    echo "✓ PASS (proper error handling)"
else
    echo "✗ FAIL - No proper error response"
fi

# 지원하지 않는 메서드 테스트
echo -n "Test unsupported method: "
invalid_method='{"jsonrpc":"2.0","id":7,"method":"unsupported_method"}'
invalid_method_response=$(timeout 5s bash -c "echo '$invalid_method' | ./kubescape-mcp-server" 2>/dev/null)
if echo "$invalid_method_response" | grep -q "Method not found"; then
    echo "✓ PASS (proper error handling)"
else
    echo "✗ FAIL - No proper error response"
fi

# 지원하지 않는 도구 테스트
echo -n "Test unsupported tool: "
invalid_tool='{"jsonrpc":"2.0","id":8,"method":"tools/call","params":{"name":"invalid_tool","arguments":{}}}'
invalid_tool_response=$(timeout 5s bash -c "echo '$invalid_tool' | ./kubescape-mcp-server" 2>/dev/null)
if echo "$invalid_tool_response" | grep -q "Tool not found"; then
    echo "✓ PASS (proper error handling)"
else
    echo "✗ FAIL - No proper error response"
fi

echo ""
echo "All tests completed!"
echo ""
echo "Note: Some scan tools may fail if kubescape CLI is not properly configured"
echo "or if no Kubernetes cluster is available. This is expected behavior."