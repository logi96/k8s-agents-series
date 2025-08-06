# K8s 지능형 운영 시스템 - 개발 환경 설정

> **K8s 지능형 운영 시스템** - 완전 자동화된 개발 환경 구성  
> Python 3.11+, uv 패키지 매니저, 멀티 모듈 프로젝트 설정

## 📖 문서 네비게이션

- **[환경 설정](01-environment-setup.md)** ← 현재 문서
- [테스트 전략](02-testing-strategy.md)
- [배포 가이드](03-deployment-guide.md)
- [디버깅 가이드](04-debugging-guide.md)

---

## 1. 시스템 요구사항

### 1.1 필수 소프트웨어

```yaml
개발 환경 요구사항:

기본 요구사항:
  - Python: 3.11+ (필수)
  - Git: 2.30+
  - Docker: 24.0+
  - kubectl: 1.28+

패키지 관리:
  - uv: 0.6.0+ (Python 패키지 매니저)
  - Node.js: 18+ (문서 생성용, 선택사항)

클러스터 접근:
  - Kubernetes 클러스터 (로컬 또는 원격)
  - kubeconfig 파일 설정 완료

MCP 서버 바이너리:
  - kom MCP 서버 (Go 바이너리)
  - kubernetes-mcp-server (Node.js)

개발 도구 (권장):
  - VS Code 또는 PyCharm
  - Docker Desktop (로컬 개발용)
  - git-lfs (대용량 파일 처리)
  - Go 1.21+ (kom 바이너리 빌드용, 선택사항)
```

### 1.2 하드웨어 권장사양

```yaml
최소 사양:
  - CPU: 4 cores
  - RAM: 8GB
  - Disk: 20GB 여유공간

권장 사양:
  - CPU: 8 cores
  - RAM: 16GB
  - Disk: 50GB SSD
  - Network: 안정적인 인터넷 연결

개발 성능 최적화:
  - SSD 스토리지 (필수)
  - 16GB+ RAM (AI 모델 로딩용)
  - 고속 인터넷 (MCP 서버 통신용)
```

## 2. 자동화된 환경 설정

### 2.1 원클릭 설정 스크립트

```bash
#!/bin/bash
# scripts/setup.sh - 전체 개발 환경 자동 설정

set -e

echo "🚀 K8s Intelligent Operations System - Development Setup"
echo "======================================================="

# 색상 정의
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 로깅 함수
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Python 버전 확인
check_python_version() {
    log_info "Checking Python version..."
    
    if ! command -v python3 &> /dev/null; then
        log_error "Python 3 not found. Please install Python 3.11+"
        exit 1
    fi
    
    python_version=$(python3 --version 2>&1 | cut -d' ' -f2 | cut -d'.' -f1-2)
    required_version="3.11"
    
    if [[ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]]; then
        log_error "Python $required_version or higher required, found $python_version"
        log_info "Please install Python 3.11+ from https://python.org"
        exit 1
    fi
    
    log_success "Python $python_version detected"
}

# uv 패키지 매니저 설치
install_uv() {
    log_info "Checking uv package manager..."
    
    if ! command -v uv &> /dev/null; then
        log_info "Installing uv package manager..."
        curl -LsSf https://astral.sh/uv/install.sh | sh
        
        # PATH 업데이트
        export PATH="$HOME/.cargo/bin:$PATH"
        
        # 셸 설정 파일 업데이트
        if [[ -f "$HOME/.bashrc" ]]; then
            echo 'export PATH="$HOME/.cargo/bin:$PATH"' >> ~/.bashrc
        fi
        
        if [[ -f "$HOME/.zshrc" ]]; then
            echo 'export PATH="$HOME/.cargo/bin:$PATH"' >> ~/.zshrc
        fi
        
        log_success "uv installed successfully"
    else
        uv_version=$(uv --version | cut -d' ' -f2)
        log_success "uv $uv_version already installed"
    fi
}

# Docker 설치 확인
check_docker() {
    log_info "Checking Docker installation..."
    
    if ! command -v docker &> /dev/null; then
        log_warning "Docker not found. Please install Docker Desktop"
        log_info "Download from: https://www.docker.com/products/docker-desktop"
        return 1
    fi
    
    if ! docker info &> /dev/null; then
        log_warning "Docker daemon not running. Please start Docker"
        return 1
    fi
    
    docker_version=$(docker --version | cut -d' ' -f3 | cut -d',' -f1)
    log_success "Docker $docker_version is running"
}

# kubectl 설치 확인
check_kubectl() {
    log_info "Checking kubectl installation..."
    
    if ! command -v kubectl &> /dev/null; then
        log_warning "kubectl not found. Installing kubectl..."
        
        # OS별 kubectl 설치
        if [[ "$OSTYPE" == "darwin"* ]]; then
            # macOS
            curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/darwin/amd64/kubectl"
            chmod +x kubectl
            sudo mv kubectl /usr/local/bin/
        elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
            # Linux
            curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
            chmod +x kubectl
            sudo mv kubectl /usr/local/bin/
        else
            log_warning "Please install kubectl manually for your OS"
            return 1
        fi
    fi
    
    kubectl_version=$(kubectl version --client --short 2>/dev/null | cut -d' ' -f3)
    log_success "kubectl $kubectl_version installed"
}

# 프로젝트 의존성 설치
install_dependencies() {
    log_info "Installing project dependencies..."
    
    # 루트 프로젝트 의존성
    log_info "Installing root dependencies..."
    uv sync
    
    # 각 모듈별 의존성 설치
    log_info "Installing agent modules..."
    for module in agents/*/; do
        if [[ -f "$module/pyproject.toml" ]]; then
            module_name=$(basename "$module")
            log_info "  - Setting up agents/$module_name"
            (cd "$module" && uv sync)
        fi
    done
    
    log_info "Installing MCP wrapper modules..."
    for module in mcp_wrappers/*/; do
        if [[ -f "$module/pyproject.toml" ]]; then
            module_name=$(basename "$module")
            log_info "  - Setting up mcp_wrappers/$module_name"
            (cd "$module" && uv sync)
        fi
    done
    
    log_info "Installing interface modules..."
    for module in interfaces/*/; do
        if [[ -f "$module/pyproject.toml" ]]; then
            module_name=$(basename "$module")
            log_info "  - Setting up interfaces/$module_name"
            (cd "$module" && uv sync)
        fi
    done
    
    log_success "All dependencies installed"
}

# kom MCP 서버 바이너리 설정
setup_kom_binary() {
    log_info "Setting up kom MCP server binary..."
    
    # third-party 디렉토리 생성
    mkdir -p third-party/kom
    
    # kom 바이너리 다운로드 또는 빌드
    if [[ ! -f "third-party/kom/kom" ]]; then
        log_info "kom binary not found, attempting to download..."
        
        # 아키텍처 감지
        ARCH=$(uname -m)
        OS=$(uname -s | tr '[:upper:]' '[:lower:]')
        
        case $ARCH in
            x86_64) ARCH="amd64" ;;
            arm64|aarch64) ARCH="arm64" ;;
            *) log_warning "Unsupported architecture: $ARCH" ;;
        esac
        
        case $OS in
            linux|darwin) ;;
            *) log_warning "Unsupported OS: $OS" ;;
        esac
        
        # GitHub에서 kom 바이너리 다운로드 시도
        KOM_VERSION="latest"
        DOWNLOAD_URL="https://github.com/weibaohui/kom/releases/${KOM_VERSION}/download/kom-${OS}-${ARCH}"
        
        log_info "Downloading kom binary from: $DOWNLOAD_URL"
        
        if command -v curl &> /dev/null; then
            if curl -L -o "third-party/kom/kom" "$DOWNLOAD_URL" 2>/dev/null; then
                chmod +x "third-party/kom/kom"
                log_success "kom binary downloaded successfully"
            else
                log_warning "Download failed, attempting to build from source..."
                build_kom_from_source
            fi
        elif command -v wget &> /dev/null; then
            if wget -O "third-party/kom/kom" "$DOWNLOAD_URL" 2>/dev/null; then
                chmod +x "third-party/kom/kom"
                log_success "kom binary downloaded successfully"
            else
                log_warning "Download failed, attempting to build from source..."
                build_kom_from_source
            fi
        else
            log_warning "curl or wget not found, attempting to build from source..."
            build_kom_from_source
        fi
    else
        log_info "kom binary already exists"
    fi
    
    # kom 바이너리 실행 테스트
    if [[ -x "third-party/kom/kom" ]]; then
        log_info "Testing kom binary..."
        if timeout 5s ./third-party/kom/kom --help >/dev/null 2>&1; then
            log_success "kom binary is functional"
        else
            log_warning "kom binary test failed (expected for MCP mode)"
        fi
    else
        log_error "kom binary not found or not executable"
        return 1
    fi
}

# kom 소스에서 빌드
build_kom_from_source() {
    log_info "Building kom from source..."
    
    if command -v go &> /dev/null; then
        cd third-party/kom
        
        # kom 저장소 클론
        if [[ ! -d ".git" ]]; then
            log_info "Cloning kom repository..."
            git clone https://github.com/weibaohui/kom.git .
        fi
        
        # Go 바이너리 빌드
        log_info "Building kom binary..."
        if go build -o kom main.go; then
            chmod +x kom
            log_success "kom built from source successfully"
        else
            log_error "Failed to build kom from source"
            return 1
        fi
        
        cd ../..
    else
        log_error "Go not found, cannot build kom from source"
        log_info "Please install Go 1.21+ or download kom binary manually"
        log_info "Repository: https://github.com/weibaohui/kom"
        return 1
    fi
}

# 개발 도구 설정
setup_dev_tools() {
    log_info "Setting up development tools..."
    
    # pre-commit 설치 및 설정
    uv add --dev pre-commit
    
    if [[ -f ".pre-commit-config.yaml" ]]; then
        uv run pre-commit install
        log_success "pre-commit hooks installed"
    fi
    
    # 개발용 패키지 추가
    uv add --dev pytest pytest-asyncio pytest-cov
    uv add --dev black ruff mypy
    uv add --dev rich typer
    
    log_success "Development tools configured"
}

# 환경 변수 파일 생성
create_env_file() {
    log_info "Creating environment configuration..."
    
    if [[ ! -f .env ]]; then
        cat > .env << 'EOF'
# ==============================================
# K8s Intelligent Operations - Environment Config
# ==============================================

# 개발 환경 설정
ENV=development
DEBUG=true
LOG_LEVEL=DEBUG
LOG_FORMAT=json

# LLM Provider 설정
LLM_PROVIDER=bedrock
# LLM_PROVIDER=openai
# LLM_PROVIDER=anthropic

# AWS 설정 (Bedrock 사용시)
AWS_REGION=us-east-1
AWS_PROFILE=default
# AWS_ACCESS_KEY_ID=your-access-key
# AWS_SECRET_ACCESS_KEY=your-secret-key

# OpenAI 설정
# OPENAI_API_KEY=your-openai-api-key
# OPENAI_MODEL=gpt-4

# Anthropic 설정  
# ANTHROPIC_API_KEY=your-anthropic-api-key
# ANTHROPIC_MODEL=claude-3-sonnet-20240229

# MCP 서버 설정
# MCP 서버 설정 (듀얼 MCP 아키텍처)
# kom MCP 서버 (stdio 모드, Go 바이너리) - 50개 DevOps 도구
KOM_BINARY_PATH=./third-party/kom/kom
KOM_MCP_MODE=stdio
KOM_SSE_PORT=9096

# kubernetes-mcp-server (stdio 모드, Node.js) - 21개 kubectl 도구
KUBERNETES_MCP_PATH=./third-party/mcp-server-kubernetes/dist/index.js
NODE_PATH=/Users/tw.kim/.nvm/versions/node/v17.5.0/bin/node

# MCP 서버 통신 모드 (stdio가 기본, SSE는 kom만 지원)
MCP_COMMUNICATION_MODE=stdio
MCP_TIMEOUT_SECONDS=30
MCP_RETRY_COUNT=3

# 기타 MCP 서버 URL (향후 확장용)
PROMETHEUS_URL=http://localhost:9090
FLUENTBIT_MCP_URL=localhost:50052
TRIVY_MCP_URL=localhost:50054

# 데이터베이스 설정 (개발용)
DATABASE_URL=sqlite:///./k8s_ops_dev.db

# 모니터링 설정
METRICS_PORT=8000
HEALTH_CHECK_PORT=8001

# 보안 설정
SECRET_KEY=dev-secret-key-change-in-production
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=30

# 성능 설정
MAX_CONCURRENT_QUERIES=10
QUERY_TIMEOUT_SECONDS=300
CACHE_TTL_SECONDS=300

# 개발 모드 플래그
ENABLE_MOCK_MCP=true
ENABLE_DEBUG_TOOLBAR=true
ENABLE_PROFILING=false
EOF
        log_success "Environment file created (.env)"
        log_warning "Please review and update .env file with your configuration"
    else
        log_info "Environment file already exists"
    fi
}

# 개발 서버 스크립트 생성
create_dev_scripts() {
    log_info "Creating development scripts..."
    
    # 개발 서버 스크립트
    cat > scripts/dev-server.sh << 'EOF'
#!/bin/bash
# 개발 서버 시작 스크립트

set -e

echo "🚀 Starting K8s Ops Development Environment"
echo "==========================================="

# 환경 변수 로드
if [[ -f .env ]]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

# PID 파일 디렉토리 생성
mkdir -p .dev-pids

# 정리 함수
cleanup() {
    echo ""
    echo "🛑 Shutting down development servers..."
    
    # 저장된 PID로 프로세스 종료
    for pidfile in .dev-pids/*.pid; do
        if [[ -f "$pidfile" ]]; then
            pid=$(cat "$pidfile")
            if kill -0 "$pid" 2>/dev/null; then
                echo "  Stopping process $pid"
                kill "$pid"
            fi
            rm -f "$pidfile"
        fi
    done
    
    echo "✅ All development servers stopped"
    exit 0
}

# 시그널 핸들러 설정
trap cleanup SIGINT SIGTERM

# Mock MCP 서버 시작 (개발용)
if [[ "${ENABLE_MOCK_MCP:-true}" == "true" ]]; then
    echo "🔧 Starting mock MCP servers..."
    python scripts/mock_mcp_servers.py &
    echo $! > .dev-pids/mock-mcp.pid
    sleep 2
fi

# Fluentbit MCP 서버 시작
echo "📊 Starting Fluentbit MCP server..."
cd mcp_wrappers/fluentbit_mcp
uv run python src/server.py &
echo $! > ../../.dev-pids/fluentbit-mcp.pid
cd ../..
sleep 2

# Kubernetes MCP 서버는 stdio 모드로 실행되므로 개발 환경에서는 별도 시작 불필요
echo "☸️  Kubernetes MCP server configured for stdio mode (on-demand)"
echo "   Configuration: Node.js + kubernetes-mcp-server"
echo "   Mode: stdio (starts with each agent request)"
sleep 1

# Kubescape MCP 서버 시작
echo "🔒 Starting Kubescape MCP server..."
cd mcp_wrappers/kubescape_mcp
uv run python src/server.py &
echo $! > ../../.dev-pids/kubescape-mcp.pid
cd ../..
sleep 2

# API 서버 시작
echo "🌐 Starting API server..."
cd interfaces/api
uv run uvicorn main:app --reload --port 8080 --host 0.0.0.0 &
echo $! > ../../.dev-pids/api-server.pid
cd ../..

# 메트릭 서버 시작
echo "📈 Starting metrics server..."
uv run python -m shared.metrics_server --port 8000 &
echo $! > .dev-pids/metrics-server.pid

echo ""
echo "✅ Development environment started!"
echo ""
echo "🎯 Available Services:"
echo "  📱 API Server:     http://localhost:8080"
echo "  📊 API Docs:       http://localhost:8080/docs"
echo "  📈 Metrics:        http://localhost:8000/metrics"
echo "  🏥 Health Check:   http://localhost:8080/health"
echo ""
echo "🔧 MCP Servers:"
echo "  📡 kom MCP:        stdio mode (./third-party/kom/kom)"
echo "  ☸️  K8s MCP:        stdio mode (Node.js + kubernetes-mcp-server)"
echo "  📊 Prometheus:     http://localhost:9090 (external)"
echo "  📋 Fluentbit:      localhost:50052 (development mock)"
echo "  🔒 Kubescape:      localhost:50054 (development mock)"
echo ""
echo "💻 CLI Usage:"
echo "  uv run k8s-ops chat                 # Interactive mode"
echo "  uv run k8s-ops analyze --help       # CLI help"
echo ""
echo "Press Ctrl+C to stop all servers"

# 서버들이 실행될 때까지 대기
wait
EOF

    chmod +x scripts/dev-server.sh

    # 테스트 실행 스크립트
    cat > scripts/test-quick.sh << 'EOF'
#!/bin/bash
# 빠른 테스트 실행 스크립트

set -e

echo "🧪 Running Quick Test Suite"
echo "==========================="

# 환경 변수 설정
export PYTHONPATH=$(pwd)
export ENV=test
export LOG_LEVEL=WARNING

# 코드 품질 검사
echo "🔍 Code quality checks..."
uv run ruff check . --fix
uv run black .
echo "✅ Code formatting completed"

# 빠른 단위 테스트
echo "⚡ Running unit tests..."
uv run pytest agents/*/tests/ -v --tb=short
echo "✅ Unit tests passed"

echo "🎉 Quick tests completed successfully!"
EOF

    chmod +x scripts/test-quick.sh

    # 환경 검증 스크립트
    cat > scripts/verify-env.sh << 'EOF'
#!/bin/bash
# 개발 환경 검증 스크립트

set -e

echo "🔍 Verifying Development Environment"
echo "==================================="

# Python 환경 확인
echo "🐍 Python Environment:"
python3 --version
uv --version

# 의존성 확인
echo ""
echo "📦 Dependencies:"
uv run python -c "import sys; print(f'Python: {sys.version}')"
uv run python -c "import asyncio; print('✅ asyncio available')"
uv run python -c "import aiohttp; print('✅ aiohttp available')"
uv run python -c "import rich; print('✅ rich available')"
uv run python -c "import typer; print('✅ typer available')"

# 클러스터 연결 확인
echo ""
echo "☸️  Kubernetes Connection:"
if kubectl cluster-info &>/dev/null; then
    echo "✅ kubectl connection successful"
    kubectl version --client --short
else
    echo "⚠️  kubectl connection failed or cluster not available"
fi

# MCP 서버 바이너리 확인 (stdio 모드)
echo ""
echo "🔧 MCP Server Binaries:"
check_binary() {
    local path=$1
    local name=$2
    if [[ -x "$path" ]]; then
        echo "✅ $name ($path) - Available"
    else
        echo "❌ $name ($path) - Not found or not executable"
    fi
}

check_binary "./third-party/kom/kom" "kom MCP binary"
if [[ -n "${NODE_PATH:-}" && -f "${KUBERNETES_MCP_PATH:-}" ]]; then
    echo "✅ kubernetes-mcp-server (Node.js + ${KUBERNETES_MCP_PATH}) - Available"
else
    echo "❌ kubernetes-mcp-server - Configuration missing"
fi

# 개발용 Mock MCP 서버 포트 확인
echo ""
echo "🔧 Development Mock MCP Servers:"
check_port() {
    local port=$1
    local name=$2
    if command -v nc >/dev/null 2>&1 && nc -z localhost $port 2>/dev/null; then
        echo "✅ $name (localhost:$port) - Connected"
    else
        echo "❌ $name (localhost:$port) - Not available (start with ./scripts/dev-server.sh)"
    fi
}

check_port 50052 "Fluentbit Mock MCP"
check_port 50054 "Kubescape Mock MCP"

# 환경 변수 확인
echo ""
echo "🔧 Environment Variables:"
if [[ -f .env ]]; then
    echo "✅ .env file exists"
    echo "   LLM_PROVIDER: ${LLM_PROVIDER:-not set}"
    echo "   LOG_LEVEL: ${LOG_LEVEL:-not set}"
    echo "   ENV: ${ENV:-not set}"
else
    echo "❌ .env file not found"
fi

echo ""
echo "🎯 Environment verification completed!"
EOF

    chmod +x scripts/verify-env.sh

    log_success "Development scripts created"
}

# Kubernetes 클러스터 접근 확인
check_k8s_access() {
    log_info "Checking Kubernetes cluster access..."
    
    if kubectl cluster-info &>/dev/null; then
        cluster_info=$(kubectl cluster-info | head -1)
        log_success "Kubernetes cluster accessible: $cluster_info"
        
        # 기본 네임스페이스 확인
        if kubectl get namespaces &>/dev/null; then
            log_success "Cluster permissions verified"
        else
            log_warning "Limited cluster permissions detected"
        fi
    else
        log_warning "Kubernetes cluster not accessible"
        log_info "Please configure kubectl to access your cluster"
        log_info "For local development, consider using:"
        log_info "  - minikube: https://minikube.sigs.k8s.io/"
        log_info "  - kind: https://kind.sigs.k8s.io/"
        log_info "  - Docker Desktop Kubernetes"
    fi
}

# Git 설정 확인
setup_git_config() {
    log_info "Configuring Git settings..."
    
    # .gitignore 업데이트
    if [[ ! -f .gitignore ]]; then
        cat > .gitignore << 'EOF'
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Virtual environments
.env
.venv
env/
venv/
ENV/
env.bak/
venv.bak/

# Development
.dev-pids/
*.log
.pytest_cache/
.coverage
htmlcov/
.tox/
.mypy_cache/
.dmypy.json
dmypy.json

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
.DS_Store?
._*
.Spotlight-V100
.Trashes
ehthumbs.db
Thumbs.db

# K8s Ops specific
k8s_ops_dev.db
mock_data/
temp/
EOF
        log_success ".gitignore created"
    fi
    
    # Git hooks 설정
    if [[ -d .git ]]; then
        log_info "Setting up Git hooks..."
        
        # pre-commit hook
        cat > .git/hooks/pre-commit << 'EOF'
#!/bin/bash
# Pre-commit hook for code quality

echo "🔍 Running pre-commit checks..."

# 스테이징된 Python 파일 확인
python_files=$(git diff --cached --name-only --diff-filter=ACM | grep '\.py$')

if [[ -n "$python_files" ]]; then
    echo "📝 Formatting Python files..."
    uv run black $python_files
    uv run ruff check $python_files --fix
    
    # 포맷팅된 파일 다시 스테이징
    git add $python_files
fi

echo "✅ Pre-commit checks completed"
EOF
        chmod +x .git/hooks/pre-commit
        log_success "Git hooks configured"
    fi
}

# VS Code 설정
setup_vscode_config() {
    log_info "Setting up VS Code configuration..."
    
    mkdir -p .vscode
    
    # 설정 파일
    cat > .vscode/settings.json << 'EOF'
{
    "python.defaultInterpreterPath": "./.venv/bin/python",
    "python.formatting.provider": "black",
    "python.linting.enabled": true,
    "python.linting.ruffEnabled": true,
    "python.linting.mypyEnabled": true,
    "python.testing.pytestEnabled": true,
    "python.testing.pytestArgs": [
        "."
    ],
    "files.exclude": {
        "**/__pycache__": true,
        "**/.pytest_cache": true,
        "**/.mypy_cache": true,
        "**/htmlcov": true
    },
    "editor.formatOnSave": true,
    "editor.codeActionsOnSave": {
        "source.organizeImports": true
    }
}
EOF

    # 권장 확장 프로그램
    cat > .vscode/extensions.json << 'EOF'
{
    "recommendations": [
        "ms-python.python",
        "ms-python.black-formatter",
        "charliermarsh.ruff",
        "ms-kubernetes-tools.vscode-kubernetes-tools",
        "ms-vscode.vscode-json",
        "redhat.vscode-yaml",
        "bradlc.vscode-tailwindcss"
    ]
}
EOF

    # 디버그 설정
    cat > .vscode/launch.json << 'EOF'
{
    "version": "0.2.0",
    "configurations": [
        {
            "name": "Debug API Server",
            "type": "python",
            "request": "launch",
            "program": "interfaces/api/main.py",
            "console": "integratedTerminal",
            "env": {
                "ENV": "development",
                "DEBUG": "true"
            }
        },
        {
            "name": "Debug CLI",
            "type": "python",
            "request": "launch",
            "module": "interfaces.cli.main",
            "args": ["chat"],
            "console": "integratedTerminal"
        },
        {
            "name": "Debug Tests",
            "type": "python",
            "request": "launch",
            "module": "pytest",
            "args": ["${workspaceFolder}/tests"],
            "console": "integratedTerminal"
        }
    ]
}
EOF

    log_success "VS Code configuration created"
}

# 최종 검증
final_verification() {
    log_info "Running final verification..."
    
    # 기본 모듈 임포트 테스트
    if uv run python -c "
import sys
sys.path.append('.')
try:
    from shared.config import settings
    print('✅ Configuration module loaded')
except ImportError as e:
    print(f'❌ Configuration module error: {e}')

try:
    from agents.master.orchestrator import MasterOrchestrator
    print('✅ Master orchestrator module loaded')
except ImportError as e:
    print(f'❌ Master orchestrator error: {e}')
" 2>/dev/null; then
        log_success "Module imports verified"
    else
        log_warning "Some modules may not be properly configured"
    fi
    
    # 디렉토리 구조 확인
    required_dirs=(
        "agents/master"
        "agents/ops_agent"
        "agents/security_agent"
        "agents/deployment_agent"
        "mcp_wrappers"
        "interfaces/cli"
        "interfaces/api"
        "shared"
        "tests"
        "scripts"
    )
    
    missing_dirs=()
    for dir in "${required_dirs[@]}"; do
        if [[ ! -d "$dir" ]]; then
            missing_dirs+=("$dir")
        fi
    done
    
    if [[ ${#missing_dirs[@]} -eq 0 ]]; then
        log_success "Project structure verified"
    else
        log_warning "Missing directories: ${missing_dirs[*]}"
    fi
}

# 메인 실행 함수
main() {
    echo ""
    echo "Starting development environment setup..."
    echo ""
    
    check_python_version
    install_uv
    check_docker
    check_kubectl
    install_dependencies
    setup_dev_tools
    create_env_file
    create_dev_scripts
    check_k8s_access
    setup_git_config
    setup_vscode_config
    final_verification
    
    echo ""
    echo "🎉 Development Environment Setup Complete!"
    echo "=========================================="
    echo ""
    echo "📋 Next Steps:"
    echo "  1. Review and update .env file with your settings"
    echo "  2. Configure your LLM provider (AWS Bedrock/OpenAI/Anthropic)"
    echo "  3. Verify Kubernetes cluster access"
    echo "  4. Run quick tests: ./scripts/test-quick.sh"
    echo "  5. Start development servers: ./scripts/dev-server.sh"
    echo "  6. Open VS Code: code ."
    echo ""
    echo "🚀 Ready to start developing!"
    echo ""
    echo "💡 Useful Commands:"
    echo "  ./scripts/verify-env.sh      # Verify environment"
    echo "  ./scripts/dev-server.sh      # Start dev servers"
    echo "  ./scripts/test-quick.sh      # Run quick tests"
    echo "  uv run k8s-ops chat          # Start CLI"
    echo ""
}

# 스크립트가 직접 실행된 경우에만 main 함수 호출
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi
```

## 3. 프로젝트 구조 및 모듈 관리

### 3.1 멀티 모듈 프로젝트 구조

```python
# pyproject.toml - 루트 프로젝트 설정
[project]
name = "k8s-intelligent-ops"
version = "1.0.0"
description = "AI-powered Kubernetes operations and management system"
authors = [
    {name = "DevOps Team", email = "devops@company.com"}
]
dependencies = [
    "asyncio-mqtt>=0.13.0",
    "aiohttp>=3.9.0",
    "pydantic>=2.5.0",
    "structlog>=23.2.0",
    "rich>=13.7.0",
    "typer>=0.9.0",
    "fastapi>=0.104.0",
    "uvicorn[standard]>=0.24.0",
    "python-multipart>=0.0.6",
    "python-jose[cryptography]>=3.3.0",
    "passlib[bcrypt]>=1.7.4",
    "kubernetes>=28.1.0",
    "prometheus-client>=0.19.0",
    "boto3>=1.34.0",
    "openai>=1.6.0",
    "anthropic>=0.8.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.4.0",
    "pytest-asyncio>=0.21.0",
    "pytest-cov>=4.1.0",
    "pytest-mock>=3.12.0",
    "black>=23.12.0",
    "ruff>=0.1.8",
    "mypy>=1.8.0",
    "pre-commit>=3.6.0",
    "httpx>=0.25.0",  # For API testing
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project.scripts]
k8s-ops = "interfaces.cli.main:app"

[tool.pytest.ini_options]
minversion = "7.0"
addopts = "-ra -q --strict-markers --strict-config"
testpaths = [
    "tests",
    "agents/*/tests",
    "mcp_wrappers/*/tests",
    "interfaces/*/tests",
]
markers = [
    "unit: Unit tests",
    "integration: Integration tests", 
    "performance: Performance tests",
    "slow: Slow running tests",
]

[tool.black]
line-length = 88
target-version = ['py311']
include = '\.pyi?$'
extend-exclude = '''
/(
  \.eggs
  | \.git
  | \.mypy_cache
  | \.pytest_cache
  | \.venv
  | build
  | dist
)/
'''

[tool.ruff]
target-version = "py311"
line-length = 88
select = [
    "E",  # pycodestyle errors
    "W",  # pycodestyle warnings
    "F",  # pyflakes
    "I",  # isort
    "B",  # flake8-bugbear
    "C4", # flake8-comprehensions
    "UP", # pyupgrade
]
ignore = [
    "E501",  # line too long, handled by black
    "B008",  # do not perform function calls in argument defaults
    "C901",  # too complex
]

[tool.mypy]
python_version = "3.11"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
disallow_incomplete_defs = true
check_untyped_defs = true
disallow_untyped_decorators = true
no_implicit_optional = true
warn_redundant_casts = true
warn_unused_ignores = true
warn_no_return = true
warn_unreachable = true
strict_equality = true

[[tool.mypy.overrides]]
module = [
    "kubernetes.*",
    "prometheus_client.*", 
    "boto3.*",
    "anthropic.*",
]
ignore_missing_imports = true
```

### 3.2 환경별 설정 관리

```python
# shared/config.py - 설정 관리 시스템
from pydantic import BaseSettings, Field
from typing import List, Optional, Literal
import os
from pathlib import Path

class Settings(BaseSettings):
    """애플리케이션 설정"""
    
    # 기본 설정
    env: Literal["development", "staging", "production", "test"] = "development"
    debug: bool = False
    log_level: str = "INFO"
    log_format: Literal["json", "text"] = "json"
    
    # LLM 설정
    llm_provider: Literal["bedrock", "openai", "anthropic"] = "bedrock"
    
    # AWS 설정
    aws_region: str = "us-east-1"
    aws_profile: Optional[str] = None
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None
    
    # OpenAI 설정
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4"
    
    # Anthropic 설정
    anthropic_api_key: Optional[str] = None
    anthropic_model: str = "claude-3-sonnet-20240229"
    
    # MCP 서버 설정
    kom_mcp_url: str = "localhost:50051"
    prometheus_url: str = "http://localhost:9090"
    fluentbit_mcp_url: str = "localhost:50052"
    kubernetes_mcp_url: str = "localhost:50053"
    kubescape_mcp_url: str = "localhost:50054"
    
    # 데이터베이스
    database_url: str = "sqlite:///./k8s_ops.db"
    
    # 서버 설정
    api_host: str = "0.0.0.0"
    api_port: int = 8080
    metrics_port: int = 8000
    health_check_port: int = 8001
    
    # 보안 설정
    secret_key: str = Field(default="change-me-in-production")
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 30
    
    # 성능 설정
    max_concurrent_queries: int = 10
    query_timeout_seconds: int = 300
    cache_ttl_seconds: int = 300
    
    # 개발 모드 설정
    enable_mock_mcp: bool = False
    enable_debug_toolbar: bool = False
    enable_profiling: bool = False
    
    class Config:
        env_file = ".env"
        env_prefix = ""
        case_sensitive = False

# 환경별 설정 클래스
class DevelopmentSettings(Settings):
    """개발 환경 설정"""
    debug: bool = True
    log_level: str = "DEBUG"
    enable_mock_mcp: bool = True
    enable_debug_toolbar: bool = True

class ProductionSettings(Settings):
    """프로덕션 환경 설정"""
    debug: bool = False
    log_level: str = "INFO"
    enable_mock_mcp: bool = False
    enable_debug_toolbar: bool = False

class TestSettings(Settings):
    """테스트 환경 설정"""
    debug: bool = False
    log_level: str = "WARNING"
    database_url: str = "sqlite:///./test.db"
    enable_mock_mcp: bool = True

def get_settings() -> Settings:
    """환경에 따른 설정 반환"""
    env = os.getenv("ENV", "development").lower()
    
    if env == "production":
        return ProductionSettings()
    elif env == "test":
        return TestSettings()
    else:
        return DevelopmentSettings()

# 전역 설정 인스턴스
settings = get_settings()
```

### 3.3 로깅 및 모니터링 설정

```python
# shared/logging.py - 구조화된 로깅 설정
import structlog
import logging
import sys
from typing import Any, Dict
from .config import settings

def setup_logging() -> None:
    """로깅 시스템 초기화"""
    
    # structlog 설정
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer() if settings.log_format == "json" 
            else structlog.dev.ConsoleRenderer(colors=True),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # 표준 라이브러리 로깅 설정
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, settings.log_level.upper()),
    )
    
    # 외부 라이브러리 로깅 레벨 조정
    logging.getLogger("kubernetes").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("boto3").setLevel(logging.WARNING)
    logging.getLogger("botocore").setLevel(logging.WARNING)

def get_logger(name: str) -> structlog.BoundLogger:
    """구조화된 로거 인스턴스 반환"""
    return structlog.get_logger(name)

# 개발용 로깅 데코레이터
def log_execution_time(logger: structlog.BoundLogger):
    """실행 시간 로깅 데코레이터"""
    def decorator(func):
        import time
        import functools
        
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                execution_time = time.time() - start_time
                logger.info(
                    "Function executed",
                    function=func.__name__,
                    execution_time=f"{execution_time:.3f}s",
                    status="success"
                )
                return result
            except Exception as e:
                execution_time = time.time() - start_time
                logger.error(
                    "Function failed",
                    function=func.__name__,
                    execution_time=f"{execution_time:.3f}s",
                    error=str(e),
                    status="error"
                )
                raise
                
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                execution_time = time.time() - start_time
                logger.info(
                    "Function executed",
                    function=func.__name__,
                    execution_time=f"{execution_time:.3f}s",
                    status="success"
                )
                return result
            except Exception as e:
                execution_time = time.time() - start_time
                logger.error(
                    "Function failed",
                    function=func.__name__,
                    execution_time=f"{execution_time:.3f}s",
                    error=str(e),
                    status="error"
                )
                raise
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    return decorator
```

## 4. 개발 도구 및 워크플로우

### 4.1 Mock MCP 서버

```python
# scripts/mock_mcp_servers.py - 개발용 Mock MCP 서버
import asyncio
import json
import random
from datetime import datetime, timedelta
from typing import Dict, Any, List
import aiohttp
from aiohttp import web
from shared.logging import get_logger

logger = get_logger(__name__)

class MockMCPServer:
    """개발용 Mock MCP 서버"""
    
    def __init__(self, port: int, server_name: str):
        self.port = port
        self.server_name = server_name
        self.app = web.Application()
        self.setup_routes()
    
    def setup_routes(self):
        """라우트 설정"""
        self.app.router.add_post('/mcp/call', self.handle_mcp_call)
        self.app.router.add_get('/health', self.health_check)
    
    async def handle_mcp_call(self, request: web.Request) -> web.Response:
        """MCP 도구 호출 처리"""
        try:
            data = await request.json()
            tool_name = data.get('tool')
            params = data.get('params', {})
            
            # 도구별 Mock 응답 생성
            response = await self.generate_mock_response(tool_name, params)
            
            logger.info(
                "Mock MCP call",
                server=self.server_name,
                tool=tool_name,
                params=params
            )
            
            return web.json_response(response)
            
        except Exception as e:
            logger.error(
                "Mock MCP call failed",
                server=self.server_name,
                error=str(e)
            )
            return web.json_response(
                {"status": "error", "error": str(e)},
                status=500
            )
    
    async def generate_mock_response(self, tool_name: str, params: Dict) -> Dict[str, Any]:
        """도구별 Mock 응답 생성"""
        
        # 의도적 지연 (실제 MCP 서버 시뮬레이션)
        await asyncio.sleep(random.uniform(0.1, 0.5))
        
        if tool_name == "list_pods":
            return {
                "status": "success",
                "data": {
                    "pods": [
                        {
                            "name": f"app-{i}",
                            "namespace": params.get("namespace", "default"),
                            "status": random.choice(["Running", "Pending", "Failed"]),
                            "cpu_usage_percent": random.randint(10, 90),
                            "memory_usage_percent": random.randint(20, 85),
                            "restart_count": random.randint(0, 5)
                        }
                        for i in range(random.randint(3, 10))
                    ]
                }
            }
        
        elif tool_name == "get_metrics":
            return {
                "status": "success",
                "data": {
                    "result": [
                        {
                            "metric": {"pod": f"app-{i}"},
                            "values": [
                                [int(datetime.now().timestamp()), str(random.uniform(0.1, 0.9))]
                            ]
                        }
                        for i in range(5)
                    ]
                }
            }
        
        elif tool_name == "scan_image":
            return {
                "status": "success",
                "data": {
                    "vulnerabilities": {
                        "critical": random.randint(0, 3),
                        "high": random.randint(0, 8),
                        "medium": random.randint(2, 15),
                        "low": random.randint(5, 25)
                    },
                    "scan_time": datetime.now().isoformat()
                }
            }
        
        else:
            # 기본 응답
            return {
                "status": "success",
                "data": {
                    "message": f"Mock response for {tool_name}",
                    "params": params,
                    "timestamp": datetime.now().isoformat()
                }
            }
    
    async def health_check(self, request: web.Request) -> web.Response:
        """헬스체크 엔드포인트"""
        return web.json_response({
            "status": "healthy",
            "server": self.server_name,
            "timestamp": datetime.now().isoformat()
        })
    
    async def start_server(self):
        """서버 시작"""
        runner = web.AppRunner(self.app)
        await runner.setup()
        
        site = web.TCPSite(runner, 'localhost', self.port)
        await site.start()
        
        logger.info(
            "Mock MCP server started",
            server=self.server_name,
            port=self.port,
            url=f"http://localhost:{self.port}"
        )

async def run_mock_servers():
    """모든 Mock MCP 서버 실행"""
    servers = [
        MockMCPServer(50051, "KOM SDK"),
        MockMCPServer(50052, "Fluentbit"),
        MockMCPServer(50053, "Kubernetes MCP"),
        MockMCPServer(50054, "Kubescape"),
    ]
    
    # 모든 서버 시작
    await asyncio.gather(*[server.start_server() for server in servers])
    
    logger.info("All mock MCP servers started")
    
    # 서버 실행 유지
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("Shutting down mock MCP servers")

if __name__ == "__main__":
    from shared.logging import setup_logging
    setup_logging()
    asyncio.run(run_mock_servers())
```

### 4.2 개발 환경 검증 도구

```python
# scripts/verify_setup.py - 개발 환경 종합 검증
import asyncio
import sys
import importlib
import subprocess
from pathlib import Path
from typing import List, Tuple, Dict, Any
from shared.logging import get_logger, setup_logging

setup_logging()
logger = get_logger(__name__)

class EnvironmentVerifier:
    """개발 환경 검증 도구"""
    
    def __init__(self):
        self.checks_passed = 0
        self.checks_failed = 0
        self.warnings = 0
    
    async def run_all_checks(self) -> bool:
        """모든 검증 실행"""
        logger.info("Starting comprehensive environment verification")
        
        checks = [
            ("Python Environment", self.check_python_environment),
            ("Dependencies", self.check_dependencies),
            ("Project Structure", self.check_project_structure),
            ("Configuration", self.check_configuration),
            ("MCP Connectivity", self.check_mcp_connectivity),
            ("Kubernetes Access", self.check_kubernetes_access),
            ("Development Tools", self.check_dev_tools),
        ]
        
        for check_name, check_func in checks:
            logger.info(f"Running {check_name} check...")
            try:
                await check_func()
                logger.info(f"✅ {check_name} - PASSED")
                self.checks_passed += 1
            except Exception as e:
                logger.error(f"❌ {check_name} - FAILED: {str(e)}")
                self.checks_failed += 1
        
        # 결과 요약
        total_checks = self.checks_passed + self.checks_failed
        success_rate = (self.checks_passed / total_checks) * 100 if total_checks > 0 else 0
        
        logger.info(
            "Environment verification completed",
            passed=self.checks_passed,
            failed=self.checks_failed,
            warnings=self.warnings,
            success_rate=f"{success_rate:.1f}%"
        )
        
        return self.checks_failed == 0
    
    async def check_python_environment(self):
        """Python 환경 검증"""
        # Python 버전 확인
        if sys.version_info < (3, 11):
            raise Exception(f"Python 3.11+ required, found {sys.version}")
        
        # 가상환경 확인
        if not hasattr(sys, 'real_prefix') and not (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
            self.warnings += 1
            logger.warning("Not running in virtual environment")
        
        # uv 확인
        try:
            result = subprocess.run(['uv', '--version'], capture_output=True, text=True)
            if result.returncode != 0:
                raise Exception("uv package manager not found")
        except FileNotFoundError:
            raise Exception("uv package manager not installed")
    
    async def check_dependencies(self):
        """의존성 패키지 검증"""
        required_packages = [
            "aiohttp", "asyncio", "structlog", "rich", "typer", 
            "fastapi", "uvicorn", "pydantic", "kubernetes", "boto3"
        ]
        
        missing_packages = []
        for package in required_packages:
            try:
                importlib.import_module(package)
            except ImportError:
                missing_packages.append(package)
        
        if missing_packages:
            raise Exception(f"Missing packages: {', '.join(missing_packages)}")
    
    async def check_project_structure(self):
        """프로젝트 구조 검증"""
        required_dirs = [
            "agents/master",
            "agents/ops_agent", 
            "agents/security_agent",
            "agents/deployment_agent",
            "mcp_wrappers",
            "interfaces/cli",
            "interfaces/api",
            "shared",
            "tests",
            "scripts"
        ]
        
        missing_dirs = []
        for dir_path in required_dirs:
            if not Path(dir_path).exists():
                missing_dirs.append(dir_path)
        
        if missing_dirs:
            raise Exception(f"Missing directories: {', '.join(missing_dirs)}")
        
        # 핵심 파일 확인
        required_files = [
            "pyproject.toml",
            ".env",
            "shared/config.py",
            "shared/logging.py"
        ]
        
        missing_files = []
        for file_path in required_files:
            if not Path(file_path).exists():
                missing_files.append(file_path)
        
        if missing_files:
            raise Exception(f"Missing files: {', '.join(missing_files)}")
    
    async def check_configuration(self):
        """설정 검증"""
        try:
            from shared.config import settings
            
            # 필수 설정 확인
            if not settings.secret_key or settings.secret_key == "change-me-in-production":
                if settings.env == "production":
                    raise Exception("Production secret key not configured")
                else:
                    self.warnings += 1
                    logger.warning("Using default secret key in development")
            
            # LLM 프로바이더 설정 확인
            if settings.llm_provider == "openai" and not settings.openai_api_key:
                raise Exception("OpenAI API key not configured")
            elif settings.llm_provider == "anthropic" and not settings.anthropic_api_key:
                raise Exception("Anthropic API key not configured")
                
        except ImportError:
            raise Exception("Configuration module not properly set up")
    
    async def check_mcp_connectivity(self):
        """MCP 서버 바이너리 및 설정 확인"""
        import socket
        from pathlib import Path
        
        # stdio 모드 MCP 서버 바이너리 확인
        kom_binary = Path("./third-party/kom/kom")
        if not kom_binary.exists() or not kom_binary.is_file():
            raise Exception("kom MCP binary not found - run setup script first")
        
        if not kom_binary.stat().st_mode & 0o111:
            raise Exception("kom MCP binary not executable")
        
        # kubernetes-mcp-server 설정 확인
        k8s_mcp_path = Path("./third-party/mcp-server-kubernetes/dist/index.js")
        if not k8s_mcp_path.exists():
            self.warnings += 1
            logger.warning("kubernetes-mcp-server not found - some K8s operations may fail")
        
        # 개발용 Mock MCP 서버 포트 확인 (선택적)
        mock_servers = [
            ("Fluentbit Mock MCP", "localhost", 50052),
            ("Kubescape Mock MCP", "localhost", 50054),
        ]
        
        for name, host, port in mock_servers:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            result = sock.connect_ex((host, port))
            sock.close()
            
            if result != 0:
                self.warnings += 1
                logger.warning(f"Mock {name} not available - start dev servers if needed")
    
    async def check_kubernetes_access(self):
        """Kubernetes 클러스터 접근 확인"""
        try:
            result = subprocess.run(
                ['kubectl', 'cluster-info'], 
                capture_output=True, 
                text=True,
                timeout=10
            )
            if result.returncode != 0:
                self.warnings += 1
                logger.warning("Kubernetes cluster not accessible")
        except (FileNotFoundError, subprocess.TimeoutExpired):
            self.warnings += 1
            logger.warning("kubectl not available or cluster not accessible")
    
    async def check_dev_tools(self):
        """개발 도구 확인"""
        dev_tools = [
            ("docker", "Docker"),
            ("git", "Git"),
            ("pre-commit", "Pre-commit hooks")
        ]
        
        missing_tools = []
        for tool, name in dev_tools:
            try:
                result = subprocess.run([tool, '--version'], capture_output=True)
                if result.returncode != 0:
                    missing_tools.append(name)
            except FileNotFoundError:
                missing_tools.append(name)
        
        if missing_tools:
            self.warnings += 1
            logger.warning(f"Development tools not available: {', '.join(missing_tools)}")

async def main():
    """메인 검증 실행"""
    verifier = EnvironmentVerifier()
    success = await verifier.run_all_checks()
    
    if success:
        logger.info("🎉 Environment verification completed successfully!")
        return 0
    else:
        logger.error("❌ Environment verification failed")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
```

---

## 다음 단계

환경 설정을 완료했다면, 다음으로 테스트 전략을 살펴보세요.

**[테스트 전략 →](02-testing-strategy.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: 개발자, DevOps 엔지니어, 시스템 관리자
- **필수 배경 지식**: Python 개발, Docker, Kubernetes 기초
- **예상 읽기 시간**: 15분