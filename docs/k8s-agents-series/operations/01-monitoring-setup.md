# K8s 지능형 운영 시스템 - 모니터링 설정

> **K8s 지능형 운영 시스템** - Prometheus 기반 종합 모니터링 시스템  
> 메트릭 수집, 추적, 성능 분석을 통한 프로덕션 모니터링 체계

## 📖 문서 네비게이션

- **[모니터링 설정](01-monitoring-setup.md)** ← 현재 문서
- [로깅 시스템](02-logging-system.md)
- [알림 시스템](03-alerting-system.md)
- [성능 메트릭](04-performance-metrics.md)
- [운영 절차](05-operational-procedures.md)

---

## 1. 모니터링 아키텍처 개요

### 1.1 모니터링 스택

```yaml
모니터링 구성 요소:

메트릭 수집:
  - Prometheus: 메트릭 저장 및 쿼리
  - Custom metrics: 애플리케이션 특화 지표
  - MCP 서버 메트릭: v2.1 신규 통합
  - 비즈니스 메트릭: ROI, 비용 절감

시각화:
  - Grafana: 대시보드 및 알림
  - Custom panels: 에이전트별 특화 뷰
  - Real-time monitoring: 실시간 운영 상태

알림:
  - Alertmanager: 규칙 기반 알림
  - Multi-channel: Email, Slack, Webhook
  - Escalation: 심각도별 단계적 알림

데이터 수집:
  - Agent metrics: 쿼리 처리 성능
  - System metrics: CPU, 메모리, 네트워크
  - Business metrics: 비용, 보안, 효율성
```

### 1.2 메트릭 분류 체계

```yaml
메트릭 카테고리:

🔵 시스템 메트릭:
  - 쿼리 처리량 및 응답 시간
  - 에이전트 활성 상태
  - 시스템 리소스 사용률
  - MCP 서버 연결 상태

🟢 비즈니스 메트릭:
  - 월간 비용 절감액
  - 자동화 달성률
  - 보안 취약점 탐지
  - 장애 평균 해결 시간 (MTTR)

🟡 운영 메트릭:
  - 배포 성공률
  - 롤백 빈도
  - 에러 패턴 분석
  - 사용자 만족도
```

---

## 2. Prometheus 메트릭 정의

### 2.1 핵심 메트릭 구현

```python
# shared/metrics.py
from prometheus_client import Counter, Histogram, Gauge, Info
from prometheus_client import start_http_server
import time
from functools import wraps
from typing import Callable, Any
import structlog

logger = structlog.get_logger(__name__)

# === 핵심 시스템 메트릭 ===

# 쿼리 처리 메트릭
query_counter = Counter(
    'k8s_ops_queries_total',
    'Total number of queries processed',
    ['agent', 'task_type', 'status']
)

query_duration = Histogram(
    'k8s_ops_query_duration_seconds',
    'Query processing duration in seconds',
    ['agent', 'task_type'],
    buckets=(0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0)
)

active_agents = Gauge(
    'k8s_ops_active_agents',
    'Number of currently active agents',
    ['agent_type']
)

# === MCP 서버 메트릭 (v2.1 신규) ===

mcp_call_counter = Counter(
    'k8s_ops_mcp_calls_total',
    'Total MCP server calls',
    ['mcp_server', 'tool_name', 'status']
)

mcp_call_duration = Histogram(
    'k8s_ops_mcp_call_duration_seconds',
    'MCP call duration in seconds',
    ['mcp_server', 'tool_name'],
    buckets=(0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0, 10.0)
)

mcp_server_health = Gauge(
    'k8s_ops_mcp_server_health',
    'MCP server health status (1=healthy, 0=unhealthy)',
    ['mcp_server']
)

# === 로그 분석 메트릭 (v2.1 신규) ===

log_analysis_counter = Counter(
    'k8s_ops_log_analysis_total',
    'Log analysis operations performed',
    ['analysis_type', 'namespace', 'status']
)

real_time_operations = Gauge(
    'k8s_ops_realtime_operations',
    'Active real-time operations count',
    ['operation_type']
)

error_patterns = Counter(
    'k8s_ops_error_patterns_total',
    'Detected error patterns from log analysis',
    ['pattern_type', 'namespace', 'severity']
)

# === 비즈니스 메트릭 ===

cost_savings = Gauge(
    'k8s_ops_cost_savings_dollars',
    'Estimated monthly cost savings in USD',
    ['optimization_type']
)

security_vulnerabilities = Gauge(
    'k8s_ops_security_vulnerabilities',
    'Number of security vulnerabilities detected',
    ['severity', 'namespace']
)

automation_rate = Gauge(
    'k8s_ops_automation_rate_percent',
    'Percentage of operations automated',
    ['category']
)

# === 시스템 정보 메트릭 ===

agent_info = Info(
    'k8s_ops_agent',
    'Agent version and configuration information'
)

system_availability = Gauge(
    'k8s_ops_system_availability_percent',
    'System availability percentage',
    []
)

# === 사용자 경험 메트릭 ===

user_satisfaction = Gauge(
    'k8s_ops_user_satisfaction_score',
    'User satisfaction score (1-10)',
    ['feedback_type']
)

query_complexity = Histogram(
    'k8s_ops_query_complexity_score',
    'Query complexity score distribution',
    ['language'],
    buckets=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10)
)
```

### 2.2 메트릭 추적 데코레이터

```python
def track_query(agent_name: str, task_type: str = "general"):
    """
    쿼리 처리를 추적하는 데코레이터
    
    Args:
        agent_name: 에이전트 이름 (master, ops, security, deployment)
        task_type: 작업 타입 (performance, cost, security, deployment)
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            # 활성 에이전트 카운터 증가
            active_agents.labels(agent_type=agent_name).inc()
            
            # 시작 시간 기록
            start_time = time.time()
            
            try:
                # 함수 실행
                result = await func(*args, **kwargs)
                
                # 성공 메트릭 기록
                query_counter.labels(
                    agent=agent_name,
                    task_type=task_type,
                    status='success'
                ).inc()
                
                logger.info(
                    "Query processed successfully",
                    agent=agent_name,
                    task_type=task_type,
                    duration=time.time() - start_time
                )
                
                return result
                
            except Exception as e:
                # 실패 메트릭 기록
                query_counter.labels(
                    agent=agent_name,
                    task_type=task_type,
                    status='error'
                ).inc()
                
                logger.error(
                    "Query processing failed",
                    agent=agent_name,
                    task_type=task_type,
                    error=str(e),
                    duration=time.time() - start_time
                )
                
                raise
                
            finally:
                # 소요 시간 기록
                duration = time.time() - start_time
                query_duration.labels(
                    agent=agent_name,
                    task_type=task_type
                ).observe(duration)
                
                # 활성 에이전트 카운터 감소
                active_agents.labels(agent_type=agent_name).dec()
                
        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            # 동기 함수용 래퍼 (동일한 로직)
            active_agents.labels(agent_type=agent_name).inc()
            start_time = time.time()
            
            try:
                result = func(*args, **kwargs)
                
                query_counter.labels(
                    agent=agent_name,
                    task_type=task_type,
                    status='success'
                ).inc()
                
                return result
                
            except Exception as e:
                query_counter.labels(
                    agent=agent_name,
                    task_type=task_type,
                    status='error'
                ).inc()
                
                raise
                
            finally:
                duration = time.time() - start_time
                query_duration.labels(
                    agent=agent_name,
                    task_type=task_type
                ).observe(duration)
                
                active_agents.labels(agent_type=agent_name).dec()
        
        # 함수 타입에 따라 적절한 래퍼 반환
        import asyncio
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    
    return decorator

def track_mcp_call(mcp_server: str, tool: str):
    """
    MCP 도구 호출을 추적하는 데코레이터 (v2.1 향상)
    
    Args:
        mcp_server: MCP 서버 이름 (kom, prometheus, fluentbit, kubernetes, kubescape)
        tool: 도구 이름
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            start_time = time.time()
            
            try:
                result = await func(*args, **kwargs)
                
                # MCP 호출 성공 메트릭
                mcp_call_counter.labels(
                    mcp_server=mcp_server,
                    tool_name=tool,
                    status='success'
                ).inc()
                
                # 서버 헬스 상태 업데이트
                mcp_server_health.labels(mcp_server=mcp_server).set(1)
                
                # 로그 분석 특별 처리 (Fluentbit MCP)
                if mcp_server == 'fluentbit-mcp':
                    log_analysis_counter.labels(
                        analysis_type=tool,
                        namespace=kwargs.get('namespace', 'default'),
                        status='success'
                    ).inc()
                
                # 실시간 작업 추적 (Kubernetes MCP)
                if mcp_server == 'kubernetes-mcp-server' and tool in ['watchResources', 'execPod']:
                    real_time_operations.labels(operation_type=tool).inc()
                
                return result
                
            except Exception as e:
                # MCP 호출 실패 메트릭
                mcp_call_counter.labels(
                    mcp_server=mcp_server,
                    tool_name=tool,
                    status='error'
                ).inc()
                
                # 서버 헬스 상태 업데이트
                mcp_server_health.labels(mcp_server=mcp_server).set(0)
                
                # 로그 분석 실패 처리
                if mcp_server == 'fluentbit-mcp':
                    log_analysis_counter.labels(
                        analysis_type=tool,
                        namespace=kwargs.get('namespace', 'default'),
                        status='error'
                    ).inc()
                
                logger.error(
                    "MCP call failed",
                    mcp_server=mcp_server,
                    tool=tool,
                    error=str(e)
                )
                
                raise
                
            finally:
                # 호출 시간 기록
                duration = time.time() - start_time
                mcp_call_duration.labels(
                    mcp_server=mcp_server,
                    tool_name=tool
                ).observe(duration)
                
        return wrapper
    return decorator

def track_error_pattern(pattern_type: str, namespace: str = "default", severity: str = "medium"):
    """
    에러 패턴을 추적하는 함수
    
    Args:
        pattern_type: 에러 패턴 타입 (crash_loop, oom_kill, network_timeout 등)
        namespace: 네임스페이스
        severity: 심각도 (low, medium, high, critical)
    """
    error_patterns.labels(
        pattern_type=pattern_type,
        namespace=namespace,
        severity=severity
    ).inc()
    
    logger.warning(
        "Error pattern detected",
        pattern_type=pattern_type,
        namespace=namespace,
        severity=severity
    )
```

### 2.3 비즈니스 메트릭 업데이트 함수

```python
def update_cost_savings(optimization_type: str, amount: float):
    """
    비용 절감 메트릭 업데이트
    
    Args:
        optimization_type: 최적화 타입 (resource_right_sizing, idle_resource_removal, 등)
        amount: 절감 금액 (USD)
    """
    cost_savings.labels(optimization_type=optimization_type).set(amount)
    
    logger.info(
        "Cost savings metric updated",
        optimization_type=optimization_type,
        amount=amount,
        currency="USD"
    )

def update_security_metrics(vulnerabilities: dict, namespace: str = "default"):
    """
    보안 취약점 메트릭 업데이트
    
    Args:
        vulnerabilities: 심각도별 취약점 수 {'critical': 2, 'high': 5, ...}
        namespace: 네임스페이스
    """
    for severity, count in vulnerabilities.items():
        security_vulnerabilities.labels(
            severity=severity,
            namespace=namespace
        ).set(count)
    
    logger.info(
        "Security metrics updated",
        vulnerabilities=vulnerabilities,
        namespace=namespace
    )

def update_automation_rate(category: str, rate: float):
    """
    자동화율 메트릭 업데이트
    
    Args:
        category: 자동화 카테고리 (incident_resolution, cost_optimization, 등)
        rate: 자동화율 (0-100)
    """
    automation_rate.labels(category=category).set(rate)
    
    logger.info(
        "Automation rate updated",
        category=category,
        rate=rate
    )

def record_user_satisfaction(feedback_type: str, score: float):
    """
    사용자 만족도 기록
    
    Args:
        feedback_type: 피드백 타입 (query_quality, response_time, overall)
        score: 만족도 점수 (1-10)
    """
    user_satisfaction.labels(feedback_type=feedback_type).set(score)
    
    logger.info(
        "User satisfaction recorded",
        feedback_type=feedback_type,
        score=score
    )

def record_query_complexity(language: str, complexity_score: int):
    """
    쿼리 복잡도 기록
    
    Args:
        language: 언어 (korean, english)
        complexity_score: 복잡도 점수 (1-10)
    """
    query_complexity.labels(language=language).observe(complexity_score)
```

---

## 3. Prometheus 서버 설정

### 3.1 메인 설정 파일

```yaml
# monitoring/prometheus/prometheus.yml
global:
  scrape_interval: 30s
  evaluation_interval: 30s
  external_labels:
    cluster: 'k8s-intelligent-ops'
    environment: 'production'
    region: 'us-east-1'

# 스크랩 설정
scrape_configs:
  # K8s Ops 애플리케이션 메트릭
  - job_name: 'k8s-ops-master'
    static_configs:
      - targets: ['k8s-ops-api:8080']
    metrics_path: /metrics
    scrape_interval: 15s
    scrape_timeout: 10s
    
  # MCP 서버 메트릭 (v2.1 신규)
  - job_name: 'mcp-servers'
    static_configs:
      - targets: 
          - 'kom-mcp-service:50051'
          - 'fluentbit-mcp-service:50052'
          - 'kubernetes-mcp-server:50053'
          - 'kubescape-mcp-service:50054'
    metrics_path: /metrics
    scrape_interval: 30s
    
  # Kubernetes API Server
  - job_name: 'kubernetes-apiservers'
    kubernetes_sd_configs:
      - role: endpoints
    scheme: https
    tls_config:
      ca_file: /var/run/secrets/kubernetes.io/serviceaccount/ca.crt
    bearer_token_file: /var/run/secrets/kubernetes.io/serviceaccount/token
    relabel_configs:
      - source_labels: [__meta_kubernetes_namespace, __meta_kubernetes_service_name, __meta_kubernetes_endpoint_port_name]
        action: keep
        regex: default;kubernetes;https
        
  # Kubernetes Nodes
  - job_name: 'kubernetes-nodes'
    kubernetes_sd_configs:
      - role: node
    scheme: https
    tls_config:
      ca_file: /var/run/secrets/kubernetes.io/serviceaccount/ca.crt
    bearer_token_file: /var/run/secrets/kubernetes.io/serviceaccount/token
    relabel_configs:
      - action: labelmap
        regex: __meta_kubernetes_node_label_(.+)
      - target_label: __address__
        replacement: kubernetes.default.svc:443
      - source_labels: [__meta_kubernetes_node_name]
        regex: (.+)
        target_label: __metrics_path__
        replacement: /api/v1/nodes/${1}/proxy/metrics
        
  # Kubernetes Pods (자동 발견)
  - job_name: 'kubernetes-pods'
    kubernetes_sd_configs:
      - role: pod
    relabel_configs:
      - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
        action: keep
        regex: true
      - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_path]
        action: replace
        target_label: __metrics_path__
        regex: (.+)
      - source_labels: [__address__, __meta_kubernetes_pod_annotation_prometheus_io_port]
        action: replace
        regex: ([^:]+)(?::\d+)?;(\d+)
        replacement: $1:$2
        target_label: __address__
      - action: labelmap
        regex: __meta_kubernetes_pod_label_(.+)
      - source_labels: [__meta_kubernetes_namespace]
        action: replace
        target_label: kubernetes_namespace
      - source_labels: [__meta_kubernetes_pod_name]
        action: replace
        target_label: kubernetes_pod_name

# 기록 규칙
recording_rules:
  - name: k8s_ops_recording_rules.yml
    
# 알림 규칙
rule_files:
  - 'alerts/*.yml'

# Alertmanager 설정
alerting:
  alertmanagers:
    - static_configs:
        - targets: ['alertmanager:9093']
      timeout: 10s
      api_version: v2

# 스토리지 설정
storage:
  tsdb:
    retention.time: 30d
    retention.size: 50GB
    wal-compression: true
```

### 3.2 기록 규칙 (Recording Rules)

```yaml
# monitoring/prometheus/recording_rules.yml
groups:
  - name: k8s_ops_aggregations
    interval: 30s
    rules:
      # 전체 시스템 성능 지표
      - record: k8s_ops:query_rate_5m
        expr: sum(rate(k8s_ops_queries_total[5m]))
        
      - record: k8s_ops:query_success_rate_5m
        expr: |
          sum(rate(k8s_ops_queries_total{status="success"}[5m])) /
          sum(rate(k8s_ops_queries_total[5m]))
          
      - record: k8s_ops:query_p95_duration_5m
        expr: |
          histogram_quantile(0.95, 
            sum(rate(k8s_ops_query_duration_seconds_bucket[5m])) by (le)
          )
          
      - record: k8s_ops:query_p99_duration_5m
        expr: |
          histogram_quantile(0.99, 
            sum(rate(k8s_ops_query_duration_seconds_bucket[5m])) by (le)
          )
      
      # 에이전트별 성능 지표
      - record: k8s_ops:agent_query_rate_5m
        expr: sum(rate(k8s_ops_queries_total[5m])) by (agent)
        
      - record: k8s_ops:agent_error_rate_5m
        expr: |
          sum(rate(k8s_ops_queries_total{status="error"}[5m])) by (agent) /
          sum(rate(k8s_ops_queries_total[5m])) by (agent)
          
      # MCP 서버 성능 지표 (v2.1)
      - record: k8s_ops:mcp_call_rate_5m
        expr: sum(rate(k8s_ops_mcp_calls_total[5m])) by (mcp_server)
        
      - record: k8s_ops:mcp_error_rate_5m
        expr: |
          sum(rate(k8s_ops_mcp_calls_total{status="error"}[5m])) by (mcp_server) /
          sum(rate(k8s_ops_mcp_calls_total[5m])) by (mcp_server)
          
      - record: k8s_ops:mcp_p95_duration_5m
        expr: |
          histogram_quantile(0.95, 
            sum(rate(k8s_ops_mcp_call_duration_seconds_bucket[5m])) by (mcp_server, le)
          )
          
      # 로그 분석 성능 지표 (v2.1)
      - record: k8s_ops:log_analysis_rate_5m
        expr: sum(rate(k8s_ops_log_analysis_total[5m])) by (analysis_type)
        
      - record: k8s_ops:error_pattern_rate_5m
        expr: sum(rate(k8s_ops_error_patterns_total[5m])) by (pattern_type)
      
      # 비즈니스 지표 집계
      - record: k8s_ops:total_cost_savings
        expr: sum(k8s_ops_cost_savings_dollars)
        
      - record: k8s_ops:total_vulnerabilities
        expr: sum(k8s_ops_security_vulnerabilities)
        
      - record: k8s_ops:critical_vulnerabilities
        expr: sum(k8s_ops_security_vulnerabilities{severity="critical"})
        
      - record: k8s_ops:avg_automation_rate
        expr: avg(k8s_ops_automation_rate_percent)
        
      # 시스템 가용성 계산
      - record: k8s_ops:system_uptime_5m
        expr: |
          (
            sum(up{job="k8s-ops-master"}) /
            count(up{job="k8s-ops-master"})
          ) * 100
```

### 3.3 메트릭 서버 시작

```python
def start_metrics_server(port: int = 8000):
    """
    Prometheus 메트릭 서버 시작
    
    Args:
        port: 메트릭 서버 포트 번호
    """
    try:
        # HTTP 서버 시작
        start_http_server(port)
        
        logger.info(
            "Prometheus metrics server started",
            port=port,
            endpoint=f"http://localhost:{port}/metrics"
        )
        
        # 기본 시스템 정보 설정
        import os
        agent_info.info({
            'version': '3.0.0',
            'environment': os.getenv('ENV', 'development'),
            'llm_provider': os.getenv('LLM_PROVIDER', 'bedrock'),
            'python_version': platform.python_version(),
            'start_time': datetime.now().isoformat()
        })
        
        # 초기 가용성 설정 (100%)
        system_availability.set(100.0)
        
        # 초기 MCP 서버 상태 설정
        mcp_servers = ['kom', 'prometheus', 'fluentbit', 'kubernetes', 'kubescape']
        for server in mcp_servers:
            mcp_server_health.labels(mcp_server=server).set(1)
        
        return True
        
    except Exception as e:
        logger.error(
            "Failed to start metrics server",
            port=port,
            error=str(e)
        )
        return False

# 메트릭 수집 헬퍼 함수
class MetricsCollector:
    """메트릭 수집 및 관리 클래스"""
    
    def __init__(self):
        self.start_time = time.time()
        
    def collect_system_metrics(self):
        """시스템 메트릭 수집"""
        import psutil
        
        # CPU 사용률
        cpu_percent = psutil.cpu_percent(interval=1)
        
        # 메모리 사용률  
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
        
        # 로그로 기록 (Prometheus는 pull 방식이므로 gauge 업데이트)
        logger.info(
            "System metrics collected",
            cpu_percent=cpu_percent,
            memory_percent=memory_percent,
            memory_used_gb=memory.used / (1024**3),
            uptime_hours=(time.time() - self.start_time) / 3600
        )
        
    def health_check(self) -> dict:
        """시스템 헬스체크 수행"""
        health_status = {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "uptime_seconds": time.time() - self.start_time,
            "metrics_endpoint": "http://localhost:8000/metrics"
        }
        
        try:
            # 메트릭 서버 확인
            import requests
            response = requests.get("http://localhost:8000/metrics", timeout=5)
            if response.status_code == 200:
                health_status["metrics_server"] = "healthy"
            else:
                health_status["metrics_server"] = "unhealthy"
                health_status["status"] = "degraded"
                
        except Exception as e:
            health_status["metrics_server"] = "unhealthy"
            health_status["metrics_error"] = str(e)
            health_status["status"] = "degraded"
            
        return health_status

# 전역 메트릭 수집기 인스턴스
metrics_collector = MetricsCollector()
```

---

## 4. 사용 예시 및 통합

### 4.1 에이전트에서의 메트릭 사용

```python
# agents/master/src/orchestrator.py
from shared.metrics import track_query, update_cost_savings, record_user_satisfaction

class MasterOrchestrator:
    def __init__(self):
        self.logger = get_logger("master_orchestrator")
        
    @track_query(agent_name="master", task_type="orchestration")
    async def process(self, user_query: str) -> str:
        """메트릭이 자동으로 추적되는 쿼리 처리"""
        
        # 쿼리 복잡도 분석
        complexity = self.analyze_query_complexity(user_query)
        language = self.detect_language(user_query)
        
        # 복잡도 메트릭 기록
        from shared.metrics import record_query_complexity
        record_query_complexity(language, complexity)
        
        # 실제 처리 로직
        result = await self._process_query(user_query)
        
        # 사용자 만족도 추정 (실제로는 피드백 기반)
        satisfaction_score = self.estimate_satisfaction(result)
        record_user_satisfaction("query_quality", satisfaction_score)
        
        return result

# agents/ops_agent/src/agent.py  
from shared.metrics import track_mcp_call, update_cost_savings

class OpsAgent:
    @track_mcp_call(mcp_server="kom", tool="list_pods")
    async def get_pod_metrics(self, namespace: str) -> dict:
        """MCP 호출이 자동으로 추적되는 메트릭 수집"""
        # 실제 MCP 호출 로직
        result = await self.mcp_client.call_tool("list_pods", {"namespace": namespace})
        return result
        
    async def analyze_cost_optimization(self, namespace: str) -> dict:
        """비용 최적화 분석 및 메트릭 업데이트"""
        analysis_result = await self._perform_cost_analysis(namespace)
        
        # 절감 가능 금액이 있다면 메트릭 업데이트
        if analysis_result.get("potential_savings", 0) > 0:
            update_cost_savings(
                optimization_type="resource_right_sizing",
                amount=analysis_result["potential_savings"]
            )
            
        return analysis_result
```

### 4.2 MCP 서버 메트릭 통합

```python
# mcp_wrappers/base_client.py
from shared.metrics import track_mcp_call, mcp_server_health

class BaseMCPClient:
    def __init__(self, server_name: str, host: str, port: int):
        self.server_name = server_name
        self.host = host
        self.port = port
        
    async def call_tool(self, tool_name: str, params: dict):
        """메트릭이 통합된 MCP 도구 호출"""
        
        @track_mcp_call(mcp_server=self.server_name, tool=tool_name)
        async def _tracked_call():
            try:
                result = await self._raw_mcp_call(tool_name, params)
                
                # 서버 헬스 상태 업데이트
                mcp_server_health.labels(mcp_server=self.server_name).set(1)
                
                return result
                
            except Exception as e:
                # 서버 헬스 상태 업데이트  
                mcp_server_health.labels(mcp_server=self.server_name).set(0)
                raise
                
        return await _tracked_call()
```

---

## 다음 단계

모니터링 설정을 완료했다면, 다음으로 로깅 시스템을 살펴보세요.

**[로깅 시스템 →](02-logging-system.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0  
- **대상 독자**: DevOps 엔지니어, SRE, 모니터링 전문가
- **필수 배경 지식**: Prometheus, 메트릭 설계, Python 데코레이터
- **예상 읽기 시간**: 20분