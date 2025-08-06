# K8s 지능형 운영 시스템 - 알림 시스템

> **K8s 지능형 운영 시스템** - Alertmanager 기반 지능형 알림 시스템  
> 다중 채널 알림, 심각도별 에스컬레이션, 자동화된 대응 체계

## 📖 문서 네비게이션

- [모니터링 설정](01-monitoring-setup.md)
- [로깅 시스템](02-logging-system.md)
- **[알림 시스템](03-alerting-system.md)** ← 현재 문서
- [성능 메트릭](04-performance-metrics.md)
- [운영 절차](05-operational-procedures.md)

---

## 1. 알림 시스템 아키텍처

### 1.1 알림 플로우

```yaml
알림 처리 플로우:

메트릭 수집:
  - Prometheus: 메트릭 기반 알림 규칙
  - Log analyzer: 로그 패턴 기반 알림
  - Health checker: 서비스 상태 모니터링
  - Custom metrics: 비즈니스 지표 알림

알림 라우팅:
  - Alertmanager: 중앙화된 알림 관리
  - 심각도별 라우팅: Critical > Warning > Info
  - 시간 기반 필터링: 업무시간/비업무시간
  - 중복 제거: 동일 알림 그룹화

알림 채널:
  - Email: 상세 정보 및 히스토리
  - Slack: 즉시 알림 및 협업
  - Webhook: 자동화된 대응 시스템
  - PagerDuty: 온콜 담당자 호출 (옵션)

자동 대응:
  - 자가 치유: 자동 복구 시도
  - 에스컬레이션: 단계적 알림 확대
  - 억제: 메인터넌스 중 알림 차단
  - 기록: 모든 알림 이벤트 로깅
```

### 1.2 알림 심각도 분류

```yaml
심각도별 알림 정책:

🔴 Critical (긴급):
  - 시스템 전체 장애
  - 데이터 손실 위험
  - 보안 침해 징후
  - 즉시 대응: 15분 이내
  - 채널: Slack + Email + PagerDuty

🟡 Warning (경고):
  - 성능 저하
  - 리소스 부족 임계점 근접
  - MCP 서버 간헐적 장애
  - 대응 시간: 1시간 이내
  - 채널: Slack + Email

🔵 Info (정보):
  - 시스템 상태 변경
  - 비용 절감 기회 발견
  - 사용량 통계 보고
  - 대응 시간: 업무시간 내
  - 채널: Email (요약)
```

---

## 2. Prometheus 알림 규칙

### 2.1 시스템 성능 알림

```yaml
# monitoring/prometheus/alerts/system_performance.yml
groups:
  - name: k8s_ops_system_performance
    interval: 30s
    rules:
      # 높은 에이전트 에러율
      - alert: HighAgentErrorRate
        expr: |
          (
            rate(k8s_ops_queries_total{status="error"}[5m]) /
            rate(k8s_ops_queries_total[5m])
          ) > 0.1
        for: 5m
        labels:
          severity: warning
          team: k8s-ops
          service: agent
        annotations:
          summary: "High error rate detected for {{ $labels.agent }} agent"
          description: |
            Agent {{ $labels.agent }} has an error rate of {{ $value | humanizePercentage }} 
            over the last 5 minutes, which exceeds the 10% threshold.
            
            Recent errors may indicate:
            - MCP server connectivity issues
            - Resource exhaustion
            - Invalid query patterns
            - Configuration problems
          runbook_url: "https://docs.company.com/k8s-ops/runbooks/high-error-rate"
          dashboard_url: "https://grafana.company.com/d/k8s-ops-main"
          
      # 심각한 에이전트 에러율
      - alert: CriticalAgentErrorRate
        expr: |
          (
            rate(k8s_ops_queries_total{status="error"}[5m]) /
            rate(k8s_ops_queries_total[5m])
          ) > 0.5
        for: 2m
        labels:
          severity: critical
          team: k8s-ops
          service: agent
          page: "yes"
        annotations:
          summary: "CRITICAL: Agent {{ $labels.agent }} failing most requests"
          description: |
            🚨 CRITICAL ALERT 🚨
            
            Agent {{ $labels.agent }} has a {{ $value | humanizePercentage }} error rate!
            
            This indicates a severe system problem requiring immediate attention.
            Check MCP server status and agent health immediately.
          
      # 느린 쿼리 응답
      - alert: SlowQueryResponse
        expr: |
          histogram_quantile(0.95, 
            rate(k8s_ops_query_duration_seconds_bucket[5m])
          ) > 10
        for: 5m
        labels:
          severity: warning
          team: k8s-ops
          service: query-processing
        annotations:
          summary: "Query response time is slow"
          description: |
            95th percentile query response time is {{ $value }}s, 
            exceeding the 10s threshold.
            
            This may impact user experience. Check for:
            - Resource constraints
            - MCP server performance
            - Query complexity increases
            - Network latency issues
            
      # 매우 느린 쿼리 응답
      - alert: VerySlowQueryResponse
        expr: |
          histogram_quantile(0.95, 
            rate(k8s_ops_query_duration_seconds_bucket[5m])
          ) > 30
        for: 2m
        labels:
          severity: critical
          team: k8s-ops
          service: query-processing
          page: "yes"
        annotations:
          summary: "CRITICAL: Query response time severely degraded"
          description: |
            🚨 SEVERE PERFORMANCE DEGRADATION 🚨
            
            95th percentile response time: {{ $value }}s (threshold: 30s)
            
            Users are experiencing significant delays. 
            Immediate investigation required.
            
      # 활성 에이전트 수 부족
      - alert: InsufficientActiveAgents
        expr: sum(k8s_ops_active_agents) < 1
        for: 1m
        labels:
          severity: critical
          team: k8s-ops
          service: orchestrator
          page: "yes"
        annotations:
          summary: "No active agents available"
          description: |
            🚨 SYSTEM DOWN 🚨
            
            No active agents are currently running!
            
            This means the system cannot process any queries.
            Check pod status and restart failed agents immediately.
```

### 2.2 MCP 서버 알림 (v2.1)

```yaml
# monitoring/prometheus/alerts/mcp_servers.yml
groups:
  - name: k8s_ops_mcp_servers
    interval: 30s
    rules:
      # MCP 서버 높은 에러율
      - alert: HighMCPServerErrorRate
        expr: |
          (
            rate(k8s_ops_mcp_calls_total{status="error"}[5m]) /
            rate(k8s_ops_mcp_calls_total[5m])
          ) > 0.15
        for: 3m
        labels:
          severity: critical
          team: k8s-ops
          service: mcp-server
          page: "yes"
        annotations:
          summary: "High error rate for {{ $labels.mcp_server }} MCP server"
          description: |
            🚨 MCP SERVER ISSUE 🚨
            
            MCP server {{ $labels.mcp_server }} has {{ $value | humanizePercentage }} error rate
            
            Tool: {{ $labels.tool_name }}
            
            This affects core system functionality. Check:
            - Server connectivity
            - Authentication/authorization
            - Resource availability
            - Configuration issues
          
      # MCP 서버 다운
      - alert: MCPServerDown
        expr: k8s_ops_mcp_server_health == 0
        for: 1m
        labels:
          severity: critical
          team: k8s-ops
          service: mcp-server
          page: "yes"
        annotations:
          summary: "MCP server {{ $labels.mcp_server }} is down"
          description: |
            🚨 MCP SERVER DOWN 🚨
            
            MCP server {{ $labels.mcp_server }} is not responding!
            
            This will cause failures for related operations.
            Check server status and restart if necessary.
            
            Affected functions depend on this server.
            
      # MCP 호출 지연
      - alert: SlowMCPCalls
        expr: |
          histogram_quantile(0.95,
            rate(k8s_ops_mcp_call_duration_seconds_bucket[5m])
          ) > 5
        for: 3m
        labels:
          severity: warning
          team: k8s-ops
          service: mcp-server
        annotations:
          summary: "Slow MCP calls to {{ $labels.mcp_server }}"
          description: |
            MCP calls to {{ $labels.mcp_server }} are taking {{ $value }}s at 95th percentile
            
            Tool: {{ $labels.tool_name }}
            Threshold: 5s
            
            This may indicate:
            - Network latency
            - Server overload
            - Resource constraints
            - Complex operations
            
      # 로그 분석 실패 (v2.1 신규)
      - alert: LogAnalysisFailures
        expr: |
          rate(k8s_ops_log_analysis_total{status="error"}[5m]) > 5
        for: 2m
        labels:
          severity: warning
          team: k8s-ops
          service: log-analysis
        annotations:
          summary: "Log analysis failures detected"
          description: |
            Log analysis is failing at {{ $value }} failures/second
            
            Namespace: {{ $labels.namespace }}
            Analysis type: {{ $labels.analysis_type }}
            
            This may affect:
            - Error pattern detection
            - Proactive monitoring
            - Automated responses
            
      # 실시간 작업 과부하 (v2.1 신규)
      - alert: RealtimeOperationsOverload
        expr: k8s_ops_realtime_operations > 50
        for: 1m
        labels:
          severity: warning
          team: k8s-ops
          service: realtime-ops
        annotations:
          summary: "Too many concurrent real-time operations"
          description: |
            {{ $value }} concurrent real-time operations detected
            
            Operation type: {{ $labels.operation_type }}
            Threshold: 50
            
            This may impact system performance.
            Consider:
            - Rate limiting
            - Resource scaling
            - Operation prioritization
```

### 2.3 비즈니스 지표 알림

```yaml
# monitoring/prometheus/alerts/business_metrics.yml
groups:
  - name: k8s_ops_business_metrics
    interval: 60s
    rules:
      # 비용 절감 기회
      - alert: SignificantCostSavingsOpportunity
        expr: sum(k8s_ops_cost_savings_dollars) > 5000
        for: 1h
        labels:
          severity: info
          team: k8s-ops
          category: cost-optimization
        annotations:
          summary: "Significant cost savings opportunity detected"
          description: |
            🎯 COST OPTIMIZATION OPPORTUNITY 🎯
            
            Potential monthly savings: ${{ $value | printf "%.0f" }}
            
            Optimization types detected:
            {{ range query "k8s_ops_cost_savings_dollars" }}
            - {{ .Labels.optimization_type }}: ${{ .Value | printf "%.0f" }}
            {{ end }}
            
            Review and approve these optimizations to realize savings.
          
      # 높은 비용 절감액 (즉시 알림)
      - alert: HighCostSavingsDetected
        expr: sum(k8s_ops_cost_savings_dollars) > 10000
        for: 5m
        labels:
          severity: warning
          team: k8s-ops
          category: cost-optimization
        annotations:
          summary: "High cost savings potential detected"
          description: |
            💰 HIGH COST SAVINGS POTENTIAL 💰
            
            Monthly savings potential: ${{ $value | printf "%.0f" }}
            
            This is unusually high and may indicate:
            - Significant resource waste
            - Misconfigured applications
            - Opportunities for major optimization
            
            Immediate review recommended.
            
      # 심각한 보안 취약점
      - alert: CriticalSecurityVulnerabilities
        expr: k8s_ops_security_vulnerabilities{severity="critical"} > 0
        for: 1m
        labels:
          severity: critical
          team: security
          service: vulnerability-scanner
          page: "yes"
        annotations:
          summary: "Critical security vulnerabilities detected"
          description: |
            🚨 CRITICAL SECURITY VULNERABILITIES 🚨
            
            {{ $value }} critical vulnerabilities found
            Namespace: {{ $labels.namespace }}
            
            IMMEDIATE ACTION REQUIRED:
            - Review vulnerability details
            - Apply security patches
            - Consider temporary isolation
            - Update security policies
            
      # 높은 수준의 보안 취약점
      - alert: HighSecurityVulnerabilities
        expr: k8s_ops_security_vulnerabilities{severity="high"} > 10
        for: 5m
        labels:
          severity: warning
          team: security
          service: vulnerability-scanner
        annotations:
          summary: "Multiple high-severity vulnerabilities detected"
          description: |
            ⚠️ HIGH SECURITY VULNERABILITIES ⚠️
            
            {{ $value }} high-severity vulnerabilities detected
            Namespace: {{ $labels.namespace }}
            
            Security review required within 24 hours.
            
      # 자동화율 저하
      - alert: LowAutomationRate
        expr: avg(k8s_ops_automation_rate_percent) < 60
        for: 30m
        labels:
          severity: warning
          team: k8s-ops
          category: automation
        annotations:
          summary: "Automation rate below target"
          description: |
            📉 AUTOMATION RATE LOW 📉
            
            Current automation rate: {{ $value | printf "%.1f" }}%
            Target: 80%
            
            Categories below target:
            {{ range query "k8s_ops_automation_rate_percent < 60" }}
            - {{ .Labels.category }}: {{ .Value | printf "%.1f" }}%
            {{ end }}
            
            Consider:
            - Adding more automation scenarios
            - Improving existing automations
            - Training team on manual processes
            
      # 시스템 가용성 저하
      - alert: SystemAvailabilityDegraded
        expr: k8s_ops_system_availability_percent < 99
        for: 5m
        labels:
          severity: warning
          team: k8s-ops
          service: system
        annotations:
          summary: "System availability below target"
          description: |
            📊 AVAILABILITY DEGRADED 📊
            
            Current availability: {{ $value | printf "%.2f" }}%
            Target: 99.9%
            
            Check for:
            - Pod restarts
            - Network issues  
            - Resource constraints
            - Configuration problems
            
      # 심각한 가용성 저하
      - alert: SystemAvailabilityCritical
        expr: k8s_ops_system_availability_percent < 95
        for: 2m
        labels:
          severity: critical
          team: k8s-ops
          service: system
          page: "yes"
        annotations:
          summary: "CRITICAL: System availability severely degraded"
          description: |
            🚨 CRITICAL AVAILABILITY ISSUE 🚨
            
            System availability: {{ $value | printf "%.2f" }}%
            
            This indicates major system problems affecting users.
            Immediate investigation and resolution required.
```

---

## 3. Alertmanager 설정

### 3.1 메인 설정 파일

```yaml
# monitoring/alertmanager/alertmanager.yml
global:
  # SMTP 설정
  smtp_smarthost: 'smtp.company.com:587'
  smtp_from: 'k8s-ops-alerts@company.com'
  smtp_auth_username: 'k8s-ops-alerts@company.com'
  smtp_auth_password_file: '/etc/alertmanager/secrets/smtp_password'
  
  # Slack 설정
  slack_api_url_file: '/etc/alertmanager/secrets/slack_webhook'
  
  # 기본 설정
  resolve_timeout: 5m
  http_config:
    tls_config:
      insecure_skip_verify: false

# 라우팅 규칙
route:
  group_by: ['alertname', 'cluster', 'service']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 12h
  receiver: 'default-receiver'
  
  routes:
    # Critical 알림 - 즉시 모든 채널
    - match:
        severity: critical
      receiver: 'critical-alerts'
      group_wait: 5s
      repeat_interval: 5m
      routes:
        # 페이징이 필요한 Critical 알림
        - match:
            page: "yes"
          receiver: 'critical-paging-alerts'
          repeat_interval: 2m
    
    # Warning 알림 - 표준 채널
    - match:
        severity: warning
      receiver: 'warning-alerts'
      group_wait: 30s
      repeat_interval: 6h
    
    # Info 알림 - 이메일만
    - match:
        severity: info
      receiver: 'info-alerts'
      group_wait: 5m
      repeat_interval: 24h
    
    # 비즈니스 메트릭 알림
    - match:
        category: cost-optimization
      receiver: 'business-alerts'
      repeat_interval: 24h
    
    # 보안 관련 알림
    - match:
        team: security
      receiver: 'security-alerts'
      group_wait: 5s
      repeat_interval: 1h
    
    # 특정 시간대 알림 (업무시간)
    - match:
        severity: warning
      active_time_intervals:
        - business-hours
      receiver: 'business-hours-alerts'
    
    # 야간/주말 알림 (Critical만)
    - match:
        severity: critical
      active_time_intervals:
        - after-hours
      receiver: 'after-hours-alerts'

# 시간 간격 정의
time_intervals:
  - name: business-hours
    time_intervals:
      - times:
          - start_time: '09:00'
            end_time: '18:00'
        weekdays: ['monday:friday']
        location: 'Asia/Seoul'
  
  - name: after-hours
    time_intervals:
      - times:
          - start_time: '18:01'
            end_time: '08:59'
        weekdays: ['monday:friday']
        location: 'Asia/Seoul'
      - weekdays: ['saturday', 'sunday']
        location: 'Asia/Seoul'

# 억제 규칙
inhibit_rules:
  # Critical 알림이 있으면 Warning 억제
  - source_match:
      severity: 'critical'
    target_match:
      severity: 'warning'
    equal: ['alertname', 'cluster', 'service']
  
  # 시스템 다운 시 관련 알림 억제
  - source_match:
      alertname: 'SystemAvailabilityCritical'
    target_match_re:
      alertname: '(SlowQueryResponse|HighAgentErrorRate)'
    equal: ['cluster']

# 수신자 설정
receivers:
  # 기본 수신자
  - name: 'default-receiver'
    email_configs:
      - to: 'k8s-ops-team@company.com'
        subject: 'K8s Ops Alert: {{ .GroupLabels.alertname }}'
        body: |
          {{ range .Alerts }}
          Alert: {{ .Annotations.summary }}
          Description: {{ .Annotations.description }}
          Labels: {{ range .Labels.SortedPairs }}{{ .Name }}={{ .Value }} {{ end }}
          {{ end }}
        headers:
          Priority: 'normal'

  # Critical 알림 - 모든 채널
  - name: 'critical-alerts'
    email_configs:
      - to: 'k8s-ops-oncall@company.com, sre-team@company.com'
        subject: '🚨 CRITICAL: {{ .GroupLabels.alertname }}'
        body: |
          🚨 CRITICAL ALERT 🚨
          
          {{ range .Alerts }}
          Summary: {{ .Annotations.summary }}
          
          Description:
          {{ .Annotations.description }}
          
          Time: {{ .StartsAt.Format "2006-01-02 15:04:05 MST" }}
          
          Labels:
          {{ range .Labels.SortedPairs }}  {{ .Name }}: {{ .Value }}
          {{ end }}
          
          {{ if .Annotations.runbook_url }}Runbook: {{ .Annotations.runbook_url }}{{ end }}
          {{ if .Annotations.dashboard_url }}Dashboard: {{ .Annotations.dashboard_url }}{{ end }}
          {{ end }}
        headers:
          Priority: 'high'
          
    slack_configs:
      - channel: '#k8s-ops-critical'
        color: 'danger'
        title: '🚨 CRITICAL: {{ .GroupLabels.alertname }}'
        text: |
          {{ range .Alerts }}
          *{{ .Annotations.summary }}*
          
          {{ .Annotations.description }}
          
          *Time:* {{ .StartsAt.Format "15:04:05 MST" }}
          {{ if .Annotations.runbook_url }}*Runbook:* {{ .Annotations.runbook_url }}{{ end }}
          {{ if .Annotations.dashboard_url }}*Dashboard:* {{ .Annotations.dashboard_url }}{{ end }}
          {{ end }}
        actions:
          - type: button
            text: 'View Dashboard'
            url: '{{ (index .Alerts 0).Annotations.dashboard_url }}'
          - type: button  
            text: 'Acknowledge'
            url: 'https://alertmanager.company.com/#/alerts'

  # Critical + Paging 알림
  - name: 'critical-paging-alerts'
    email_configs:
      - to: 'k8s-ops-oncall@company.com'
        subject: '🚨🚨🚨 PAGE: {{ .GroupLabels.alertname }}'
        body: |
          🚨🚨🚨 PAGING ALERT 🚨🚨🚨
          
          This is a CRITICAL alert requiring IMMEDIATE attention!
          
          {{ range .Alerts }}
          {{ .Annotations.summary }}
          {{ .Annotations.description }}
          {{ end }}
        headers:
          Priority: 'urgent'
          
    slack_configs:
      - channel: '#k8s-ops-critical'
        color: 'danger'
        title: '🚨🚨🚨 PAGE: {{ .GroupLabels.alertname }}'
        text: |
          @channel IMMEDIATE ATTENTION REQUIRED!
          
          {{ range .Alerts }}
          *{{ .Annotations.summary }}*
          {{ .Annotations.description }}
          {{ end }}
          
    webhook_configs:
      - url: 'http://k8s-ops-api:8080/alerts/webhook'
        send_resolved: true
        http_config:
          basic_auth:
            username: 'alertmanager'
            password_file: '/etc/alertmanager/secrets/webhook_password'

  # Warning 알림
  - name: 'warning-alerts'
    email_configs:
      - to: 'k8s-ops-team@company.com'
        subject: '⚠️ WARNING: {{ .GroupLabels.alertname }}'
        body: |
          ⚠️ WARNING ALERT ⚠️
          
          {{ range .Alerts }}
          Summary: {{ .Annotations.summary }}
          Description: {{ .Annotations.description }}
          Time: {{ .StartsAt.Format "2006-01-02 15:04:05 MST" }}
          {{ end }}
          
    slack_configs:
      - channel: '#k8s-ops-alerts'
        color: 'warning'
        title: '⚠️ WARNING: {{ .GroupLabels.alertname }}'
        text: |
          {{ range .Alerts }}
          {{ .Annotations.summary }}
          {{ .Annotations.description }}
          {{ end }}

  # Info 알림 - 이메일만
  - name: 'info-alerts'
    email_configs:
      - to: 'k8s-ops-team@company.com'
        subject: 'ℹ️ INFO: {{ .GroupLabels.alertname }}'
        body: |
          ℹ️ INFORMATION ALERT ℹ️
          
          {{ range .Alerts }}
          {{ .Annotations.summary }}
          {{ .Annotations.description }}
          {{ end }}
        headers:
          Priority: 'low'

  # 비즈니스 메트릭 알림
  - name: 'business-alerts'
    email_configs:
      - to: 'finance-team@company.com, k8s-ops-team@company.com'
        subject: '💰 Business Alert: {{ .GroupLabels.alertname }}'
        body: |
          💰 BUSINESS METRICS ALERT 💰
          
          {{ range .Alerts }}
          {{ .Annotations.summary }}
          {{ .Annotations.description }}
          {{ end }}
        
    slack_configs:
      - channel: '#cost-optimization'
        color: 'good'
        title: '💰 {{ .GroupLabels.alertname }}'
        text: |
          {{ range .Alerts }}
          {{ .Annotations.summary }}
          {{ .Annotations.description }}
          {{ end }}

  # 보안 알림
  - name: 'security-alerts'
    email_configs:
      - to: 'security-team@company.com, k8s-ops-team@company.com'
        subject: '🔒 SECURITY: {{ .GroupLabels.alertname }}'
        body: |
          🔒 SECURITY ALERT 🔒
          
          {{ range .Alerts }}
          {{ .Annotations.summary }}
          {{ .Annotations.description }}
          {{ end }}
          
    slack_configs:
      - channel: '#security-alerts'
        color: 'danger'
        title: '🔒 SECURITY: {{ .GroupLabels.alertname }}'
        text: |
          {{ range .Alerts }}
          *{{ .Annotations.summary }}*
          {{ .Annotations.description }}
          {{ end }}

  # 업무시간 알림
  - name: 'business-hours-alerts'
    email_configs:
      - to: 'k8s-ops-team@company.com'
        subject: 'K8s Ops Alert (Business Hours): {{ .GroupLabels.alertname }}'
        body: |
          Business Hours Alert
          
          {{ range .Alerts }}
          {{ .Annotations.summary }}
          {{ .Annotations.description }}
          {{ end }}
          
    slack_configs:
      - channel: '#k8s-ops-alerts'
        title: '{{ .GroupLabels.alertname }} (Business Hours)'
        text: |
          {{ range .Alerts }}
          {{ .Annotations.summary }}
          {{ end }}

  # 야간/주말 알림 (Critical만)
  - name: 'after-hours-alerts'
    email_configs:
      - to: 'k8s-ops-oncall@company.com'
        subject: '🌙 After Hours CRITICAL: {{ .GroupLabels.alertname }}'
        body: |
          🌙 AFTER HOURS CRITICAL ALERT 🌙
          
          {{ range .Alerts }}
          {{ .Annotations.summary }}
          {{ .Annotations.description }}
          {{ end }}
          
    slack_configs:
      - channel: '#k8s-ops-oncall'
        color: 'danger'
        title: '🌙 After Hours CRITICAL: {{ .GroupLabels.alertname }}'
        text: |
          @channel After hours critical alert!
          
          {{ range .Alerts }}
          {{ .Annotations.summary }}
          {{ end }}
```

---

## 4. 웹훅 기반 자동 대응

### 4.1 알림 웹훅 핸들러

```python
# interfaces/api/alert_webhook.py
from fastapi import APIRouter, Request, HTTPException, Depends
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from shared.logging import get_logger
from shared.metrics import track_error_pattern
from typing import Dict, List
import secrets
import asyncio

router = APIRouter()
security = HTTPBasic()
logger = get_logger("alert_webhook")

def verify_webhook_auth(credentials: HTTPBasicCredentials = Depends(security)):
    """웹훅 인증 검증"""
    correct_username = secrets.compare_digest(credentials.username, "alertmanager")
    correct_password = secrets.compare_digest(credentials.password, "webhook_secret_password")
    
    if not (correct_username and correct_password):
        raise HTTPException(
            status_code=401,
            detail="Invalid webhook credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials

class AlertWebhookHandler:
    """알림 웹훅 처리 및 자동 대응"""
    
    def __init__(self):
        self.logger = get_logger("alert_webhook_handler")
        
        # 자동 대응 규칙 정의
        self.auto_response_rules = {
            "HighAgentErrorRate": self.handle_agent_errors,
            "MCPServerDown": self.handle_mcp_server_down,
            "SlowQueryResponse": self.handle_slow_queries,
            "CriticalSecurityVulnerabilities": self.handle_security_vulnerabilities,
            "SignificantCostSavingsOpportunity": self.handle_cost_optimization,
            "RealtimeOperationsOverload": self.handle_operations_overload
        }
    
    async def process_alert(self, alert_data: Dict) -> Dict:
        """알림 처리 및 자동 대응"""
        
        alerts = alert_data.get("alerts", [])
        
        self.logger.info(
            "Processing webhook alert",
            alert_count=len(alerts),
            group_key=alert_data.get("groupKey", "unknown")
        )
        
        responses = []
        
        for alert in alerts:
            alert_name = alert.get("labels", {}).get("alertname", "unknown")
            status = alert.get("status", "unknown")
            
            alert_logger = self.logger.bind(
                alert_name=alert_name,
                status=status,
                severity=alert.get("labels", {}).get("severity", "unknown")
            )
            
            alert_logger.info(
                "Processing individual alert",
                summary=alert.get("annotations", {}).get("summary", "")
            )
            
            try:
                # 자동 대응 규칙 확인
                if alert_name in self.auto_response_rules:
                    response = await self.auto_response_rules[alert_name](alert)
                    responses.append(response)
                    
                    alert_logger.info(
                        "Auto-response executed",
                        response_action=response.get("action", "unknown"),
                        success=response.get("success", False)
                    )
                else:
                    # 기본 처리 (로깅만)
                    response = await self.default_alert_handler(alert)
                    responses.append(response)
                    
                    alert_logger.info("Alert logged (no auto-response rule)")
                
            except Exception as e:
                alert_logger.error(
                    "Alert processing failed",
                    error=str(e),
                    error_type=type(e).__name__
                )
                
                responses.append({
                    "alert_name": alert_name,
                    "success": False,
                    "error": str(e)
                })
        
        return {
            "processed": len(responses),
            "responses": responses,
            "status": "completed"
        }
    
    async def handle_agent_errors(self, alert: Dict) -> Dict:
        """에이전트 에러율 높음 대응"""
        
        labels = alert.get("labels", {})
        agent = labels.get("agent", "unknown")
        
        self.logger.info(
            "Handling agent error rate alert",
            agent=agent
        )
        
        try:
            # 1. 에이전트 상태 확인
            agent_status = await self._check_agent_health(agent)
            
            # 2. MCP 서버 연결 상태 확인
            mcp_status = await self._check_mcp_connectivity()
            
            # 3. 필요시 에이전트 재시작
            restart_needed = agent_status.get("restart_needed", False)
            if restart_needed:
                restart_result = await self._restart_agent(agent)
                
                self.logger.info(
                    "Agent restart attempted",
                    agent=agent,
                    success=restart_result.get("success", False)
                )
            
            return {
                "alert_name": "HighAgentErrorRate",
                "agent": agent,
                "action": "health_check_and_restart" if restart_needed else "health_check",
                "success": True,
                "details": {
                    "agent_status": agent_status,
                    "mcp_status": mcp_status,
                    "restart_performed": restart_needed
                }
            }
            
        except Exception as e:
            return {
                "alert_name": "HighAgentErrorRate", 
                "agent": agent,
                "action": "error_handling",
                "success": False,
                "error": str(e)
            }
    
    async def handle_mcp_server_down(self, alert: Dict) -> Dict:
        """MCP 서버 다운 대응"""
        
        labels = alert.get("labels", {})
        mcp_server = labels.get("mcp_server", "unknown")
        
        self.logger.info(
            "Handling MCP server down alert",
            mcp_server=mcp_server
        )
        
        try:
            # 1. 서버 재시작 시도
            restart_result = await self._restart_mcp_server(mcp_server)
            
            # 2. 연결 상태 재확인
            await asyncio.sleep(10)  # 재시작 대기
            health_status = await self._check_mcp_server_health(mcp_server)
            
            success = restart_result.get("success", False) and health_status.get("healthy", False)
            
            self.logger.info(
                "MCP server restart completed",
                mcp_server=mcp_server,
                restart_success=restart_result.get("success", False),
                health_check_success=health_status.get("healthy", False),
                overall_success=success
            )
            
            return {
                "alert_name": "MCPServerDown",
                "mcp_server": mcp_server,
                "action": "restart_and_verify",
                "success": success,
                "details": {
                    "restart_result": restart_result,
                    "health_status": health_status
                }
            }
            
        except Exception as e:
            return {
                "alert_name": "MCPServerDown",
                "mcp_server": mcp_server,
                "action": "restart_attempt",
                "success": False,
                "error": str(e)
            }
    
    async def handle_slow_queries(self, alert: Dict) -> Dict:
        """느린 쿼리 대응"""
        
        self.logger.info("Handling slow query alert")
        
        try:
            # 1. 현재 시스템 리소스 확인
            resource_status = await self._check_system_resources()
            
            # 2. 활성 쿼리 수 확인
            active_queries = await self._get_active_query_count()
            
            # 3. 필요시 스케일 아웃
            scale_needed = (
                resource_status.get("cpu_high", False) or 
                resource_status.get("memory_high", False) or
                active_queries > 20
            )
            
            if scale_needed:
                scale_result = await self._scale_up_agents()
                
                self.logger.info(
                    "Auto-scaling triggered",
                    reason="slow_queries",
                    scale_success=scale_result.get("success", False)
                )
            
            return {
                "alert_name": "SlowQueryResponse",
                "action": "scale_up" if scale_needed else "monitor",
                "success": True,
                "details": {
                    "resource_status": resource_status,
                    "active_queries": active_queries,
                    "scaling_performed": scale_needed,
                    "scale_result": scale_result if scale_needed else None
                }
            }
            
        except Exception as e:
            return {
                "alert_name": "SlowQueryResponse",
                "action": "monitoring",
                "success": False,
                "error": str(e)
            }
    
    async def handle_security_vulnerabilities(self, alert: Dict) -> Dict:
        """보안 취약점 대응"""
        
        labels = alert.get("labels", {})
        namespace = labels.get("namespace", "default")
        
        self.logger.warning(
            "Handling security vulnerability alert",
            namespace=namespace,
            severity="critical"
        )
        
        try:
            # 1. 상세 취약점 정보 수집
            vuln_details = await self._get_vulnerability_details(namespace)
            
            # 2. 자동 격리 고려 (매우 심각한 경우)
            critical_vulns = vuln_details.get("critical_count", 0)
            
            if critical_vulns > 5:  # 임계값
                isolation_result = await self._isolate_vulnerable_workloads(namespace)
                
                self.logger.critical(
                    "Automatic workload isolation performed",
                    namespace=namespace,
                    critical_vulns=critical_vulns,
                    isolation_success=isolation_result.get("success", False)
                )
            
            # 3. 보안 팀 알림 강화
            await self._send_security_escalation(vuln_details)
            
            return {
                "alert_name": "CriticalSecurityVulnerabilities",
                "namespace": namespace,
                "action": "isolation" if critical_vulns > 5 else "escalation",
                "success": True,
                "details": {
                    "vulnerability_details": vuln_details,
                    "isolation_performed": critical_vulns > 5
                }
            }
            
        except Exception as e:
            return {
                "alert_name": "CriticalSecurityVulnerabilities",
                "namespace": namespace,
                "action": "error_handling",
                "success": False,
                "error": str(e)
            }
    
    async def handle_cost_optimization(self, alert: Dict) -> Dict:
        """비용 최적화 기회 대응"""
        
        self.logger.info("Handling cost optimization opportunity")
        
        try:
            # 1. 최적화 기회 상세 분석
            cost_analysis = await self._analyze_cost_opportunities()
            
            # 2. 안전한 자동 최적화 적용
            safe_optimizations = [
                opt for opt in cost_analysis.get("opportunities", [])
                if opt.get("risk_level", "high") == "low"
            ]
            
            applied_optimizations = []
            for optimization in safe_optimizations:
                result = await self._apply_cost_optimization(optimization)
                if result.get("success", False):
                    applied_optimizations.append(optimization)
            
            self.logger.info(
                "Auto cost optimizations applied",
                total_opportunities=len(cost_analysis.get("opportunities", [])),
                safe_opportunities=len(safe_optimizations),
                applied_count=len(applied_optimizations)
            )
            
            return {
                "alert_name": "SignificantCostSavingsOpportunity",
                "action": "auto_optimization",
                "success": True,
                "details": {
                    "cost_analysis": cost_analysis,
                    "applied_optimizations": applied_optimizations,
                    "estimated_savings": sum(
                        opt.get("monthly_savings", 0) 
                        for opt in applied_optimizations
                    )
                }
            }
            
        except Exception as e:
            return {
                "alert_name": "SignificantCostSavingsOpportunity",
                "action": "analysis",
                "success": False,
                "error": str(e)
            }
    
    async def handle_operations_overload(self, alert: Dict) -> Dict:
        """실시간 작업 과부하 대응"""
        
        labels = alert.get("labels", {})
        operation_type = labels.get("operation_type", "unknown")
        
        self.logger.warning(
            "Handling operations overload",
            operation_type=operation_type
        )
        
        try:
            # 1. 현재 작업 큐 상태 확인
            queue_status = await self._check_operation_queues()
            
            # 2. 우선순위 기반 작업 제한
            throttle_result = await self._throttle_operations(operation_type)
            
            # 3. 추가 워커 스케일 아웃
            scale_result = await self._scale_operation_workers()
            
            self.logger.info(
                "Operations overload handled",
                throttling_applied=throttle_result.get("success", False),
                scaling_applied=scale_result.get("success", False)
            )
            
            return {
                "alert_name": "RealtimeOperationsOverload",
                "operation_type": operation_type,
                "action": "throttle_and_scale",
                "success": True,
                "details": {
                    "queue_status": queue_status,
                    "throttle_result": throttle_result,
                    "scale_result": scale_result
                }
            }
            
        except Exception as e:
            return {
                "alert_name": "RealtimeOperationsOverload",
                "operation_type": operation_type,
                "action": "error_handling",
                "success": False,
                "error": str(e)
            }
    
    async def default_alert_handler(self, alert: Dict) -> Dict:
        """기본 알림 처리 (로깅만)"""
        
        alert_name = alert.get("labels", {}).get("alertname", "unknown")
        
        self.logger.info(
            "Default alert handler",
            alert_name=alert_name,
            summary=alert.get("annotations", {}).get("summary", "")
        )
        
        return {
            "alert_name": alert_name,
            "action": "logged",
            "success": True
        }
    
    # 헬퍼 메서드들 (실제 구현에서는 Kubernetes API, MCP 클라이언트 등 사용)
    async def _check_agent_health(self, agent: str) -> Dict:
        """에이전트 헬스 체크"""
        # 실제 구현: Kubernetes API 호출
        return {"healthy": True, "restart_needed": False}
    
    async def _check_mcp_connectivity(self) -> Dict:
        """MCP 서버 연결성 체크"""
        return {"all_healthy": True, "failed_servers": []}
    
    async def _restart_agent(self, agent: str) -> Dict:
        """에이전트 재시작"""
        return {"success": True, "restarted_at": "2025-08-03T10:00:00Z"}
    
    async def _restart_mcp_server(self, mcp_server: str) -> Dict:
        """MCP 서버 재시작"""
        return {"success": True, "restarted_at": "2025-08-03T10:00:00Z"}
    
    async def _check_mcp_server_health(self, mcp_server: str) -> Dict:
        """MCP 서버 헬스 체크"""
        return {"healthy": True}
    
    async def _check_system_resources(self) -> Dict:
        """시스템 리소스 확인"""
        return {"cpu_high": False, "memory_high": False}
    
    async def _get_active_query_count(self) -> int:
        """활성 쿼리 수 확인"""
        return 10
    
    async def _scale_up_agents(self) -> Dict:
        """에이전트 스케일 업"""
        return {"success": True, "new_replicas": 3}
    
    async def _get_vulnerability_details(self, namespace: str) -> Dict:
        """취약점 상세 정보"""
        return {"critical_count": 2, "high_count": 5}
    
    async def _isolate_vulnerable_workloads(self, namespace: str) -> Dict:
        """취약한 워크로드 격리"""
        return {"success": True, "isolated_workloads": ["app-1", "app-2"]}
    
    async def _send_security_escalation(self, vuln_details: Dict) -> None:
        """보안 팀 에스컬레이션"""
        pass
    
    async def _analyze_cost_opportunities(self) -> Dict:
        """비용 최적화 기회 분석"""
        return {"opportunities": []}
    
    async def _apply_cost_optimization(self, optimization: Dict) -> Dict:
        """비용 최적화 적용"""
        return {"success": True}
    
    async def _check_operation_queues(self) -> Dict:
        """작업 큐 상태 확인"""
        return {"queue_length": 45, "processing_rate": 10}
    
    async def _throttle_operations(self, operation_type: str) -> Dict:
        """작업 쓰로틀링"""
        return {"success": True, "throttle_rate": 0.5}
    
    async def _scale_operation_workers(self) -> Dict:
        """작업 워커 스케일링"""
        return {"success": True, "worker_count": 5}

# 전역 핸들러 인스턴스
alert_handler = AlertWebhookHandler()

@router.post("/webhook")
async def handle_alert_webhook(
    request: Request,
    credentials: HTTPBasicCredentials = Depends(verify_webhook_auth)
):
    """알림 웹훅 엔드포인트"""
    
    try:
        alert_data = await request.json()
        
        logger.info(
            "Received alert webhook",
            receiver=alert_data.get("receiver", "unknown"),
            status=alert_data.get("status", "unknown"),
            alerts_count=len(alert_data.get("alerts", []))
        )
        
        # 알림 처리
        result = await alert_handler.process_alert(alert_data)
        
        logger.info(
            "Alert webhook processed",
            processed_count=result.get("processed", 0),
            status=result.get("status", "unknown")
        )
        
        return result
        
    except Exception as e:
        logger.error(
            "Alert webhook processing failed",
            error=str(e),
            error_type=type(e).__name__
        )
        
        raise HTTPException(
            status_code=500,
            detail=f"Alert processing failed: {str(e)}"
        )
```

---

## 다음 단계

알림 시스템을 완료했다면, 다음으로 성능 메트릭을 살펴보세요.

**[성능 메트릭 →](04-performance-metrics.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: DevOps 엔지니어, SRE, 시스템 관리자
- **필수 배경 지식**: Alertmanager, Prometheus 알림 규칙, 웹훅
- **예상 읽기 시간**: 30분