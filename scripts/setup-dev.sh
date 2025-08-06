#!/bin/bash

# K8s 지능형 운영 시스템 개발 환경 자동 설정 스크립트
# Author: K8s Intelligent Ops Team
# Version: 1.0.0

set -e  # 에러 발생 시 스크립트 중단

# 색상 코드 정의
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# 로그 함수들
log_info() {
    echo -e "${CYAN}ℹ️  $1${NC}"
}

log_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

log_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

log_error() {
    echo -e "${RED}❌ $1${NC}"
}

log_header() {
    echo -e "${BLUE}🚀 $1${NC}"
}

# 시작 메시지
log_header "K8s 지능형 운영 시스템 - 개발 환경 자동 설정"
echo "이 스크립트는 K8s 운영 어시스턴트 개발에 필요한 모든 도구를 설정합니다."
echo ""

# 1. 시스템 요구사항 확인
log_info "시스템 요구사항 확인 중..."

# Python 버전 확인
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
    PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d'.' -f1)
    PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d'.' -f2)
    
    if [[ $PYTHON_MAJOR -eq 3 && $PYTHON_MINOR -ge 11 ]]; then
        log_success "Python $PYTHON_VERSION 확인됨"
    else
        log_error "Python 3.11+ 필요 (현재: $PYTHON_VERSION)"
        exit 1
    fi
else
    log_error "Python 3.11+ 설치 필요"
    exit 1
fi

# Git 확인
if command -v git &> /dev/null; then
    GIT_VERSION=$(git --version | cut -d' ' -f3)
    log_success "Git $GIT_VERSION 확인됨"
else
    log_error "Git 설치 필요"
    exit 1
fi

# 2. 가상환경 설정
log_info "Python 가상환경 설정 중..."

if [ ! -d ".venv" ]; then
    python3 -m venv .venv
    log_success "가상환경 '.venv' 생성됨"
else
    log_warning "가상환경 '.venv'가 이미 존재함"
fi

# 가상환경 활성화
source .venv/bin/activate
log_success "가상환경 활성화됨"

# 3. uv 패키지 매니저 설치
log_info "uv 패키지 매니저 설치 중..."

if command -v uv &> /dev/null; then
    UV_VERSION=$(uv --version | cut -d' ' -f2)
    log_success "uv $UV_VERSION 이미 설치됨"
else
    curl -LsSf https://astral.sh/uv/install.sh | sh
    source ~/.cargo/env  # uv PATH 추가
    log_success "uv 패키지 매니저 설치 완료"
fi

# 4. 의존성 패키지 설치
log_info "프로젝트 의존성 설치 중..."

# 기본 의존성 설치
uv sync
log_success "기본 의존성 설치 완료"

# 개발 도구 설치 (dev 그룹)
uv sync --group dev
log_success "개발 도구 설치 완료"

# 5. Docker 확인 (K8s 개발에 필요)
log_info "Docker 설정 확인 중..."

if command -v docker &> /dev/null; then
    if docker info &> /dev/null; then
        DOCKER_VERSION=$(docker --version | cut -d' ' -f3 | sed 's/,//')
        log_success "Docker $DOCKER_VERSION 실행 중"
    else
        log_warning "Docker가 설치되어 있지만 실행되지 않음. 시작해주세요."
    fi
else
    log_warning "Docker 미설치 - K8s 로컬 클러스터 실행에 필요할 수 있음"
fi

# 6. kubectl 확인
log_info "kubectl 설정 확인 중..."

if command -v kubectl &> /dev/null; then
    KUBECTL_VERSION=$(kubectl version --client --short 2>/dev/null | cut -d' ' -f3)
    log_success "kubectl $KUBECTL_VERSION 확인됨"
    
    # K8s 클러스터 연결 테스트
    if kubectl cluster-info &> /dev/null; then
        log_success "Kubernetes 클러스터 연결됨"
    else
        log_warning "Kubernetes 클러스터에 연결할 수 없음 (로컬 개발용으로는 문제없음)"
    fi
else
    log_warning "kubectl 미설치 - K8s 클러스터 접근에 필요"
    
    # macOS에서 kubectl 설치 안내
    if [[ "$OSTYPE" == "darwin"* ]]; then
        log_info "macOS에서 kubectl 설치: brew install kubectl"
    fi
fi

# 7. 로컬 K8s 클러스터 도구 확인
log_info "로컬 K8s 클러스터 도구 확인 중..."

# kind 확인
if command -v kind &> /dev/null; then
    KIND_VERSION=$(kind version | head -1 | cut -d' ' -f2)
    log_success "kind $KIND_VERSION 확인됨"
else
    log_warning "kind 미설치 - 로컬 K8s 클러스터용"
    if [[ "$OSTYPE" == "darwin"* ]]; then
        log_info "macOS에서 kind 설치: brew install kind"
    fi
fi

# minikube 확인
if command -v minikube &> /dev/null; then
    MINIKUBE_VERSION=$(minikube version --short)
    log_success "minikube $MINIKUBE_VERSION 확인됨"
else
    log_warning "minikube 미설치 - 로컬 K8s 클러스터용"
fi

# 8. IDE 설정 파일 생성
log_info "IDE 설정 파일 생성 중..."

# VSCode 설정 디렉토리 생성
if [ ! -d ".vscode" ]; then
    mkdir -p .vscode
fi

# VSCode 설정 파일 생성
cat > .vscode/settings.json << 'EOF'
{
    "python.defaultInterpreterPath": "./.venv/bin/python",
    "python.terminal.activateEnvironment": true,
    "python.linting.enabled": true,
    "python.linting.ruffEnabled": true,
    "python.linting.mypyEnabled": true,
    "python.formatting.provider": "black",
    "python.sortImports.provider": "ruff",
    "editor.formatOnSave": true,
    "editor.codeActionsOnSave": {
        "source.organizeImports": true
    },
    "files.exclude": {
        "**/__pycache__": true,
        "**/*.pyc": true,
        ".pytest_cache": true,
        ".mypy_cache": true,
        ".ruff_cache": true
    }
}
EOF

# VSCode 확장 추천 파일 생성
cat > .vscode/extensions.json << 'EOF'
{
    "recommendations": [
        "ms-python.python",
        "ms-python.black-formatter",
        "charliermarsh.ruff",
        "ms-python.mypy-type-checker",
        "ms-vscode.vscode-json",
        "redhat.vscode-yaml",
        "ms-kubernetes-tools.vscode-kubernetes-tools",
        "ms-vscode.vscode-docker"
    ]
}
EOF

log_success "VSCode 설정 파일 생성 완료"

# 9. pre-commit 훅 설치
log_info "pre-commit 훅 설치 중..."

if [ -f ".pre-commit-config.yaml" ]; then
    uv run pre-commit install
    log_success "pre-commit 훅 설치 완료"
else
    log_warning ".pre-commit-config.yaml 파일이 없음"
fi

# 10. 환경 변수 설정 파일 생성
log_info "환경 설정 파일 생성 중..."

if [ ! -f ".env.development" ]; then
    cat > .env.development << 'EOF'
# K8s Intelligent Operations - Development Environment

# API 서버 설정
API_HOST=127.0.0.1
API_PORT=8080
API_RELOAD=true

# 로그 레벨
LOG_LEVEL=DEBUG

# MCP 서버 설정
MCP_KUBERNETES_URL=http://localhost:8081
MCP_KUBESCAPE_URL=http://localhost:8082
MCP_KOM_URL=http://localhost:8083

# 개발 모드
DEV_MODE=true
DEBUG_MODE=true

# Kubernetes 설정
KUBECONFIG=~/.kube/config
KUBE_NAMESPACE=default

# 성능 설정
MAX_WORKERS=4
TIMEOUT_SECONDS=300
EOF
    log_success "환경 설정 파일 '.env.development' 생성됨"
else
    log_warning "환경 설정 파일이 이미 존재함"
fi

# 11. 기본 테스트 실행
log_info "기본 테스트 실행 중..."

# 단순한 import 테스트
uv run python -c "
try:
    import fastapi
    import rich
    import typer
    import pydantic
    print('✅ 모든 필수 패키지 import 성공')
except ImportError as e:
    print(f'❌ Import 실패: {e}')
    exit(1)
"

# CLI 도움말 테스트
if uv run k8s-ops --help &> /dev/null; then
    log_success "CLI 명령어 테스트 통과"
else
    log_warning "CLI 명령어 테스트 실패 - 추후 디버깅 필요"
fi

# 12. 완료 메시지 및 다음 단계 안내
echo ""
log_header "🎉 개발 환경 설정 완료!"
echo ""
echo "다음 명령어로 시스템을 테스트할 수 있습니다:"
echo ""
echo -e "${CYAN}# 가상환경 활성화${NC}"
echo "source .venv/bin/activate"
echo ""
echo -e "${CYAN}# CLI 대화형 모드 시작${NC}"
echo "uv run k8s-ops chat"
echo ""
echo -e "${CYAN}# API 서버 시작${NC}"
echo "uv run k8s-ops-api"
echo ""
echo -e "${CYAN}# 시스템 검증${NC}"
echo "uv run k8s-ops validate"
echo ""
echo -e "${CYAN}# 데모 모드 (학습용)${NC}"
echo "uv run k8s-ops demo"
echo ""
echo -e "${CYAN}# 단위 테스트 실행${NC}"
echo "uv run pytest"
echo ""
echo "API 서버를 시작한 후 브라우저에서 다음 주소를 방문하세요:"
echo "• http://localhost:8080 - 메인 페이지"
echo "• http://localhost:8080/docs - Swagger UI API 문서"
echo "• http://localhost:8080/redoc - ReDoc API 문서"
echo ""
echo "문제가 발생하면 다음 명령어로 디버그 정보를 확인하세요:"
echo "uv run k8s-ops debug --verbose"
echo ""
echo -e "${GREEN}개발 환경 설정이 완료되었습니다. 즐거운 개발 되세요! 🚀${NC}"