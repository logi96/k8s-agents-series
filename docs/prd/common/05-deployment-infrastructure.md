# K8s Intelligent Operations System - 배포 인프라 (공통)

> **모든 팀 필수 준수 문서**  
> 배포 전략, 모니터링, 운영 인프라를 정의합니다.

---

## ⚠️ **모든 팀 공통 인프라**

이 문서는 **3개 팀이 공유하는 운영 인프라**를 정의합니다.
- **통일된 배포 전략**: 모든 팀 동일한 배포 도구 및 패턴 사용
- **통합 모니터링**: 공통 Prometheus + Grafana 스택
- **표준화된 로깅**: 동일한 구조화 로깅 및 수집 방식
- **공통 운영 절차**: 장애 대응, 성능 관리 표준

---

## 1. 컨테이너화 표준

### 1.1 Docker 이미지 표준

#### **베이스 이미지 (모든 팀 필수)**
```dockerfile
# Dockerfile 표준 템플릿
FROM python:3.11-slim as base

# 시스템 패키지 업데이트
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# uv 설치 (패키지 매니저)
RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.cargo/bin:$PATH"

# 작업 디렉토리 설정
WORKDIR /app

# 의존성 파일 복사
COPY pyproject.toml uv.lock ./

# 의존성 설치 (캐시 최적화)
RUN uv sync --frozen --no-cache

# 멀티 스테이지 빌드 - 런타임
FROM python:3.11-slim as runtime

# 런타임 사용자 (보안)
RUN useradd --create-home --shell /bin/bash k8s-ops
USER k8s-ops

# 가상환경 복사
COPY --from=base --chown=k8s-ops:k8s-ops /app/.venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH"

# 소스 코드 복사
COPY --chown=k8s-ops:k8s-ops . /app/
WORKDIR /app

# 헬스체크
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import requests; requests.get('http://localhost:8000/health')" || exit 1

# 엔트리포인트
CMD ["python", "-m", "interfaces.api.main"]
```

#### **이미지 태깅 전략**
```yaml
# 모든 팀 공통 태깅 규칙
이미지 이름: k8s-ops-{component}
태그 전략:
  - latest: 메인 브랜치 최신
  - {version}: 릴리즈 버전 (1.0.0)
  - {version}-{commit}: 특정 커밋 (1.0.0-abc123)
  - {branch}: 브랜치별 태그 (feature-auth)

예시:
  - k8s-ops-master:1.0.0
  - k8s-ops-ops-agent:1.0.0  
  - k8s-ops-security-agent:1.0.0
  - k8s-ops-deployment-agent:1.0.0
```

### 1.2 보안 표준

```yaml
# 컨테이너 보안 체크리스트
이미지 스캔:
  - [ ] Kubescape 스캔으로 HIGH/CRITICAL 취약점 및 컴플라이언스 위반 0개
  - [ ] 베이스 이미지 정기 업데이트 (월 1회)
  - [ ] 불필요한 패키지 제거
  - [ ] 루트 사용자 사용 금지

런타임 보안:
  - [ ] SecurityContext 설정
  - [ ] readOnlyRootFilesystem: true
  - [ ] runAsNonRoot: true
  - [ ] allowPrivilegeEscalation: false
```

---

## 2. Kubernetes 배포 전략

### 2.1 Kustomize 배포 (기본 권장)

#### **디렉토리 구조 (모든 팀 준수)**
```
deploy/kustomize/
├── base/                           # 공통 기본 설정
│   ├── deployment.yaml             # 기본 Deployment 템플릿
│   ├── service.yaml                # 서비스 노출
│   ├── configmap.yaml              # 공통 설정
│   ├── secret.yaml                 # 시크릿 템플릿
│   ├── rbac.yaml                   # RBAC 권한
│   ├── servicemonitor.yaml         # Prometheus 모니터링
│   └── kustomization.yaml          # Base 설정
├── overlays/
│   ├── dev/                        # 개발 환경
│   │   ├── kustomization.yaml
│   │   ├── dev-configmap.yaml
│   │   └── dev-ingress.yaml
│   ├── staging/                    # 스테이징 환경
│   │   ├── kustomization.yaml
│   │   ├── staging-configmap.yaml
│   │   └── staging-ingress.yaml
│   └── prod/                       # 프로덕션 환경
│       ├── kustomization.yaml
│       ├── prod-configmap.yaml
│       ├── prod-ingress.yaml
│       └── prod-hpa.yaml           # 오토스케일링
```

#### **기본 Deployment 템플릿**
```yaml
# deploy/kustomize/base/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: k8s-ops-system
  labels:
    app: k8s-ops
    component: system
spec:
  replicas: 2
  selector:
    matchLabels:
      app: k8s-ops
      component: system
  template:
    metadata:
      labels:
        app: k8s-ops
        component: system
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/port: "8000"
        prometheus.io/path: "/metrics"
    spec:
      serviceAccountName: k8s-ops
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        fsGroup: 1000
      containers:
      - name: k8s-ops
        image: k8s-ops-system:latest
        ports:
        - containerPort: 8000
          name: http
        - containerPort: 8080
          name: metrics
        env:
        - name: LOG_LEVEL
          value: "INFO"
        - name: ENVIRONMENT
          valueFrom:
            configMapKeyRef:
              name: k8s-ops-config
              key: environment
        securityContext:
          allowPrivilegeEscalation: false
          readOnlyRootFilesystem: true
          capabilities:
            drop:
            - ALL
        resources:
          requests:
            cpu: 100m
            memory: 256Mi
          limits:
            cpu: 500m
            memory: 1Gi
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
        volumeMounts:
        - name: tmp
          mountPath: /tmp
        - name: cache
          mountPath: /app/cache
      volumes:
      - name: tmp
        emptyDir: {}
      - name: cache
        emptyDir: {}
```

#### **환경별 커스터마이제이션**
```yaml
# deploy/kustomize/overlays/prod/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

namespace: k8s-ops-prod

resources:
- ../../base

patchesStrategicMerge:
- prod-configmap.yaml

replicas:
- name: k8s-ops-system
  count: 3

images:
- name: k8s-ops-system:latest
  newTag: 1.0.0

configMapGenerator:
- name: k8s-ops-config
  literals:
  - environment=production
  - log_level=INFO
  - prometheus_url=http://prometheus.monitoring:9090
  - grafana_url=http://grafana.monitoring:3000

secretGenerator:
- name: k8s-ops-secrets
  literals:
  - openai_api_key=${OPENAI_API_KEY}
  - anthropic_api_key=${ANTHROPIC_API_KEY}
```

### 2.2 Helm 배포 (선택사항)

#### **Chart 구조**
```
deploy/helm/
├── Chart.yaml                      # 차트 메타데이터
├── values.yaml                     # 기본 값
├── values-dev.yaml                 # 개발환경 값
├── values-prod.yaml                # 프로덕션 값
└── templates/
    ├── deployment.yaml
    ├── service.yaml
    ├── configmap.yaml
    ├── secret.yaml
    ├── rbac.yaml
    ├── servicemonitor.yaml
    ├── hpa.yaml
    └── ingress.yaml
```

#### **배포 명령어**
```bash
# 개발 환경 배포
helm install k8s-ops ./deploy/helm \
  --namespace k8s-ops-dev \
  --create-namespace \
  -f values-dev.yaml

# 프로덕션 배포  
helm upgrade --install k8s-ops ./deploy/helm \
  --namespace k8s-ops-prod \
  --create-namespace \
  -f values-prod.yaml \
  --wait --timeout=600s
```

---

## 3. 모니터링 인프라

### 3.1 Prometheus 메트릭 수집

#### **공통 메트릭 정의 (모든 팀 사용)**
```python
# shared/metrics.py (TeamA 구현, 모든 팀 사용)
from prometheus_client import Counter, Histogram, Gauge, Info
import functools
import time

# 시스템 메트릭
system_info = Info('k8s_ops_system_info', 'System information')
active_agents = Gauge('k8s_ops_active_agents', 'Active agents', ['agent_type'])

# 쿼리 메트릭  
query_counter = Counter(
    'k8s_ops_queries_total', 
    'Total queries processed', 
    ['agent', 'status', 'query_type']
)

query_duration = Histogram(
    'k8s_ops_query_duration_seconds',
    'Query processing duration',
    ['agent', 'query_type'],
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0]
)

# MCP 호출 메트릭
mcp_call_counter = Counter(
    'k8s_ops_mcp_calls_total',
    'Total MCP calls',
    ['server', 'tool', 'status']
)

mcp_call_duration = Histogram(
    'k8s_ops_mcp_call_duration_seconds',
    'MCP call duration',
    ['server', 'tool'],
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0]
)

# 메트릭 데코레이터 (모든 팀 사용)
def track_query(agent_name: str, task_type: str):
    """쿼리 처리 메트릭 자동 추적 데코레이터"""
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            status = "success"
            
            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                status = "error"
                raise
            finally:
                duration = time.time() - start_time
                query_counter.labels(
                    agent=agent_name, 
                    status=status, 
                    query_type=task_type
                ).inc()
                query_duration.labels(
                    agent=agent_name, 
                    query_type=task_type
                ).observe(duration)
                
        return wrapper
    return decorator

def track_mcp_call(func):
    """MCP 호출 메트릭 자동 추적 데코레이터"""
    def decorator(self, server: str, tool: str, *args, **kwargs):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            status = "success"
            
            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                status = "error"
                raise
            finally:
                duration = time.time() - start_time
                mcp_call_counter.labels(
                    server=server,
                    tool=tool,
                    status=status
                ).inc()
                mcp_call_duration.labels(
                    server=server,
                    tool=tool
                ).observe(duration)
                
        return wrapper
    return decorator
```

#### **ServiceMonitor 설정**
```yaml
# deploy/kustomize/base/servicemonitor.yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: k8s-ops-system
  labels:
    app: k8s-ops
spec:
  selector:
    matchLabels:
      app: k8s-ops
  endpoints:
  - port: metrics
    path: /metrics
    interval: 30s
    scrapeTimeout: 10s
```

### 3.2 Grafana 대시보드

#### **시스템 개요 대시보드**
```json
{
  "dashboard": {
    "id": null,
    "title": "K8s Operations - System Overview",
    "tags": ["k8s-ops", "overview"],
    "timezone": "UTC",
    "refresh": "30s",
    "time": {
      "from": "now-1h",
      "to": "now"
    },
    "panels": [
      {
        "id": 1,
        "title": "Query Rate",
        "type": "stat",
        "gridPos": {"h": 8, "w": 6, "x": 0, "y": 0},
        "targets": [
          {
            "expr": "sum(rate(k8s_ops_queries_total[5m]))",
            "legendFormat": "Queries/sec"
          }
        ]
      },
      {
        "id": 2,
        "title": "Success Rate",
        "type": "stat",
        "gridPos": {"h": 8, "w": 6, "x": 6, "y": 0},
        "targets": [
          {
            "expr": "sum(rate(k8s_ops_queries_total{status=\"success\"}[5m])) / sum(rate(k8s_ops_queries_total[5m])) * 100",
            "legendFormat": "Success %"
          }
        ]
      },
      {
        "id": 3,
        "title": "Response Time (P95)",
        "type": "stat",
        "gridPos": {"h": 8, "w": 6, "x": 12, "y": 0},
        "targets": [
          {
            "expr": "histogram_quantile(0.95, sum(rate(k8s_ops_query_duration_seconds_bucket[5m])) by (le))",
            "legendFormat": "P95 seconds"
          }
        ]
      },
      {
        "id": 4,
        "title": "Active Agents",
        "type": "stat",
        "gridPos": {"h": 8, "w": 6, "x": 18, "y": 0},
        "targets": [
          {
            "expr": "sum(k8s_ops_active_agents)",
            "legendFormat": "Agents"
          }
        ]
      },
      {
        "id": 5,
        "title": "Query Duration by Agent",
        "type": "graph",
        "gridPos": {"h": 8, "w": 12, "x": 0, "y": 8},
        "targets": [
          {
            "expr": "histogram_quantile(0.95, sum(rate(k8s_ops_query_duration_seconds_bucket[5m])) by (agent, le))",
            "legendFormat": "{{agent}} P95"
          },
          {
            "expr": "histogram_quantile(0.50, sum(rate(k8s_ops_query_duration_seconds_bucket[5m])) by (agent, le))",
            "legendFormat": "{{agent}} P50"
          }
        ]
      },
      {
        "id": 6,
        "title": "MCP Server Performance",
        "type": "graph",
        "gridPos": {"h": 8, "w": 12, "x": 12, "y": 8},
        "targets": [
          {
            "expr": "sum(rate(k8s_ops_mcp_calls_total[5m])) by (server)",
            "legendFormat": "{{server}} calls/sec"
          }
        ]
      }
    ]
  }
}
```

#### **팀별 대시보드 템플릿**
```json
{
  "dashboard": {
    "title": "K8s Operations - {{team_name}} Agent",
    "variables": [
      {
        "name": "agent",
        "type": "constant",
        "current": {
          "value": "{{agent_type}}"
        }
      }
    ],
    "panels": [
      {
        "title": "{{team_name}} Query Rate",
        "targets": [
          {
            "expr": "sum(rate(k8s_ops_queries_total{agent=\"$agent\"}[5m]))"
          }
        ]
      },
      {
        "title": "{{team_name}} Error Rate",
        "targets": [
          {
            "expr": "sum(rate(k8s_ops_queries_total{agent=\"$agent\",status=\"error\"}[5m])) / sum(rate(k8s_ops_queries_total{agent=\"$agent\"}[5m])) * 100"
          }
        ]
      }
    ]
  }
}
```

---

## 4. 로깅 인프라

### 4.1 구조화된 로깅 표준

#### **공통 로깅 설정 (모든 팀 사용)**
```python
# shared/logging.py (TeamA 구현, 모든 팀 사용)
import structlog
import logging
import sys
from typing import Any, Dict

def configure_logging(
    service_name: str,
    log_level: str = "INFO",
    environment: str = "development"
) -> None:
    """모든 팀이 사용하는 표준 로깅 설정"""
    
    # 기본 로거 설정
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper())
    )
    
    # structlog 설정
    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.add_log_level,
            structlog.processors.add_logger_name,
            structlog.contextvars.merge_contextvars,
            add_service_context,
            structlog.processors.JSONRenderer() if environment == "production" 
            else structlog.dev.ConsoleRenderer()
        ],
        wrapper_class=structlog.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True
    )

def add_service_context(logger, method_name: str, event_dict: Dict[str, Any]):
    """서비스 컨텍스트 자동 추가"""
    event_dict["service"] = "k8s-ops"
    event_dict["component"] = logger.name
    return event_dict

# 표준 로거 팩토리 (모든 팀 사용)
def get_logger(name: str) -> structlog.BoundLogger:
    """표준 로거 생성"""
    return structlog.get_logger(name)

# 로깅 레벨별 사용 가이드
"""
# DEBUG: 상세한 디버깅 정보
logger.debug("MCP client initialized", server_url=url, timeout=30)

# INFO: 일반적인 실행 흐름  
logger.info("Query processed successfully", 
           request_id="abc123", agent="ops", duration=2.5)

# WARNING: 주의가 필요한 상황
logger.warning("MCP server slow response",
              server="prometheus", response_time=8.2, threshold=5.0)

# ERROR: 처리 가능한 오류
logger.error("Query processing failed",
            request_id="abc123", error=str(e), retry_possible=True)

# CRITICAL: 시스템 전체에 영향을 주는 심각한 오류
logger.critical("MCP server completely unavailable",
               server="kom-sdk", last_successful_call="2025-08-03T10:00:00Z")
"""
```

#### **로그 형식 표준**
```python
# 표준 로그 메시지 형식 (모든 팀 준수)
class LogMessageTemplates:
    """표준 로그 메시지 템플릿"""
    
    # 쿼리 처리 관련
    QUERY_STARTED = "Query processing started"
    QUERY_COMPLETED = "Query processing completed"
    QUERY_FAILED = "Query processing failed"
    
    # MCP 호출 관련  
    MCP_CALL_STARTED = "MCP call started"
    MCP_CALL_COMPLETED = "MCP call completed"
    MCP_CALL_FAILED = "MCP call failed"
    MCP_SERVER_UNAVAILABLE = "MCP server unavailable"
    
    # Agent 관련
    AGENT_INITIALIZED = "Agent initialized"
    AGENT_HEALTH_CHECK = "Agent health check"
    AGENT_ERROR = "Agent error occurred"
    
    # 시스템 관련
    SYSTEM_STARTUP = "System startup completed"
    SYSTEM_SHUTDOWN = "System shutdown initiated"
    HEALTH_CHECK_FAILED = "Health check failed"

# 사용 예시
logger.info(LogMessageTemplates.QUERY_STARTED, 
           request_id="abc123", query="CPU 높은 Pod 찾아줘", agent="ops")
```

### 4.2 로그 수집 인프라 (FluentBit MCP 통합은 Phase 3 계획)

#### **FluentBit 설정**
```yaml
# deploy/logging/fluentbit-config.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: fluentbit-config
  namespace: k8s-ops-system
data:
  fluent-bit.conf: |
    [SERVICE]
        Flush         5
        Log_Level     info
        Daemon        off
        Parsers_File  parsers.conf
        HTTP_Server   On
        HTTP_Listen   0.0.0.0
        HTTP_Port     2020

    [INPUT]
        Name              tail
        Path              /var/log/containers/k8s-ops-*_*.log
        multiline.parser  docker, cri
        Tag               k8s-ops.*
        Mem_Buf_Limit     50MB
        Skip_Long_Lines   On

    [FILTER]
        Name                parser
        Match               k8s-ops.*
        Key_Name            log
        Parser              json
        Reserve_Data        On

    [FILTER]
        Name                modify
        Match               k8s-ops.*
        Add                 cluster ${CLUSTER_NAME}
        Add                 environment ${ENVIRONMENT}

    [OUTPUT]
        Name                es
        Match               k8s-ops.*
        Host                elasticsearch.logging.svc.cluster.local
        Port                9200
        Index               k8s-ops-logs
        Type                _doc
        Logstash_Format     On
        Logstash_Prefix     k8s-ops
        Time_Key            @timestamp
        Time_Key_Format     %Y-%m-%dT%H:%M:%S.%L%z

  parsers.conf: |
    [PARSER]
        Name        json
        Format      json
        Time_Key    timestamp
        Time_Format %Y-%m-%dT%H:%M:%S.%L%z
```

---

## 5. 자동 스케일링 전략

### 5.1 Horizontal Pod Autoscaler (HPA)

#### **HPA 설정 (모든 컴포넌트 공통)**
```yaml
# deploy/kustomize/base/hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: k8s-ops-system-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: k8s-ops-system
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
  - type: Pods
    pods:
      metric:
        name: k8s_ops_queries_per_second
      target:
        type: AverageValue
        averageValue: "30"
  behavior:
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
      - type: Percent
        value: 10
        periodSeconds: 60
    scaleUp:
      stabilizationWindowSeconds: 60
      policies:
      - type: Percent
        value: 50
        periodSeconds: 30
```

### 5.2 Vertical Pod Autoscaler (VPA)

```yaml
# deploy/kustomize/base/vpa.yaml
apiVersion: autoscaling.k8s.io/v1
kind: VerticalPodAutoscaler
metadata:
  name: k8s-ops-system-vpa
spec:
  targetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: k8s-ops-system
  updatePolicy:
    updateMode: "Auto"
  resourcePolicy:
    containerPolicies:
    - containerName: k8s-ops
      minAllowed:
        cpu: 100m
        memory: 128Mi
      maxAllowed:
        cpu: 2
        memory: 4Gi
      controlledResources: ["cpu", "memory"]
```

---

## 6. 재해 복구 및 백업

### 6.1 백업 전략

#### **설정 데이터 백업**
```yaml
# 백업 대상
configuration_backup:
  - K8s ConfigMaps 및 Secrets
  - Grafana 대시보드 설정
  - Prometheus 규칙 및 알림
  - 사용자 설정 및 히스토리

# 백업 일정
schedule:
  daily: "ConfigMaps, Secrets"
  weekly: "전체 시스템 상태"
  monthly: "아카이브 백업"
```

#### **Velero 백업 설정**
```yaml
# deploy/backup/velero-backup.yaml
apiVersion: velero.io/v1
kind: Backup
metadata:
  name: k8s-ops-daily-backup
spec:
  includedNamespaces:
  - k8s-ops-system
  - k8s-ops-dev
  - k8s-ops-staging
  - k8s-ops-prod
  includedResources:
  - configmaps
  - secrets
  - deployments
  - services
  - ingresses
  schedule: "0 2 * * *"  # 매일 오전 2시
  ttl: 720h0m0s          # 30일 보관
```

### 6.2 재해 복구 절차

```yaml
# 재해 유형별 복구 시간 목표
RTO_RPO_Targets:
  P0_Critical:
    RTO: 15분  # 복구 시간 목표
    RPO: 5분   # 데이터 손실 허용 시간
  P1_High:
    RTO: 1시간
    RPO: 30분
  P2_Medium:
    RTO: 4시간
    RPO: 2시간

# 복구 절차
recovery_steps:
  1. 클러스터 상태 확인
  2. 백업에서 네임스페이스 복원
  3. 설정 데이터 복원
  4. 서비스 연결성 확인
  5. 모니터링 시스템 복원
```

---

## 7. 성능 최적화

### 7.1 리소스 최적화

#### **CPU/메모리 프로파일링**
```python
# shared/profiling.py (운영 환경 성능 분석)
import cProfile
import pstats
from functools import wraps
from typing import Any, Callable

def profile_performance(sort_by: str = 'cumulative'):
    """성능 프로파일링 데코레이터"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            profiler = cProfile.Profile()
            profiler.enable()
            
            try:
                result = await func(*args, **kwargs)
                return result
            finally:
                profiler.disable()
                stats = pstats.Stats(profiler)
                stats.sort_stats(sort_by)
                stats.dump_stats(f'/tmp/{func.__name__}_profile.stats')
                
        return wrapper
    return decorator

# 메모리 사용량 모니터링
import psutil
import structlog

logger = structlog.get_logger(__name__)

def monitor_memory_usage():
    """메모리 사용량 주기적 모니터링"""
    process = psutil.Process()
    memory_info = process.memory_info()
    
    logger.info("Memory usage stats",
               rss_mb=memory_info.rss / 1024 / 1024,
               vms_mb=memory_info.vms / 1024 / 1024,
               percent=process.memory_percent())
```

### 7.2 캐싱 전략

```python
# shared/caching.py (공통 캐싱 전략)
import asyncio
from typing import Any, Dict, Optional
import time
import pickle

class InMemoryCache:
    """메모리 기반 캐시 (단일 Pod 내)"""
    
    def __init__(self, default_ttl: int = 300):
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._default_ttl = default_ttl
    
    async def get(self, key: str) -> Optional[Any]:
        if key in self._cache:
            entry = self._cache[key]
            if time.time() < entry['expires_at']:
                return entry['value']
            else:
                del self._cache[key]
        return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        ttl = ttl or self._default_ttl
        self._cache[key] = {
            'value': value,
            'expires_at': time.time() + ttl
        }

# 사용 예시
cache = InMemoryCache(ttl=600)  # 10분 캐시

async def get_pod_metrics_cached(namespace: str) -> Dict:
    cache_key = f"pod_metrics:{namespace}"
    
    cached_result = await cache.get(cache_key)
    if cached_result:
        return cached_result
    
    # 실제 데이터 조회
    result = await get_pod_metrics_from_prometheus(namespace)
    await cache.set(cache_key, result, ttl=300)  # 5분 캐시
    
    return result
```

---

## 📋 **팀별 배포 인프라 체크리스트**

### **TeamA (Operations & Performance)**
- [ ] MasterOrchestrator Docker 이미지 빌드 및 태그 전략 적용
- [ ] Kustomize Base 템플릿 생성 및 환경별 오버레이 설정
- [ ] Prometheus 메트릭 수집 구현 및 ServiceMonitor 설정
- [ ] 공통 로깅 프레임워크 구현 및 FluentBit 연동
- [ ] Grafana 시스템 개요 대시보드 구축

### **TeamB (Security & Compliance)**  
- [ ] SecurityAgent Docker 이미지 보안 스캔 통과
- [ ] 팀별 Grafana 대시보드 (보안 메트릭) 구축
- [ ] 보안 관련 알림 규칙 설정
- [ ] Kubescape/OPA MCP 서버 모니터링 설정
- [ ] RBAC 및 SecurityContext 적용

### **TeamC (Deployment & GitOps)**
- [ ] DeploymentAgent Docker 이미지 및 배포 파이프라인 구축
- [ ] ArgoCD 통합 모니터링 대시보드 구축  
- [ ] GitOps 워크플로우 메트릭 수집
- [ ] 배포 관련 알림 및 롤백 자동화
- [ ] 멀티 환경 배포 전략 구현

---

## 📖 **세부 구현 가이드 (배포 인프라 기반)**

### **🚀 배포 아키텍처 및 전략**
> **📖 배포 아키텍처**: [배포 아키텍처 설계](../../k8s-agents-series/architecture/04-deployment-architecture.md) - Kubernetes 배포 전략, 네트워킹, 보안 아키텍처 상세 구현
> **📖 배포 가이드**: [배포 자동화](../../k8s-agents-series/development/03-deployment-guide.md) - CI/CD 파이프라인, Docker 빌드, Kustomize/Helm 배포 자동화
> **📖 환경 설정**: [개발 환경 구축](../../k8s-agents-series/development/01-environment-setup.md) - Docker 환경, uv 패키지 관리, 개발환경 표준화

### **📊 모니터링 및 관찰성 시스템**
> **📖 모니터링 설정**: [모니터링 시스템](../../k8s-agents-series/operations/01-monitoring-setup.md) - Prometheus 메트릭 수집, Grafana 대시보드, ServiceMonitor 구성
> **📖 로깅 시스템**: [중앙화 로깅](../../k8s-agents-series/operations/02-logging-system.md) - structlog 구조화 로깅, FluentBit 수집, ELK Stack 통합
> **📖 알림 시스템**: [알림 자동화](../../k8s-agents-series/operations/03-alerting-system.md) - Alert Manager 설정, 장애 감지, 통지 자동화
> **📖 성능 메트릭**: [성능 측정](../../k8s-agents-series/operations/04-performance-metrics.md) - SLA 지표, HPA 메트릭, 성능 벤치마크
> **📖 운영 절차**: [운영 표준화](../../k8s-agents-series/operations/05-operational-procedures.md) - 배포 절차, 롤백 전략, 장애 대응

### **🏗️ 시스템 아키텍처 및 통합**
> **📖 시스템 개요**: [시스템 아키텍처](../../k8s-agents-series/architecture/01-system-overview.md) - 전체 시스템 배포 구조, 컴포넌트 배치 전략
> **📖 핵심 컴포넌트**: [컴포넌트 설계](../../k8s-agents-series/architecture/02-core-components.md) - Agent 배포 패턴, MCP 서버 배포, 서비스 메시 통합
> **📖 기술 스택**: [기술 스택 아키텍처](../../k8s-agents-series/architecture/03-technology-stack.md) - 컨테이너 기술 스택, 오케스트레이션 도구

### **🔌 MCP 서버 배포 및 운영**
> **📖 kom-sdk MCP**: [kom-sdk 배포](../../k8s-agents-series/mcp-integration/01-kom-sdk-integration.md) - Kubernetes 도구 MCP 서버 배포, 서비스 디스커버리
> **📖 Prometheus MCP**: [Prometheus MCP 배포 (Phase 2)](../../k8s-agents-series/mcp-integration/02-prometheus-integration.md) - 메트릭 수집 MCP 서버 배포, 모니터링 통합 (Phase 2 계획)
> **📖 Kubescape MCP**: [Kubescape MCP 배포](../../k8s-agents-series/mcp-integration/03-kubescape-integration.md) - 포괄적 보안 스캔 MCP 서버 배포, 다중 프레임워크 컴플라이언스 데이터베이스 관리
> **📖 FluentBit MCP**: [FluentBit MCP 배포 (Phase 3)](../../k8s-agents-series/mcp-integration/04-fluentbit-integration.md) - 로그 수집 MCP 서버 배포, 로그 파이프라인 (Phase 3 계획)
> **📖 MCP 패턴**: [MCP 배포 패턴](../../k8s-agents-series/mcp-integration/06-mcp-patterns.md) - MCP 서버 표준 배포, 서비스 메시, 로드밸런싱

### **🧪 테스트 및 품질 보증**
> **📖 테스트 전략**: [테스트 자동화](../../k8s-agents-series/development/02-testing-strategy.md) - 배포 테스트, 스모크 테스트, 카나리 배포
> **📖 디버깅 가이드**: [디버깅 전략](../../k8s-agents-series/development/04-debugging-guide.md) - 배포 이슈 디버깅, 로그 분석, 성능 프로파일링

### **💡 실제 운영 시나리오**
> **📖 성능 분석**: [성능 분석 시나리오](../../k8s-agents-series/scenarios/01-performance-analysis.md) - 운영 환경에서의 성능 모니터링 및 최적화
> **📖 비용 최적화**: [비용 최적화 시나리오](../../k8s-agents-series/scenarios/02-cost-optimization.md) - 리소스 최적화, 오토스케일링 전략
> **📖 보안 스캔**: [보안 스캔 시나리오](../../k8s-agents-series/scenarios/03-security-scanning.md) - 운영 환경 보안 모니터링
> **📖 배포 문제 해결**: [배포 트러블슈팅](../../k8s-agents-series/scenarios/04-deployment-troubleshooting.md) - 배포 실패 대응, 롤백 절차
> **📖 멀티 에이전트 협력**: [에이전트 협력](../../k8s-agents-series/scenarios/05-multi-agent-coordination.md) - 분산 배포 환경에서의 Agent 협력

---

## 📚 **관련 문서**

- [시스템 아키텍처](01-system-architecture.md) - 전체 시스템 구조 및 컴포넌트 관계
- [기술 스택 표준](02-tech-stack-standards.md) - 개발 도구 및 코딩 표준
- [공통 인터페이스](03-common-interfaces.md) - API, CLI, Agent 인터페이스
- [통합점 명세](04-integration-points.md) - 팀간 데이터 교환 및 협업
- [품질 기준](06-testing-quality-standards.md) - 테스트 전략 및 품질 관리

---

**문서 상태**: v1.0 | **최종 수정**: 2025-08-03 | **다음 리뷰**: 매주 목요일