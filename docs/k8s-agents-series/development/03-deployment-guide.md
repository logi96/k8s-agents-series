# K8s 지능형 운영 시스템 - 배포 가이드

> **K8s 지능형 운영 시스템** - 완전 자동화된 배포 시스템  
> Docker, Kubernetes, Helm/Kustomize를 활용한 프로덕션 배포 전략

## 📖 문서 네비게이션

- [환경 설정](01-environment-setup.md)
- [테스트 전략](02-testing-strategy.md)
- **[배포 가이드](03-deployment-guide.md)** ← 현재 문서
- [디버깅 가이드](04-debugging-guide.md)

---

## 1. 배포 전략 개요

### 1.1 배포 방식 선택

```yaml
배포 방법별 특징:

🎯 Kustomize (기본 권장):
  - 빠른 배포 (5분 이내)
  - 간단한 설정
  - 환경별 오버레이
  - GitOps 친화적

⚡ Helm Charts (선택적):
  - 기업 환경 최적화
  - 복잡한 구성 관리
  - 의존성 관리
  - 버전 롤백 지원

🚀 Quick Deploy (개발용):
  - 최소한의 설정
  - 로컬 개발 환경
  - 빠른 프로토타이핑
```

### 1.2 환경별 배포 전략

```yaml
환경별 특성:

Development:
  - 단일 레플리카
  - Debug 모드 활성화
  - Mock MCP 서버 사용
  - 로컬 스토리지

Staging:
  - 프로덕션 유사 환경
  - 실제 MCP 서버
  - 통합 테스트 실행
  - 성능 모니터링

Production:
  - 고가용성 설정
  - Auto-scaling 활성화
  - 보안 강화
  - 모니터링 및 알림
```

---

## 2. Docker 구성

### 2.1 프로덕션용 멀티 스테이지 Dockerfile

```dockerfile
# Dockerfile - 프로덕션 최적화
FROM python:3.11-slim AS builder

# 메타데이터
LABEL maintainer="devops@company.com"
LABEL version="1.0.0"
LABEL description="K8s Intelligent Operations System"

# 시스템 의존성 설치
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# uv 설치
RUN pip install uv

# 작업 디렉토리 설정
WORKDIR /app

# 의존성 파일 복사
COPY pyproject.toml uv.lock ./

# 의존성 설치 (빌드 스테이지)
RUN uv sync --frozen

# 애플리케이션 코드 복사
COPY . .

# 애플리케이션 빌드
RUN uv build

# === 실행 스테이지 ===
FROM python:3.11-slim

# 시스템 의존성 (런타임)
RUN apt-get update && apt-get install -y \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# uv 설치 (런타임)
RUN pip install uv

# 작업 디렉토리
WORKDIR /app

# 빌드 스테이지에서 결과물 복사
COPY --from=builder /app /app

# 비특권 사용자 생성
RUN useradd -m -u 1000 k8sops && chown -R k8sops:k8sops /app
USER k8sops

# 환경 변수
ENV PYTHONPATH=/app
ENV PATH="/app/.venv/bin:$PATH"
ENV ENV=production
ENV LOG_LEVEL=INFO

# 포트 노출
EXPOSE 8080 50051 8000

# 헬스체크
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8080/health || exit 1

# 시작 명령
CMD ["uv", "run", "python", "-m", "interfaces.api.main"]
```

### 2.2 개발용 Dockerfile

```dockerfile
# Dockerfile.dev - 개발 환경 최적화
FROM python:3.11-slim

# 개발 도구 설치
RUN apt-get update && apt-get install -y \
    curl \
    git \
    vim \
    htop \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# uv 설치
RUN pip install uv

WORKDIR /app

# 개발 의존성 포함 설치
COPY pyproject.toml uv.lock ./
RUN uv sync --dev

# 소스 코드 마운트 포인트
VOLUME ["/app"]

# 개발 서버 포트
EXPOSE 8080 8000 50051 50052 50053 50054

# 개발 환경 변수
ENV ENV=development
ENV DEBUG=true
ENV LOG_LEVEL=DEBUG
ENV ENABLE_MOCK_MCP=true

# 개발 서버 시작
CMD ["./scripts/dev-server.sh"]
```

### 2.3 Docker Compose 개발 환경

```yaml
# docker-compose.dev.yml - 개발 환경 구성
version: '3.8'

services:
  k8s-ops:
    build:
      context: .
      dockerfile: Dockerfile.dev
    ports:
      - "8080:8080"    # API 서버
      - "8000:8000"    # 메트릭 서버
      - "50051:50051"  # KOM MCP
      - "50052:50052"  # Fluentbit MCP
      - "50053:50053"  # K8s Client MCP
      - "50054:50054"  # Kubescape MCP
    environment:
      - ENV=development
      - LOG_LEVEL=DEBUG
      - LLM_PROVIDER=bedrock
      - AWS_REGION=us-east-1
      - ENABLE_MOCK_MCP=true
    volumes:
      - .:/app
      - /var/run/docker.sock:/var/run/docker.sock
    depends_on:
      - prometheus
      - redis
    networks:
      - k8s-ops-dev
    restart: unless-stopped

  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./monitoring/prometheus/prometheus.dev.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.console.libraries=/etc/prometheus/console_libraries'
      - '--web.console.templates=/etc/prometheus/consoles'
      - '--storage.tsdb.retention.time=200h'
      - '--web.enable-lifecycle'
    networks:
      - k8s-ops-dev
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    networks:
      - k8s-ops-dev
    restart: unless-stopped

  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - grafana_data:/var/lib/grafana
      - ./monitoring/grafana/dashboards:/etc/grafana/provisioning/dashboards
      - ./monitoring/grafana/datasources:/etc/grafana/provisioning/datasources
    networks:
      - k8s-ops-dev
    restart: unless-stopped

volumes:
  prometheus_data:
  redis_data:
  grafana_data:

networks:
  k8s-ops-dev:
    driver: bridge
```

---

## 3. Kubernetes 배포

### 3.1 Quick Deploy (5분 빠른 배포)

```bash
#!/bin/bash
# deploy/quickstart/quick-deploy.sh
# 5분 빠른 배포 스크립트

echo "⚡ K8s Intelligent Operations - 5분 빠른 배포"
echo "=================================================="

# 색상 정의
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
log_warning() { echo -e "${YELLOW}[WARNING]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# 1. 필수 요구사항 확인
log_info "Checking prerequisites..."
command -v kubectl >/dev/null 2>&1 || { log_error "kubectl is required"; exit 1; }
command -v kustomize >/dev/null 2>&1 || { log_error "kustomize is required"; exit 1; }

# 2. 클러스터 연결 확인
if ! kubectl cluster-info >/dev/null 2>&1; then
    log_error "Cannot connect to Kubernetes cluster"
    exit 1
fi

log_success "Prerequisites check passed"

# 3. 간소화된 배포
log_info "Deploying with minimal configuration..."

# 최소한의 매니페스트 생성
cat > /tmp/k8s-ops-minimal.yaml << 'EOF'
apiVersion: v1
kind: Namespace
metadata:
  name: k8s-ops-quickstart
  labels:
    name: k8s-ops-quickstart
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: k8s-ops-master
  namespace: k8s-ops-quickstart
  labels:
    app: k8s-ops
    component: master
spec:
  replicas: 1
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
      containers:
      - name: master
        image: k8s-intelligent-ops:latest
        imagePullPolicy: Never  # 로컬 개발용
        ports:
        - name: http
          containerPort: 8080
        - name: grpc
          containerPort: 50051
        env:
        - name: ENV
          value: "quickstart"
        - name: LOG_LEVEL
          value: "INFO"
        - name: ENABLE_MOCK_MCP
          value: "true"
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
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
---
apiVersion: v1
kind: Service
metadata:
  name: k8s-ops-api
  namespace: k8s-ops-quickstart
  labels:
    app: k8s-ops
spec:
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
  type: ClusterIP
EOF

# 4. 배포 실행
log_info "Applying manifests..."
kubectl apply -f /tmp/k8s-ops-minimal.yaml

# 5. 배포 완료 대기
log_info "Waiting for deployment to be ready..."
kubectl wait --for=condition=available deployment/k8s-ops-master \
  -n k8s-ops-quickstart --timeout=300s

log_success "Quick deployment completed!"
echo ""
echo "🎯 Access your K8s Ops system:"
echo "   kubectl port-forward svc/k8s-ops-api 8080:8080 -n k8s-ops-quickstart"
echo "   Then visit: http://localhost:8080"
echo ""
echo "📋 Useful commands:"
echo "   kubectl get pods -n k8s-ops-quickstart"
echo "   kubectl logs -f deployment/k8s-ops-master -n k8s-ops-quickstart"
echo ""
echo "🗑️  To remove: kubectl delete namespace k8s-ops-quickstart"

# 정리
rm -f /tmp/k8s-ops-minimal.yaml
```

### 3.2 Kustomize 기반 배포 (기본 권장)

#### Base 구성

```yaml
# deploy/kustomize/base/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

metadata:
  name: k8s-ops-base

resources:
  - deployment.yaml
  - service.yaml
  - configmap.yaml
  - secret.yaml
  - rbac.yaml
  - serviceaccount.yaml

images:
  - name: k8s-intelligent-ops
    newTag: latest

commonLabels:
  app: k8s-ops
  version: v1.0

commonAnnotations:
  docs: "https://github.com/your-org/k8s-intelligent-ops"
  contact: "devops@company.com"

namespace: k8s-ops
```

#### 메인 애플리케이션 배포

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
  replicas: 1
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 0
      maxSurge: 1
  selector:
    matchLabels:
      app: k8s-ops
      component: master
  template:
    metadata:
      labels:
        app: k8s-ops
        component: master
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/port: "8000"
        prometheus.io/path: "/metrics"
    spec:
      serviceAccountName: k8s-ops
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        fsGroup: 2000
      containers:
      - name: master
        image: k8s-intelligent-ops:latest
        imagePullPolicy: Always
        ports:
        - name: http
          containerPort: 8080
          protocol: TCP
        - name: grpc
          containerPort: 50051
          protocol: TCP
        - name: metrics
          containerPort: 8000
          protocol: TCP
        env:
        - name: ENV
          value: "production"
        - name: LOG_LEVEL
          valueFrom:
            configMapKeyRef:
              name: k8s-ops-config
              key: log-level
        - name: LLM_PROVIDER
          valueFrom:
            secretKeyRef:
              name: k8s-ops-secrets
              key: llm-provider
        - name: AWS_REGION
          valueFrom:
            configMapKeyRef:
              name: k8s-ops-config
              key: aws-region
        - name: KOM_MCP_URL
          value: "kom-mcp-service:50051"
        - name: PROMETHEUS_URL
          value: "http://prometheus:9090"
        - name: FLUENTBIT_MCP_URL
          value: "fluentbit-mcp-service:50052"
        - name: KUBERNETES_MCP_URL
          value: "kubernetes-mcp-server:50053"
        - name: TRIVY_MCP_URL
          value: "kubescape-mcp-service:50054"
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
          timeoutSeconds: 5
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /ready
            port: http
          initialDelaySeconds: 5
          periodSeconds: 5
          timeoutSeconds: 3
          failureThreshold: 3
        volumeMounts:
        - name: config
          mountPath: /app/config
          readOnly: true
        - name: secrets
          mountPath: /app/secrets
          readOnly: true
      volumes:
      - name: config
        configMap:
          name: k8s-ops-config
      - name: secrets
        secret:
          secretName: k8s-ops-secrets
---
apiVersion: v1
kind: Service
metadata:
  name: k8s-ops-api
  labels:
    app: k8s-ops
    component: api
spec:
  type: ClusterIP
  selector:
    app: k8s-ops
    component: master
  ports:
  - name: http
    port: 8080
    targetPort: http
    protocol: TCP
  - name: grpc
    port: 50051
    targetPort: grpc
    protocol: TCP
  - name: metrics
    port: 8000
    targetPort: metrics
    protocol: TCP
```

#### 개발 환경 Overlay

```yaml
# deploy/kustomize/overlays/dev/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

namespace: k8s-ops-dev

resources:
  - ../../base

patchesStrategicMerge:
  - patches/deployment-dev.yaml
  - patches/resources-dev.yaml

images:
  - name: k8s-intelligent-ops
    newTag: dev-latest

replicas:
  - name: k8s-ops-master
    count: 1

configMapGenerator:
  - name: k8s-ops-config
    literals:
      - ENV=development
      - LOG_LEVEL=DEBUG
      - AWS_REGION=us-east-1
      - ENABLE_MOCK_MCP=true
      - ENABLE_DEBUG_TOOLBAR=true

secretGenerator:
  - name: k8s-ops-secrets
    literals:
      - llm-provider=bedrock
      - secret-key=dev-secret-key
```

#### 프로덕션 환경 Overlay

```yaml
# deploy/kustomize/overlays/prod/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

namespace: k8s-ops-prod

resources:
  - ../../base

patchesStrategicMerge:
  - patches/deployment-prod.yaml
  - patches/resources-prod.yaml
  - patches/hpa.yaml

images:
  - name: k8s-intelligent-ops
    newTag: v1.0.0

replicas:
  - name: k8s-ops-master
    count: 3

configMapGenerator:
  - name: k8s-ops-config
    literals:
      - ENV=production
      - LOG_LEVEL=INFO
      - AWS_REGION=us-east-1
      - ENABLE_MOCK_MCP=false
      - MAX_CONCURRENT_QUERIES=50

# 프로덕션용 HPA 추가
resources:
  - hpa.yaml
```

### 3.3 RBAC 권한 설정

```yaml
# deploy/kustomize/base/rbac.yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: k8s-ops
  labels:
    app: k8s-ops
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: k8s-ops-role
  labels:
    app: k8s-ops
rules:
# 읽기 권한 (모든 리소스)
- apiGroups: ["*"]
  resources: ["*"]
  verbs: ["get", "list", "watch"]
  
# 운영 권한 (특정 리소스)
- apiGroups: ["apps"]
  resources: ["deployments", "replicasets", "statefulsets", "daemonsets"]
  verbs: ["create", "update", "patch", "delete"]
- apiGroups: ["apps"]
  resources: ["deployments/scale", "statefulsets/scale"]
  verbs: ["update", "patch"]
  
# Auto-scaling 권한
- apiGroups: ["autoscaling"]
  resources: ["horizontalpodautoscalers", "verticalpodautoscalers"]
  verbs: ["create", "update", "patch", "delete"]
  
# 배치 작업 권한
- apiGroups: ["batch"]
  resources: ["jobs", "cronjobs"]
  verbs: ["create", "update", "patch", "delete"]
  
# 이벤트 생성 권한
- apiGroups: [""]
  resources: ["events"]
  verbs: ["create", "patch"]
  
# 보안 정책 (읽기 전용)
- apiGroups: ["policy", "networking.k8s.io"]
  resources: ["podsecuritypolicies", "networkpolicies"]
  verbs: ["get", "list", "watch"]

# 메트릭 접근 권한
- apiGroups: ["metrics.k8s.io"]
  resources: ["nodes", "pods"]
  verbs: ["get", "list"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: k8s-ops-binding
  labels:
    app: k8s-ops
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: k8s-ops-role
subjects:
- kind: ServiceAccount
  name: k8s-ops
  namespace: k8s-ops
```

---

## 4. Helm Charts 배포 (선택적)

### 4.1 Chart 구조

```yaml
# deploy/helm/Chart.yaml
apiVersion: v2
name: k8s-intelligent-ops
description: K8s Intelligent Operations System
type: application
version: 1.0.0
appVersion: "1.0.0"

keywords:
  - kubernetes
  - automation
  - ai-agents
  - operations
  - devops

home: https://github.com/your-org/k8s-intelligent-ops
sources:
  - https://github.com/your-org/k8s-intelligent-ops

maintainers:
  - name: DevOps Team
    email: devops@company.com
    url: https://company.com

dependencies:
  - name: prometheus
    version: "~25.0.0"
    repository: "https://prometheus-community.github.io/helm-charts"
    condition: monitoring.prometheus.enabled
    
  - name: grafana
    version: "~8.0.0" 
    repository: "https://grafana.github.io/helm-charts"
    condition: monitoring.grafana.enabled
    
  - name: redis
    version: "~19.0.0"
    repository: "https://charts.bitnami.com/bitnami"
    condition: redis.enabled
```

### 4.2 기본 Values

```yaml
# deploy/helm/values.yaml
# 기본 설정
replicaCount: 1
nameOverride: ""
fullnameOverride: ""

# 이미지 설정
image:
  repository: k8s-intelligent-ops
  tag: "latest"
  pullPolicy: Always

imagePullSecrets: []

# 서비스 설정
service:
  type: ClusterIP
  port: 8080
  grpcPort: 50051
  metricsPort: 8000

# Ingress 설정
ingress:
  enabled: false
  className: "nginx"
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
  hosts:
    - host: k8s-ops.local
      paths:
        - path: /
          pathType: Prefix
  tls: []

# 리소스 제한
resources:
  requests:
    memory: "512Mi"
    cpu: "500m"
  limits:
    memory: "1Gi"
    cpu: "1000m"

# Auto-scaling 설정
autoscaling:
  enabled: false
  minReplicas: 1
  maxReplicas: 10
  targetCPUUtilizationPercentage: 80
  targetMemoryUtilizationPercentage: 80

# 노드 선택 및 스케줄링
nodeSelector: {}
tolerations: []
affinity: {}

# Pod 보안 설정
podSecurityContext:
  runAsNonRoot: true
  runAsUser: 1000
  fsGroup: 2000

securityContext:
  allowPrivilegeEscalation: false
  readOnlyRootFilesystem: true
  capabilities:
    drop:
    - ALL

# 환경 설정
env:
  name: production
  logLevel: INFO
  llmProvider: bedrock
  awsRegion: us-east-1

# MCP 서버 설정
mcpServers:
  kom:
    url: "kom-mcp-service:50051"
    timeout: 30
  prometheus:
    url: "http://prometheus:9090"
  fluentbit:
    url: "fluentbit-mcp-service:50052"
  kubernetes:
    url: "kubernetes-mcp-server:50053"
  kubescape:
    url: "kubescape-mcp-service:50054"

# 모니터링 설정
monitoring:
  prometheus:
    enabled: true
    serviceMonitor:
      enabled: true
      interval: 30s
      path: /metrics
  grafana:
    enabled: true
    dashboards:
      enabled: true

# Redis 설정 (캐싱용)
redis:
  enabled: true
  architecture: standalone
  auth:
    enabled: false

# RBAC 설정
rbac:
  create: true
  clusterRole: true

serviceAccount:
  create: true
  annotations: {}
  name: ""

# 헬스체크 설정
healthcheck:
  enabled: true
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

# 영구 볼륨 설정
persistence:
  enabled: false
  storageClass: ""
  accessMode: ReadWriteOnce
  size: 1Gi

# 구성 맵 설정
configMap:
  create: true
  data: {}

# 시크릿 설정
secrets:
  create: true
  data: {}
```

### 4.3 프로덕션 Values

```yaml
# deploy/helm/values-prod.yaml
# 프로덕션 환경 설정

replicaCount: 3

image:
  tag: "v1.0.0"
  pullPolicy: IfNotPresent

service:
  type: LoadBalancer
  annotations:
    service.beta.kubernetes.io/aws-load-balancer-type: nlb
    service.beta.kubernetes.io/aws-load-balancer-internal: "true"

ingress:
  enabled: true
  className: "nginx"
  annotations:
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/rate-limit: "100"
  hosts:
    - host: k8s-ops.company.com
      paths:
        - path: /
          pathType: Prefix
  tls:
    - secretName: k8s-ops-tls
      hosts:
        - k8s-ops.company.com

resources:
  requests:
    memory: "1Gi"
    cpu: "1000m"
  limits:
    memory: "2Gi"
    cpu: "2000m"

autoscaling:
  enabled: true
  minReplicas: 3
  maxReplicas: 20
  targetCPUUtilizationPercentage: 70
  targetMemoryUtilizationPercentage: 80

# 프로덕션 환경 설정
env:
  name: production
  logLevel: INFO
  maxConcurrentQueries: 100

# 모니터링 활성화
monitoring:
  prometheus:
    enabled: true
    serviceMonitor:
      enabled: true
      interval: 15s
  grafana:
    enabled: true
    dashboards:
      enabled: true

# Redis 클러스터 모드
redis:
  enabled: true
  architecture: replication
  auth:
    enabled: true
  replica:
    replicaCount: 2

# 영구 스토리지
persistence:
  enabled: true
  storageClass: "gp3"
  size: 10Gi

# 노드 어피니티 (성능 최적화)
affinity:
  nodeAffinity:
    requiredDuringSchedulingIgnoredDuringExecution:
      nodeSelectorTerms:
      - matchExpressions:
        - key: node-type
          operator: In
          values:
          - compute-optimized

# Pod 분산 배치
podAntiAffinity:
  preferredDuringSchedulingIgnoredDuringExecution:
  - weight: 100
    podAffinityTerm:
      labelSelector:
        matchExpressions:
        - key: app
          operator: In
          values:
          - k8s-ops
      topologyKey: kubernetes.io/hostname
```

---

## 5. 통합 배포 스크립트

### 5.1 자동화된 배포 스크립트

```bash
#!/bin/bash
# deploy/scripts/deploy.sh
# 통합 배포 스크립트 (Kustomize 우선, Helm 옵션)

set -e

# 기본 설정
DEPLOYMENT_METHOD="kustomize"
ENVIRONMENT="dev"
NAMESPACE=""
DRY_RUN=false
VERBOSE=false
FORCE=false

# 색상 정의
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
log_warning() { echo -e "${YELLOW}[WARNING]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# 사용법 출력
show_help() {
    cat << EOF
K8s Intelligent Operations System - Deployment Script

Usage: $0 [OPTIONS]

Options:
  -m, --method     Deployment method (kustomize|helm) [default: kustomize]
  -e, --env        Environment (dev|staging|prod) [default: dev]
  -n, --namespace  Target namespace [default: k8s-ops-{env}]
  --dry-run        Perform dry run only
  --force          Force deployment without confirmation
  -v, --verbose    Verbose output
  -h, --help       Show this help

Examples:
  $0 -e dev                           # Deploy to dev with kustomize
  $0 -m helm -e prod                  # Deploy to prod with helm
  $0 -e staging --dry-run             # Dry run for staging
  $0 -m helm -e prod --force          # Force prod deployment

Environment Files:
  - Kustomize: deploy/kustomize/overlays/{env}/
  - Helm: deploy/helm/values-{env}.yaml
EOF
}

# 옵션 파싱
while [[ $# -gt 0 ]]; do
    case $1 in
        -m|--method)
            DEPLOYMENT_METHOD="$2"
            shift 2
            ;;
        -e|--env)
            ENVIRONMENT="$2"
            shift 2
            ;;
        -n|--namespace)
            NAMESPACE="$2"
            shift 2
            ;;
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        --force)
            FORCE=true
            shift
            ;;
        -v|--verbose)
            VERBOSE=true
            shift
            ;;
        -h|--help)
            show_help
            exit 0
            ;;
        *)
            log_error "Unknown option: $1"
            show_help
            exit 1
            ;;
    esac
done

# 네임스페이스 설정
if [[ -z "$NAMESPACE" ]]; then
    NAMESPACE="k8s-ops-${ENVIRONMENT}"
fi

# 설정 검증
validate_config() {
    log_info "Validating configuration..."
    
    # 환경 검증
    if [[ ! "$ENVIRONMENT" =~ ^(dev|staging|prod)$ ]]; then
        log_error "Invalid environment: $ENVIRONMENT (must be dev|staging|prod)"
        exit 1
    fi
    
    # 배포 방법 검증
    if [[ ! "$DEPLOYMENT_METHOD" =~ ^(kustomize|helm)$ ]]; then
        log_error "Invalid deployment method: $DEPLOYMENT_METHOD (must be kustomize|helm)"
        exit 1
    fi
    
    # 도구 설치 확인
    if [[ "$DEPLOYMENT_METHOD" == "kustomize" ]]; then
        command -v kubectl >/dev/null 2>&1 || { log_error "kubectl is required"; exit 1; }
        command -v kustomize >/dev/null 2>&1 || { log_error "kustomize is required"; exit 1; }
    elif [[ "$DEPLOYMENT_METHOD" == "helm" ]]; then
        command -v helm >/dev/null 2>&1 || { log_error "helm is required"; exit 1; }
    fi
    
    # 클러스터 연결 확인
    if ! kubectl cluster-info >/dev/null 2>&1; then
        log_error "Cannot connect to Kubernetes cluster"
        exit 1
    fi
    
    log_success "Configuration validated"
}

# 배포 전 확인
pre_deployment_check() {
    log_info "Running pre-deployment checks..."
    
    # 네임스페이스 존재 확인
    if kubectl get namespace "$NAMESPACE" >/dev/null 2>&1; then
        log_warning "Namespace $NAMESPACE already exists"
        if [[ "$FORCE" != "true" ]]; then
            read -p "Continue with existing namespace? (y/N): " -n 1 -r
            echo
            if [[ ! $REPLY =~ ^[Yy]$ ]]; then
                log_info "Deployment cancelled"
                exit 0
            fi
        fi
    fi
    
    # 기존 배포 확인
    if kubectl get deployment k8s-ops-master -n "$NAMESPACE" >/dev/null 2>&1; then
        log_warning "Existing deployment found in $NAMESPACE"
        if [[ "$FORCE" != "true" ]]; then
            read -p "Update existing deployment? (y/N): " -n 1 -r
            echo
            if [[ ! $REPLY =~ ^[Yy]$ ]]; then
                log_info "Deployment cancelled"
                exit 0
            fi
        fi
    fi
}

# Kustomize 배포
deploy_with_kustomize() {
    log_info "Deploying with Kustomize..."
    
    KUSTOMIZE_PATH="deploy/kustomize/overlays/$ENVIRONMENT"
    
    if [[ ! -d "$KUSTOMIZE_PATH" ]]; then
        log_error "Kustomize overlay not found: $KUSTOMIZE_PATH"
        exit 1
    fi
    
    if [[ "$DRY_RUN" == "true" ]]; then
        log_info "Dry run - generated manifests:"
        kubectl kustomize "$KUSTOMIZE_PATH"
    else
        # 네임스페이스 생성
        kubectl create namespace "$NAMESPACE" --dry-run=client -o yaml | kubectl apply -f -
        
        # 매니페스트 적용
        kubectl apply -k "$KUSTOMIZE_PATH"
        
        # 배포 상태 확인
        log_info "Waiting for deployment to be ready..."
        kubectl wait --for=condition=available deployment/k8s-ops-master \
            -n "$NAMESPACE" --timeout=300s
        
        log_success "Kustomize deployment completed"
    fi
}

# Helm 배포
deploy_with_helm() {
    log_info "Deploying with Helm..."
    
    HELM_VALUES="deploy/helm/values-${ENVIRONMENT}.yaml"
    
    if [[ ! -f "$HELM_VALUES" ]]; then
        log_warning "Environment-specific values not found, using default values.yaml"
        HELM_VALUES="deploy/helm/values.yaml"
    fi
    
    if [[ "$DRY_RUN" == "true" ]]; then
        log_info "Dry run - generated manifests:"
        helm template k8s-ops deploy/helm/ \
            -f "$HELM_VALUES" \
            --namespace "$NAMESPACE"
    else
        # Helm 배포
        helm upgrade --install k8s-ops deploy/helm/ \
            -f "$HELM_VALUES" \
            --namespace "$NAMESPACE" \
            --create-namespace \
            --wait \
            --timeout 10m
        
        # 배포 상태 확인
        helm status k8s-ops -n "$NAMESPACE"
        
        log_success "Helm deployment completed"
    fi
}

# 배포 후 검증
post_deployment_verification() {
    if [[ "$DRY_RUN" == "true" ]]; then
        return 0
    fi
    
    log_info "Running post-deployment verification..."
    
    # Pod 상태 확인
    log_info "Checking pod status..."
    kubectl get pods -n "$NAMESPACE" -l app=k8s-ops
    
    # 서비스 확인
    log_info "Checking service status..."
    kubectl get services -n "$NAMESPACE" -l app=k8s-ops
    
    # 헬스체크 확인
    log_info "Performing health check..."
    kubectl wait --for=condition=ready pod -l app=k8s-ops -n "$NAMESPACE" --timeout=120s
    
    # API 응답 확인 (포트 포워딩으로)
    log_info "Testing API endpoint..."
    kubectl port-forward svc/k8s-ops-api 8080:8080 -n "$NAMESPACE" &
    PF_PID=$!
    sleep 5
    
    if curl -f http://localhost:8080/health >/dev/null 2>&1; then
        log_success "API health check passed"
    else
        log_warning "API health check failed (might be still starting up)"
    fi
    
    kill $PF_PID 2>/dev/null || true
    
    log_success "Post-deployment verification completed"
}

# 메인 실행
main() {
    echo "🚀 K8s Intelligent Operations System - Deployment"
    echo "=================================================="
    echo "   Method: $DEPLOYMENT_METHOD"
    echo "   Environment: $ENVIRONMENT"
    echo "   Namespace: $NAMESPACE"
    echo "   Dry Run: $DRY_RUN"
    echo ""
    
    validate_config
    pre_deployment_check
    
    case "$DEPLOYMENT_METHOD" in
        kustomize)
            deploy_with_kustomize
            ;;
        helm)
            deploy_with_helm
            ;;
    esac
    
    post_deployment_verification
    
    if [[ "$DRY_RUN" == "false" ]]; then
        echo ""
        echo "✅ Deployment completed successfully!"
        echo ""
        echo "📋 Next steps:"
        echo "  1. Check pod status: kubectl get pods -n $NAMESPACE"
        echo "  2. Check logs: kubectl logs -f deployment/k8s-ops-master -n $NAMESPACE"
        echo "  3. Access API: kubectl port-forward svc/k8s-ops-api 8080:8080 -n $NAMESPACE"
        echo "  4. Visit: http://localhost:8080"
    fi
}

# 스크립트 실행
main "$@"
```

---

## 6. 배포 모니터링 및 롤백

### 6.1 배포 상태 모니터링

```bash
#!/bin/bash
# deploy/scripts/monitor-deployment.sh
# 배포 상태 실시간 모니터링

NAMESPACE=${1:-k8s-ops-dev}
DEPLOYMENT=${2:-k8s-ops-master}

echo "📊 Monitoring deployment: $DEPLOYMENT in namespace: $NAMESPACE"
echo "============================================================"

# 실시간 모니터링
watch -n 2 "
echo '🏃 Pod Status:'
kubectl get pods -n $NAMESPACE -l app=k8s-ops --no-headers | while read pod rest; do
    status=\$(echo \$rest | awk '{print \$3}')
    ready=\$(echo \$rest | awk '{print \$2}')
    case \$status in
        Running) echo '✅ \$pod: \$status (\$ready)' ;;
        Pending) echo '⏳ \$pod: \$status (\$ready)' ;;
        Error|CrashLoopBackOff) echo '❌ \$pod: \$status (\$ready)' ;;
        *) echo '🔄 \$pod: \$status (\$ready)' ;;
    esac
done

echo ''
echo '📈 Resource Usage:'
kubectl top pods -n $NAMESPACE -l app=k8s-ops 2>/dev/null || echo 'Metrics not available'

echo ''
echo '🔍 Recent Events:'
kubectl get events -n $NAMESPACE --field-selector involvedObject.kind=Pod --sort-by='.lastTimestamp' | tail -5
"
```

### 6.2 자동 롤백 스크립트

```bash
#!/bin/bash
# deploy/scripts/rollback.sh
# 자동 롤백 스크립트

set -e

NAMESPACE=${1:-k8s-ops-dev}
DEPLOYMENT=${2:-k8s-ops-master}
REVISION=${3}

log_info() { echo -e "\033[0;34m[INFO]\033[0m $1"; }
log_success() { echo -e "\033[0;32m[SUCCESS]\033[0m $1"; }
log_error() { echo -e "\033[0;31m[ERROR]\033[0m $1"; }

echo "🔄 K8s Ops Deployment Rollback"
echo "=============================="

# 현재 배포 상태 확인
log_info "Checking current deployment status..."
kubectl get deployment $DEPLOYMENT -n $NAMESPACE

# 롤아웃 히스토리 표시
log_info "Rollout history:"
kubectl rollout history deployment/$DEPLOYMENT -n $NAMESPACE

# 롤백 수행
if [[ -n "$REVISION" ]]; then
    log_info "Rolling back to revision $REVISION..."
    kubectl rollout undo deployment/$DEPLOYMENT -n $NAMESPACE --to-revision=$REVISION
else
    log_info "Rolling back to previous revision..."
    kubectl rollout undo deployment/$DEPLOYMENT -n $NAMESPACE
fi

# 롤백 상태 확인
log_info "Waiting for rollback to complete..."
kubectl rollout status deployment/$DEPLOYMENT -n $NAMESPACE --timeout=300s

# 헬스체크
log_info "Performing health check..."
sleep 10
kubectl wait --for=condition=ready pod -l app=k8s-ops -n $NAMESPACE --timeout=120s

log_success "Rollback completed successfully!"

# 롤백 후 상태 표시
echo ""
echo "📋 Post-rollback status:"
kubectl get pods -n $NAMESPACE -l app=k8s-ops
```

---

## 다음 단계

배포 가이드를 완료했다면, 다음으로 디버깅 가이드를 살펴보세요.

**[디버깅 가이드 →](04-debugging-guide.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: DevOps 엔지니어, 시스템 관리자, 플랫폼 엔지니어
- **필수 배경 지식**: Docker, Kubernetes, Helm/Kustomize
- **예상 읽기 시간**: 25분