# K8s 지능형 운영 시스템 - 배포 아키텍처

> **K8s 지능형 운영 시스템** - 배포 아키텍처 및 프로젝트 구조  
> 실제 환경에서의 배포 방식과 시스템 구성

## 📖 문서 네비게이션

- [시스템 개요](01-system-overview.md)
- [핵심 컴포넌트](02-core-components.md)
- [기술 스택](03-technology-stack.md)
- **[배포 아키텍처](04-deployment-architecture.md)** ← 현재 문서

---

## 4. 프로젝트 구조

### 4.1 전체 디렉토리 구조

```
k8s-intelligent-ops/
├── agents/                           # AI 에이전트 모듈들
│   ├── master/                       # 마스터 오케스트레이터
│   │   ├── src/
│   │   │   ├── orchestrator.py       # 메인 오케스트레이터 로직
│   │   │   ├── task_classifier.py    # 태스크 분류기
│   │   │   ├── result_synthesizer.py # 결과 통합기
│   │   │   └── action_planner.py     # 액션 플랜 생성기
│   │   ├── tests/
│   │   └── pyproject.toml
│   │
│   ├── ops_agent/                    # 운영 에이전트
│   │   ├── src/
│   │   │   ├── agent.py              # 메인 에이전트 클래스
│   │   │   ├── performance.py        # 성능 분석 모듈
│   │   │   ├── cost_optimizer.py     # 비용 최적화 모듈
│   │   │   ├── scaler.py             # 스케일링 권장사항
│   │   │   └── log_analyzer.py       # 로그 분석 (v2.1)
│   │   ├── tests/
│   │   └── pyproject.toml
│   │
│   ├── security_agent/               # 보안 에이전트
│   │   ├── src/
│   │   │   ├── agent.py              # 메인 보안 에이전트
│   │   │   ├── vulnerability_scanner.py # 취약점 스캐너
│   │   │   ├── compliance_checker.py # 컴플라이언스 체커
│   │   │   └── threat_detector.py    # 위협 탐지
│   │   ├── tests/
│   │   └── pyproject.toml
│   │
│   └── deployment_agent/             # 배포 에이전트
│       ├── src/
│       │   ├── agent.py              # 메인 배포 에이전트
│       │   ├── gitops_manager.py     # GitOps 워크플로우
│       │   ├── rollback_manager.py   # 롤백 관리
│       │   └── health_checker.py     # 배포 상태 검증
│       ├── tests/
│       └── pyproject.toml
│
├── mcp_wrappers/                     # MCP 서버 래퍼들
│   ├── kom_mcp/                      # kom-sdk MCP 래퍼
│   │   ├── src/
│   │   │   ├── server.py             # MCP 서버 구현
│   │   │   ├── tools/                # 제공 도구들
│   │   │   │   ├── pods.py           # Pod 관련 도구
│   │   │   │   ├── deployments.py    # 배포 관련 도구
│   │   │   │   └── scaling.py        # 스케일링 도구
│   │   │   └── client.py             # 클라이언트 래퍼
│   │   ├── tests/
│   │   └── pyproject.toml
│   │
│   ├── victoriametrics_mcp/          # VictoriaMetrics MCP 래퍼
│   │   ├── src/
│   │   │   ├── server.py
│   │   │   ├── tools/
│   │   │   │   ├── metrics.py        # 메트릭 쿼리
│   │   │   │   ├── alerts.py         # 알림 관리
│   │   │   │   └── dashboards.py     # 대시보드 생성
│   │   │   └── client.py
│   │   ├── tests/
│   │   └── pyproject.toml
│   │
│   ├── kubescape_mcp/               # Kubescape MCP 래퍼 (Phase 2)
│   │   ├── src/
│   │   │   ├── server.py
│   │   │   ├── tools/
│   │   │   │   ├── image_scan.py     # 이미지 스캔
│   │   │   │   ├── cluster_scan.py   # 클러스터 스캔
│   │   │   │   └── policy_check.py   # 정책 검증
│   │   │   └── client.py
│   │   ├── tests/
│   │   └── pyproject.toml
│   │
│   ├── fluentbit_mcp/                # Fluentbit MCP 래퍼 (v2.1)
│   │   ├── src/
│   │   │   ├── server.py
│   │   │   ├── tools/
│   │   │   │   ├── log_query.py      # 로그 쿼리
│   │   │   │   ├── error_detector.py # 에러 패턴 탐지
│   │   │   │   └── trend_analyzer.py # 트렌드 분석
│   │   │   └── client.py
│   │   ├── tests/
│   │   └── pyproject.toml
│   │
│   └── k8s_client_mcp/               # K8s Client MCP 래퍼 (v2.1)
│       ├── src/
│       │   ├── server.py
│       │   ├── tools/
│       │   │   ├── exec_command.py   # Pod 내 명령 실행
│       │   │   ├── real_time_metrics.py # AI 기반 실시간 메트릭 분석
│       │   │   └── debug_session.py  # 디버깅 세션
│       │   └── client.py
│       ├── tests/
│       └── pyproject.toml
│
├── interfaces/                       # 사용자 인터페이스
│   ├── cli/                          # CLI 인터페이스
│   │   ├── src/
│   │   │   ├── main.py               # CLI 메인 진입점
│   │   │   ├── commands/             # 명령어 구현
│   │   │   │   ├── analyze.py        # 분석 명령어
│   │   │   │   ├── optimize.py       # 최적화 명령어
│   │   │   │   ├── secure.py         # 보안 명령어
│   │   │   │   └── deploy.py         # 배포 명령어
│   │   │   ├── interactive.py        # 대화형 모드
│   │   │   └── output_formatter.py   # 출력 포맷터
│   │   ├── tests/
│   │   └── pyproject.toml
│   │
│   ├── api/                          # REST API 서버
│   │   ├── src/
│   │   │   ├── main.py               # FastAPI 애플리케이션
│   │   │   ├── routers/              # API 라우터들
│   │   │   │   ├── query.py          # 쿼리 처리 API
│   │   │   │   ├── metrics.py        # 메트릭 API
│   │   │   │   ├── health.py         # 헬스체크 API
│   │   │   │   └── auth.py           # 인증 API
│   │   │   ├── models/               # Pydantic 모델들
│   │   │   ├── middleware/           # 미들웨어
│   │   │   └── dependencies.py       # 의존성 주입
│   │   ├── tests/
│   │   └── pyproject.toml
│   │
│   └── web/                          # 웹 대시보드 (Phase 3)
│       ├── frontend/                 # React 프론트엔드
│       ├── public/
│       └── package.json
│
├── shared/                           # 공통 라이브러리
│   ├── src/
│   │   ├── logging.py                # 구조화된 로깅
│   │   ├── metrics.py                # VictoriaMetrics API
│   │   ├── config.py                 # 설정 관리
│   │   ├── auth.py                   # 인증/인가
│   │   ├── cache.py                  # 캐싱 시스템
│   │   └── exceptions.py             # 예외 정의
│   ├── tests/
│   └── pyproject.toml
│
├── deploy/                           # 배포 관련 파일
│   ├── kustomize/                    # Kustomize 배포 (기본 권장)
│   │   ├── base/
│   │   │   ├── deployment.yaml
│   │   │   ├── service.yaml
│   │   │   ├── configmap.yaml
│   │   │   ├── rbac.yaml
│   │   │   └── kustomization.yaml
│   │   └── overlays/
│   │       ├── dev/
│   │       ├── staging/
│   │       └── prod/
│   │
│   ├── helm/                         # Helm 차트 (엔터프라이즈)
│   │   ├── Chart.yaml
│   │   ├── values.yaml
│   │   ├── values-dev.yaml
│   │   ├── values-prod.yaml
│   │   └── templates/
│   │       ├── deployment.yaml
│   │       ├── service.yaml
│   │       ├── ingress.yaml
│   │       ├── configmap.yaml
│   │       └── rbac.yaml
│   │
│   ├── docker/                       # Docker 설정
│   │   ├── Dockerfile
│   │   ├── Dockerfile.dev
│   │   └── docker-compose.yml
│   │
│   └── scripts/                      # 배포 스크립트
│       ├── deploy.sh                 # 통합 배포 스크립트
│       ├── sync-manifests.sh         # Kustomize/Helm 동기화
│       └── quickstart/
│           └── quick-deploy.sh       # 5분 빠른 배포
│
├── monitoring/                       # 모니터링 구성
│   ├── victoriametrics/
│   │   ├── victoriametrics.yml
│   │   ├── alerts/
│   │   │   ├── k8s-ops.yml
│   │   │   └── deployment.yml
│   │   └── rules/
│   ├── grafana/
│   │   ├── dashboards/
│   │   │   ├── k8s-ops-overview.json
│   │   │   ├── agent-performance.json
│   │   │   └── mcp-operations.json
│   │   └── provisioning/
│   └── alertmanager/
│       └── alertmanager.yml
│
├── scripts/                          # 개발/운영 스크립트
│   ├── setup.sh                      # 개발 환경 설정
│   ├── test_all.sh                   # 전체 테스트 실행
│   ├── dev-server.sh                 # 개발 서버 시작
│   ├── build.sh                      # 빌드 스크립트
│   └── mock_mcp_servers.py           # 개발용 Mock MCP 서버
│
├── tests/                            # 통합 테스트
│   ├── integration/                  # 통합 테스트
│   ├── e2e/                         # End-to-End 테스트
│   ├── performance/                  # 성능 테스트
│   └── fixtures/                     # 테스트 데이터
│
├── docs/                            # 문서
│   ├── architecture/                # 아키텍처 문서
│   ├── agents/                      # 에이전트 문서
│   ├── mcp-integration/            # MCP 통합 문서
│   ├── scenarios/                   # 사용 시나리오
│   ├── interfaces/                  # 인터페이스 문서
│   ├── development/                 # 개발 가이드
│   ├── operations/                  # 운영 가이드
│   ├── business/                    # 비즈니스 문서
│   └── README.md                    # 문서 네비게이션
│
├── pyproject.toml                   # 루트 프로젝트 설정
├── uv.lock                          # 의존성 잠금 파일
├── .env.example                     # 환경 변수 템플릿
├── .gitignore
├── .pre-commit-config.yaml          # Pre-commit 훅 설정
└── README.md                        # 프로젝트 메인 README
```

### 4.2 모듈별 의존성 관리

#### **독립적 패키지 구조**
```yaml
각 모듈의 독립성:
  - 각 에이전트: 독립적인 pyproject.toml
  - 각 MCP 래퍼: 독립적인 의존성 관리
  - 인터페이스 모듈: UI별 분리된 의존성

공통 의존성:
  - shared 패키지: 모든 모듈에서 공통 사용
  - 버전 일관성: uv workspace를 통한 관리
```

#### **루트 pyproject.toml (Workspace 설정)**
```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "k8s-intelligent-ops"
version = "1.0.0"
description = "AI-powered Kubernetes operations system"
authors = [
    {name = "DevOps Team", email = "devops@company.com"}
]
dependencies = [
    "strands-agents-sdk>=1.0.0",
    "fastapi>=0.104.0",
    "uvicorn[standard]>=0.24.0",
    "rich>=13.0.0",
    "typer>=0.9.0",
    "structlog>=23.0.0",
    "prometheus-client>=0.19.0",  # For metric exposition format compatibility
]

[project.optional-dependencies]
dev = [
    "pytest>=7.4.0",
    "pytest-asyncio>=0.21.0",
    "pytest-cov>=4.1.0",
    "ruff>=0.1.0",
    "black>=23.0.0",
    "mypy>=1.6.0",
    "pre-commit>=3.5.0",
]

aws = [
    "boto3>=1.34.0",
    "aioboto3>=12.0.0",
]

kubernetes = [
    "kubernetes>=28.0.0",
    "kubernetes-asyncio>=28.0.0",
]

monitoring = [
    "prometheus-client>=0.19.0",  # For metric exposition format compatibility
    "structlog>=23.0.0",
    "pythonjsonlogger>=2.0.0",
]

[tool.uv.workspace]
members = [
    "agents/*",
    "mcp_wrappers/*", 
    "interfaces/*",
    "shared"
]

[tool.ruff]
target-version = "py311"
line-length = 88

[tool.black]
target-version = ['py311']
line-length = 88

[tool.mypy]
python_version = "3.11"
strict = true
ignore_missing_imports = true
```

---

## 5. 배포 아키텍처

### 5.1 배포 환경 구성

#### **개발 환경 (Development)**
```yaml
목적: 로컬 개발 및 테스트
구성:
  - Docker Compose 기반 로컬 환경
  - Mock MCP 서버 사용
  - 개발용 데이터베이스 (SQLite/Redis)
  - Hot reload 지원

리소스:
  - CPU: 2 cores
  - Memory: 4GB
  - Storage: 20GB

실행 방법:
  ./scripts/dev-server.sh
  # 또는
  docker-compose -f deploy/docker/docker-compose.yml up
```

#### **스테이징 환경 (Staging)**
```yaml
목적: 프로덕션 유사 환경에서 통합 테스트
구성:
  - Kubernetes 클러스터 (3 노드)
  - 실제 MCP 서버 통합
  - 프로덕션 데이터의 서브셋
  - CI/CD 파이프라인 통합

리소스:
  - CPU: 4 cores per node
  - Memory: 8GB per node
  - Storage: 50GB per node

배포 방법:
  kubectl apply -k deploy/kustomize/overlays/staging
```

#### **프로덕션 환경 (Production)**
```yaml
목적: 실제 서비스 운영
구성:
  - 고가용성 Kubernetes 클러스터 (5+ 노드)
  - 분산 에이전트 배포
  - 완전한 모니터링 스택
  - 자동 백업 및 복구

리소스:
  - CPU: 8 cores per node
  - Memory: 16GB per node
  - Storage: 100GB per node
  - Load Balancer: 외부 트래픽 처리

배포 방법:
  ./deploy/scripts/deploy.sh --env prod --method kustomize
```

### 5.2 쿠버네티스 리소스 구성

#### **네임스페이스 구조**
```yaml
k8s-ops-system:         # 시스템 컴포넌트
  - master-orchestrator
  - shared-services (Redis, Config)
  
k8s-ops-agents:         # 에이전트 배포
  - ops-agent
  - security-agent  
  - deployment-agent
  
k8s-ops-mcp:           # MCP 서버들
  - kom-mcp
  - victoriametrics-mcp
  - kubescape-mcp
  - fluentbit-mcp (v2.1)
  - kubernetes-mcp-server (통합)
  
k8s-ops-interfaces:    # 사용자 인터페이스
  - api-server
  - web-dashboard (Phase 3)
```

#### **배포 매니페스트 예제**

**마스터 오케스트레이터 배포**
```yaml
# deploy/kustomize/base/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: k8s-ops-master
  labels:
    app: k8s-ops
    component: master
spec:
  replicas: 2  # HA 구성
  selector:
    matchLabels:
      app: k8s-ops
      component: master
  template:
    metadata:
      labels:
        app: k8s-ops
        component: master
    spec:
      serviceAccountName: k8s-ops
      containers:
      - name: master
        image: k8s-intelligent-ops:latest
        ports:
        - name: http
          containerPort: 8080
        - name: grpc
          containerPort: 50051
        env:
        - name: ENV
          value: "production"
        - name: LOG_LEVEL
          value: "INFO"
        - name: LLM_PROVIDER
          value: "bedrock"
        - name: REDIS_URL
          value: "redis://redis:6379"
        resources:
          requests:
            memory: "512Mi"
            cpu: "500m"
          limits:
            memory: "1Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /health
            port: http
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: http
          initialDelaySeconds: 5
          periodSeconds: 5
```

#### **서비스 및 로드 밸런싱**
```yaml
# 내부 서비스 통신
apiVersion: v1
kind: Service
metadata:
  name: k8s-ops-master
spec:
  type: ClusterIP
  selector:
    app: k8s-ops
    component: master
  ports:
  - name: http
    port: 8080
    targetPort: http
  - name: grpc
    port: 50051
    targetPort: grpc

---
# 외부 접근을 위한 Ingress
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: k8s-ops-api
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
spec:
  tls:
  - hosts:
    - k8s-ops.company.com
    secretName: k8s-ops-tls
  rules:
  - host: k8s-ops.company.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: k8s-ops-api
            port:
              number: 8080
```

### 5.3 배포 방식 비교

#### **Kustomize vs Helm vs ArgoCD**

| 특징 | Kustomize | Helm | ArgoCD |
|------|-----------|------|--------|
| **학습 곡선** | 낮음 | 중간 | 높음 |
| **배포 속도** | 빠름 (2-3분) | 중간 (5-7분) | 느림 (10-15분) |
| **버전 관리** | Git 기반 | Chart 버전 | Git + 자동 동기화 |
| **롤백** | 수동 | 자동 지원 | 자동 + GUI |
| **복잡성 관리** | 제한적 | 강력함 | 매우 강력함 |
| **권장 용도** | 빠른 개발/배포 | 엔터프라이즈 | GitOps/자동화 |

#### **배포 방식 선택 가이드**
```yaml
Kustomize (기본 권장):
  적용 대상:
    - 스타트업 및 중소기업
    - 빠른 반복 개발이 필요한 팀
    - 간단한 배포 요구사항
  
  장점:
    - 빠른 배포 (2-3분)
    - 간단한 설정
    - Git 기반 추적
  
  단점:
    - 제한적인 템플릿 기능
    - 복잡한 의존성 관리 어려움

Helm (엔터프라이즈):
  적용 대상:
    - 대기업 환경
    - 복잡한 배포 요구사항
    - 여러 환경 관리 필요
  
  장점:
    - 강력한 템플릿 엔진
    - 의존성 관리
    - 버전 관리 및 롤백
  
  단점:
    - 높은 복잡성
    - 보안 고려사항 (Tiller)

ArgoCD (자동화):
  적용 대상:
    - GitOps 워크플로우 선호
    - 완전 자동화 필요
    - 대규모 멀티 클러스터
  
  장점:
    - 완전 자동화
    - 시각적 관리 인터페이스
    - 멀티 클러스터 지원
  
  단점:
    - 높은 초기 설정 복잡도
    - 추가 인프라 필요
```

### 5.4 CI/CD 파이프라인

#### **GitHub Actions 워크플로우**
```yaml
# .github/workflows/deploy.yml
name: Deploy K8s Intelligent Operations

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Install uv
      run: curl -LsSf https://astral.sh/uv/install.sh | sh
    
    - name: Install dependencies
      run: uv sync
    
    - name: Run tests
      run: uv run pytest --cov=agents --cov-report=xml
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3

  build:
    needs: test
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
    
    - name: Build Docker image
      run: |
        docker build -t k8s-intelligent-ops:${{ github.sha }} .
        docker build -t k8s-intelligent-ops:latest .
    
    - name: Push to registry
      run: |
        echo ${{ secrets.DOCKER_PASSWORD }} | docker login -u ${{ secrets.DOCKER_USERNAME }} --password-stdin
        docker push k8s-intelligent-ops:${{ github.sha }}
        docker push k8s-intelligent-ops:latest

  deploy-staging:
    needs: build
    if: github.ref == 'refs/heads/develop'
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
    
    - name: Deploy to staging
      run: |
        kubectl apply -k deploy/kustomize/overlays/staging
    
  deploy-production:
    needs: build
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    environment: production
    steps:
    - uses: actions/checkout@v4
    
    - name: Deploy to production
      run: |
        ./deploy/scripts/deploy.sh --env prod --method kustomize
```

### 5.5 보안 및 네트워크 정책

#### **RBAC 권한 설정**
```yaml
# 최소 권한 원칙 적용
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: k8s-ops-minimal
rules:
# 읽기 권한
- apiGroups: [""]
  resources: ["pods", "services", "events", "nodes"]
  verbs: ["get", "list", "watch"]

- apiGroups: ["apps"]
  resources: ["deployments", "replicasets", "statefulsets"]
  verbs: ["get", "list", "watch"]

# 제한적 쓰기 권한
- apiGroups: ["apps"]
  resources: ["deployments/scale", "statefulsets/scale"]
  verbs: ["get", "patch"]

# 메트릭 접근
- apiGroups: ["metrics.k8s.io"]
  resources: ["pods", "nodes"]
  verbs: ["get", "list"]
```

#### **네트워크 정책**
```yaml
# 에이전트 간 통신 제한
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: k8s-ops-network-policy
  namespace: k8s-ops-system
spec:
  podSelector:
    matchLabels:
      app: k8s-ops
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          name: k8s-ops-system
    - namespaceSelector:
        matchLabels:
          name: k8s-ops-interfaces
    ports:
    - protocol: TCP
      port: 8080
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          name: k8s-ops-mcp
    ports:
    - protocol: TCP
      port: 50051
```

---

## 다음 단계

배포 아키텍처를 확인했다면, 이제 실제 에이전트 구현에 대해 자세히 알아보세요.

**[에이전트 구현 문서 →](../agents/01-master-orchestrator.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: DevOps 엔지니어, 시스템 운영자, 배포 관리자
- **필수 배경 지식**: Kubernetes, Docker, CI/CD, 네트워크 보안
- **예상 읽기 시간**: 25분