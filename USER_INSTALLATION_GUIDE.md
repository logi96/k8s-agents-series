# K8s Intelligent Operations System - 사용자 설치 가이드

## 📋 개요

K8s Intelligent Operations System은 AI 기반 Kubernetes 클러스터 자동화 도구입니다. 자연어 인터페이스를 통해 클러스터 운영, 성능 분석, 보안 스캔, 배포 관리를 수행할 수 있습니다.

## 🔧 시스템 요구사항

### 필수 요구사항
- **Python**: 3.11 이상
- **운영체제**: macOS, Linux, Windows
- **메모리**: 최소 4GB RAM 권장
- **디스크**: 1GB 이상 여유 공간

### 선택 요구사항 (고급 기능용)
- **Docker Desktop**: K8s 클러스터 관리용
- **Kubernetes**: 1.28 이상 (클러스터 연동용)
- **uv**: 고속 Python 패키지 관리자 (개발자용)

## 🚀 빠른 설치 (추천)

### 1. pip를 사용한 설치

```bash
# 최신 버전 설치
pip install k8s-intelligent-ops

# 설치 확인
k8s-ops --help
k8s-ops-api --help
```

### 2. uv를 사용한 설치 (고속)

```bash
# uv 설치 (아직 없는 경우)
curl -LsSf https://astral.sh/uv/install.sh | sh

# 패키지 설치
uv add k8s-intelligent-ops

# 설치 확인
uv run k8s-ops --help
uv run k8s-ops-api --help
```

## 📦 고급 설치 옵션

### 개발 환경 설치

개발자이거나 최신 기능을 사용하려면:

```bash
# 소스에서 설치
git clone https://github.com/your-repo/k8s-agents-series.git
cd k8s-agents-series

# uv로 개발 환경 구성
uv sync
uv run k8s-ops --help
```

### 가상환경 설치

독립적인 환경에서 사용하려면:

```bash
# 가상환경 생성
python -m venv k8s-ops-env
source k8s-ops-env/bin/activate  # Linux/macOS
# k8s-ops-env\Scripts\activate  # Windows

# 패키지 설치
pip install k8s-intelligent-ops
```

## 🎯 기본 사용법

### CLI 모드

```bash
# 대화형 채팅 모드 시작
k8s-ops chat

# 클러스터 분석
k8s-ops analyze

# 성능 최적화
k8s-ops optimize cluster

# 보안 스캔
k8s-ops scan

# 문제 해결
k8s-ops troubleshoot
```

### API 서버 모드

```bash
# API 서버 시작 (기본: http://127.0.0.1:8080)
k8s-ops-api

# 사용자 정의 설정으로 시작
k8s-ops-api --host 0.0.0.0 --port 9000 --reload
```

### 주요 엔드포인트

- **건강 상태**: `GET /health`
- **API 정보**: `GET /api/info`
- **루트**: `GET /`

## 🔧 환경 설정

### Kubernetes 클러스터 연동

```bash
# kubeconfig 설정 확인
kubectl cluster-info

# K8s 클러스터 상태 확인
k8s-ops analyze cluster
```

### 환경 변수 설정

`.env` 파일을 생성하여 설정을 관리할 수 있습니다:

```env
# API 서버 설정
K8S_OPS_HOST=127.0.0.1
K8S_OPS_PORT=8080

# 클러스터 설정
KUBECONFIG=/path/to/your/kubeconfig

# 로깅 레벨
LOG_LEVEL=INFO
```

## 🧪 설치 확인

### 1. CLI 기능 테스트

```bash
# 도움말 확인
k8s-ops --help

# 버전 확인
k8s-ops chat --help

# 간단한 분석 실행
k8s-ops analyze --help
```

### 2. API 서버 테스트

```bash
# API 서버 시작 (별도 터미널)
k8s-ops-api &

# API 응답 확인
curl http://127.0.0.1:8080/health
curl http://127.0.0.1:8080/api/info
```

### 3. 종합 기능 테스트

```bash
# 대화형 모드에서 간단한 명령 테스트
k8s-ops chat
# > help
# > exit
```

## 🚨 문제 해결

### 설치 오류

**Python 버전 오류**
```bash
# Python 버전 확인
python --version

# Python 3.11+ 설치 필요
```

**의존성 충돌**
```bash
# 가상환경 사용 권장
python -m venv fresh-env
source fresh-env/bin/activate
pip install k8s-intelligent-ops
```

**권한 오류**
```bash
# 사용자 설치
pip install --user k8s-intelligent-ops

# 또는 sudo 사용 (Linux/macOS)
sudo pip install k8s-intelligent-ops
```

### 실행 오류

**명령어를 찾을 수 없음**
```bash
# PATH 확인
echo $PATH

# 재설치
pip uninstall k8s-intelligent-ops
pip install k8s-intelligent-ops
```

**포트 충돌 (API 서버)**
```bash
# 다른 포트 사용
k8s-ops-api --port 9000

# 사용 중인 포트 확인
lsof -i :8080
```

**K8s 클러스터 연결 오류**
```bash
# kubeconfig 확인
kubectl config current-context

# 클러스터 접근 테스트
kubectl get nodes
```

## 📚 추가 리소스

### 문서
- **사용자 매뉴얼**: [docs/user-manual.md](docs/user-manual.md)
- **API 문서**: [docs/api-reference.md](docs/api-reference.md)
- **개발자 가이드**: [docs/development.md](docs/development.md)

### 지원 및 피드백
- **버그 신고**: [GitHub Issues](https://github.com/your-repo/k8s-agents-series/issues)
- **기능 요청**: [GitHub Discussions](https://github.com/your-repo/k8s-agents-series/discussions)
- **사용 후기**: Issues에 'feedback' 라벨로 등록
- **직접 연락**: k8s-ops-feedback@domain.com
- **보안 문제**: security@your-domain.com

### 📝 피드백 템플릿
```markdown
**환경**: macOS/Linux/Windows, Python 버전
**사용 케이스**: CLI/API 서버
**만족도**: ⭐⭐⭐⭐⭐ (5점 만점)
**개선 제안**: 자유롭게 작성
```

### 예제
- **기본 사용법**: [examples/basic-usage.md](examples/)
- **고급 설정**: [examples/advanced-config.md](examples/)
- **API 통합**: [examples/api-integration.md](examples/)

## 🎉 축하합니다!

K8s Intelligent Operations System이 성공적으로 설치되었습니다. 

**다음 단계:**
1. `k8s-ops chat`으로 대화형 모드 체험
2. 클러스터 분석 기능 탐색
3. API 서버로 통합 개발 시작

**팁**: 처음 사용하시는 경우 `k8s-ops chat`에서 `help`를 입력하여 사용 가능한 명령어를 확인하세요.

---

*마지막 업데이트: 2025-08-04*
*버전: 0.1.0*