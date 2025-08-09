#!/bin/bash

# Kubescape MCP Server Build Script
echo "Building Kubescape MCP Server..."

# 빌드 전 의존성 체크
echo "Checking dependencies..."

# Go 버전 체크
if ! command -v go &> /dev/null; then
    echo "Error: Go is not installed"
    exit 1
fi

GO_VERSION=$(go version | cut -d' ' -f3 | sed 's/go//')
echo "Go version: $GO_VERSION"

# kubescape CLI 체크
if ! command -v kubescape &> /dev/null; then
    echo "Warning: kubescape CLI not found. Installing..."
    curl -s https://raw.githubusercontent.com/kubescape/kubescape/master/install.sh | /bin/bash
fi

KUBESCAPE_VERSION=$(kubescape version --format json | grep -o '"version":"[^"]*' | sed 's/"version":"//')
echo "kubescape version: $KUBESCAPE_VERSION"

# kubectl 체크
if ! command -v kubectl &> /dev/null; then
    echo "Warning: kubectl CLI not found. Please install kubectl"
fi

# 모듈 의존성 설정
echo "Setting up Go modules..."
go mod tidy

# 빌드
echo "Building binary..."
if go build -o kubescape-mcp-server main.go; then
    echo "Build successful! Binary created: kubescape-mcp-server"
    
    # 실행 권한 부여
    chmod +x kubescape-mcp-server
    
    # 빌드 정보 표시
    echo "Build info:"
    echo "  Binary: $(pwd)/kubescape-mcp-server"
    echo "  Size: $(ls -lh kubescape-mcp-server | awk '{print $5}')"
    echo "  Go version: $GO_VERSION"
    echo "  kubescape version: $KUBESCAPE_VERSION"
    
    # 간단한 테스트
    echo ""
    echo "Running basic test..."
    if echo '{"jsonrpc":"2.0","id":1,"method":"ping"}' | ./kubescape-mcp-server | grep -q "pong"; then
        echo "✓ Basic test passed"
    else
        echo "✗ Basic test failed"
        exit 1
    fi
    
    echo ""
    echo "Build completed successfully!"
    echo "Run './kubescape-mcp-server' to start the server"
    
else
    echo "Build failed!"
    exit 1
fi