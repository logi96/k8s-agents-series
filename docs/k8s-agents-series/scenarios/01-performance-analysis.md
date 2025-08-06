# K8s 지능형 운영 시스템 - 성능 분석 시나리오

> **K8s 지능형 운영 시스템** - 성능 저하 대응 및 분석 시나리오  
> 실제 프로덕션 환경에서의 성능 문제 해결 과정

## 📖 문서 네비게이션

- **[성능 분석](01-performance-analysis.md)** ← 현재 문서
- [비용 최적화](02-cost-optimization.md)
- [보안 스캐닝](03-security-scanning.md)
- [배포 문제 해결](04-deployment-troubleshooting.md)
- [멀티 에이전트 협력](05-multi-agent-coordination.md)

---

## 1. 성능 분석 시나리오 개요

### 1.1 시나리오: "프로덕션 API 서버가 갑자기 느려졌어"

#### **사용자 입력**
```text
"프로덕션 API 서버가 갑자기 느려졌어. 고객들이 불만을 제기하고 있고, 
응답 시간이 평소보다 5배 이상 느려진 것 같아. 빨리 원인을 찾아서 해결해줘."
```

#### **시스템 처리 흐름**
```yaml
긴급 성능 저하 대응 워크플로우:

1. 입력 분석:
   - 자연어 처리: "성능", "느려졌어", "응답 시간"
   - 의도 분류: [PERFORMANCE, URGENT]
   - 우선순위: HIGH

2. 마스터 오케스트레이터:
   - 작업 분류: [PERFORMANCE, GENERAL]
   - 라우팅: 운영 에이전트 (긴급 모드)
   - 컨텍스트: 프로덕션 환경, API 서버

3. 운영 에이전트 실행 순서:
   a) 즉시 상태 확인 (0-30초)
   b) 리소스 사용률 분석 (30초-2분)
   c) 이상 징후 탐지 (2-5분)
   d) 근본 원인 분석 (5-10분)
   e) 해결책 제시 및 실행 (10-15분)
```

### 1.2 상세 실행 과정

#### **Step 1: 즉시 상태 확인**
```python
async def immediate_health_check(self, query: str, context: Dict):
    """즉시 상태 확인 - 30초 이내 완료"""
    
    # 1. API 서버 Pod 상태 확인
    api_pods = await self.kubernetes_client.call_tool("list_pods", {
        "namespace": "production",
        "label_selector": "app=api-server",
        "show_metrics": True
    })
    
    # 2. 기본 메트릭 수집
    current_metrics = await self.prometheus_client.call_tool("query_metrics", {
        "query": "rate(http_requests_total{service='api-server'}[5m])",
        "format_for_ai": True
    })
    
    # 3. 즉시 식별 가능한 문제 확인
    immediate_issues = []
    
    for pod in api_pods.get("data", {}).get("pods", []):
        # Pod 상태 확인
        if pod["status"] != "Running":
            immediate_issues.append(f"Pod {pod['name']} is {pod['status']}")
        
        # 재시작 횟수 확인
        if pod.get("restart_count", 0) > 0:
            immediate_issues.append(f"Pod {pod['name']} restarted {pod['restart_count']} times")
        
        # 메모리 사용률 확인
        memory_usage = pod.get("memory_usage_percent", 0)
        if memory_usage > 90:
            immediate_issues.append(f"Pod {pod['name']} high memory usage: {memory_usage}%")
    
    # 4. 응급 상황 판단
    is_emergency = any([
        len([p for p in api_pods.get("data", {}).get("pods", []) if p["status"] != "Running"]) > 0,
        any(p.get("memory_usage_percent", 0) > 95 for p in api_pods.get("data", {}).get("pods", [])),
        any(p.get("restart_count", 0) > 3 for p in api_pods.get("data", {}).get("pods", []))
    ])
    
    return {
        "immediate_issues": immediate_issues,
        "is_emergency": is_emergency,
        "pod_count": len(api_pods.get("data", {}).get("pods", [])),
        "healthy_pods": len([p for p in api_pods.get("data", {}).get("pods", []) if p["status"] == "Running"]),
        "current_metrics": current_metrics
    }
```

#### **Step 2: 리소스 사용률 분석**
```python
async def analyze_resource_usage(self, context: Dict):
    """리소스 사용률 상세 분석"""
    
    analysis_queries = {
        "cpu_usage": "rate(container_cpu_usage_seconds_total{namespace='production',pod=~'api-server.*'}[5m])",
        "memory_usage": "container_memory_working_set_bytes{namespace='production',pod=~'api-server.*'}",
        "cpu_trend": "rate(container_cpu_usage_seconds_total{namespace='production',pod=~'api-server.*'}[5m])[30m:1m]",
        "memory_trend": "container_memory_working_set_bytes{namespace='production',pod=~'api-server.*'}[30m:1m]",
        "request_rate": "rate(http_requests_total{service='api-server'}[5m])",
        "response_time": "histogram_quantile(0.95, rate(http_request_duration_seconds_bucket{service='api-server'}[5m]))",
        "error_rate": "rate(http_requests_total{service='api-server',status=~'5..'}[5m])"
    }
    
    # 병렬로 모든 메트릭 수집
    metric_results = {}
    for metric_name, query in analysis_queries.items():
        result = await self.prometheus_client.call_tool("query_range", {
            "query": query,
            "start": "-30m",
            "end": "now",
            "step": "1m",
            "analyze_trends": True
        })
        metric_results[metric_name] = result
    
    # 분석 결과 구조화
    analysis = {
        "resource_summary": self._summarize_resource_usage(metric_results),
        "trend_analysis": self._analyze_usage_trends(metric_results),
        "bottleneck_identification": self._identify_bottlenecks(metric_results),
        "capacity_analysis": self._analyze_capacity_limits(metric_results)
    }
    
    return analysis

def _summarize_resource_usage(self, metrics: Dict) -> Dict:
    """리소스 사용률 요약"""
    
    current_cpu = self._get_latest_value(metrics["cpu_usage"])
    current_memory = self._get_latest_value(metrics["memory_usage"])
    current_response_time = self._get_latest_value(metrics["response_time"])
    current_error_rate = self._get_latest_value(metrics["error_rate"])
    
    return {
        "cpu": {
            "current_percent": current_cpu * 100,
            "status": "high" if current_cpu > 0.8 else "normal" if current_cpu > 0.5 else "low"
        },
        "memory": {
            "current_bytes": current_memory,
            "current_gb": current_memory / (1024**3),
            "status": "critical" if current_memory > 3.5*(1024**3) else "high" if current_memory > 3*(1024**3) else "normal"
        },
        "performance": {
            "response_time_p95": current_response_time,
            "error_rate": current_error_rate,
            "status": "degraded" if current_response_time > 2.0 or current_error_rate > 0.01 else "normal"
        }
    }

def _analyze_usage_trends(self, metrics: Dict) -> Dict:
    """사용량 트렌드 분석"""
    
    cpu_trend = self._calculate_trend(metrics["cpu_trend"])
    memory_trend = self._calculate_trend(metrics["memory_trend"])
    
    return {
        "cpu_trend": {
            "direction": "increasing" if cpu_trend > 0.05 else "decreasing" if cpu_trend < -0.05 else "stable",
            "rate_of_change": cpu_trend,
            "prediction": "will_reach_limit" if cpu_trend > 0.1 else "stable"
        },
        "memory_trend": {
            "direction": "increasing" if memory_trend > 100*(1024**2) else "decreasing" if memory_trend < -100*(1024**2) else "stable",
            "rate_of_change": memory_trend,
            "prediction": "memory_leak_suspected" if memory_trend > 200*(1024**2) else "stable"
        }
    }
```

#### **Step 3: 이상 징후 탐지**
```python
async def detect_performance_anomalies(self, context: Dict):
    """성능 이상 징후 탐지"""
    
    # 1. 통계적 이상 탐지
    anomaly_detection = await self.prometheus_client.call_tool("detect_anomalies", {
        "lookback_minutes": 60,
        "sensitivity": "medium",
        "metrics_focus": ["cpu", "memory", "latency", "errors"]
    })
    
    # 2. 로그 기반 이상 패턴 탐지
    log_anomalies = await self.fluentbit_client.call_tool("extract_error_patterns", {
        "namespace": "production",
        "time_range": "1h",
        "severity_levels": ["error", "fatal", "critical"],
        "ai_analysis": True
    })
    
    # 3. 비즈니스 메트릭 이상 탐지
    business_anomalies = await self._detect_business_anomalies()
    
    # 4. 인프라 이벤트 상관 분석
    infrastructure_events = await self.kubernetes_client.call_tool("watch_resources", {
        "resource_type": "events",
        "namespace": "production",
        "watch_duration": 3600,  # 지난 1시간 이벤트
        "event_types": ["Warning", "Error"]
    })
    
    # 5. 종합 이상 징후 분석
    consolidated_anomalies = self._consolidate_anomalies(
        anomaly_detection,
        log_anomalies,
        business_anomalies,
        infrastructure_events
    )
    
    return {
        "anomaly_summary": {
            "total_anomalies": len(consolidated_anomalies),
            "critical_anomalies": len([a for a in consolidated_anomalies if a["severity"] == "critical"]),
            "time_window": "past_1_hour"
        },
        "anomalies": consolidated_anomalies,
        "root_cause_candidates": self._identify_root_cause_candidates(consolidated_anomalies),
        "correlation_analysis": self._analyze_anomaly_correlations(consolidated_anomalies)
    }

async def _detect_business_anomalies(self) -> List[Dict]:
    """비즈니스 메트릭 기반 이상 탐지"""
    
    business_queries = {
        "request_volume": "rate(http_requests_total{service='api-server'}[5m])",
        "success_rate": "rate(http_requests_total{service='api-server',status=~'2..'}[5m]) / rate(http_requests_total{service='api-server'}[5m])",
        "user_sessions": "active_user_sessions{service='api-server'}",
        "database_connections": "database_active_connections{service='api-server'}"
    }
    
    anomalies = []
    
    for metric_name, query in business_queries.items():
        # 현재 값과 과거 평균 비교
        current_result = await self.prometheus_client.call_tool("query_metrics", {
            "query": query,
            "format_for_ai": True
        })
        
        historical_result = await self.prometheus_client.call_tool("query_range", {
            "query": query,
            "start": "-7d",
            "end": "-1h",
            "step": "1h"
        })
        
        # 이상 여부 판단
        anomaly = self._detect_metric_anomaly(
            metric_name, current_result, historical_result
        )
        
        if anomaly:
            anomalies.append(anomaly)
    
    return anomalies
```

#### **Step 4: 근본 원인 분석**
```python
async def perform_root_cause_analysis(self, anomalies: List[Dict], context: Dict):
    """근본 원인 분석"""
    
    # 1. 로그-메트릭 상관관계 분석
    correlation_analysis = await self.fluentbit_client.call_tool("correlate_logs_metrics", {
        "namespace": "production",
        "time_range": "1h",
        "correlation_threshold": 0.7,
        "focus_metrics": ["cpu", "memory", "network", "disk"]
    })
    
    # 2. 의존성 서비스 영향 분석
    dependency_analysis = await self._analyze_dependency_impact()
    
    # 3. 배포 이력 확인
    deployment_history = await self.kubernetes_client.call_tool("collect_realtime_metrics", {
        "target_type": "namespace",
        "target_name": "production",
        "metrics": ["deployment_events", "config_changes"],
        "duration": 3600
    })
    
    # 4. 외부 요인 분석
    external_factors = await self._analyze_external_factors()
    
    # 5. AI 기반 패턴 인식
    ai_analysis = await self._ai_pattern_recognition(
        correlation_analysis, dependency_analysis, deployment_history
    )
    
    # 6. 근본 원인 후보 순위화
    root_cause_candidates = self._rank_root_cause_candidates([
        correlation_analysis.get("root_cause_candidates", []),
        dependency_analysis.get("impact_sources", []),
        deployment_history.get("recent_changes", []),
        external_factors.get("potential_causes", []),
        ai_analysis.get("pattern_matches", [])
    ])
    
    return {
        "analysis_method": "multi_dimensional_rca",
        "confidence_score": self._calculate_confidence_score(root_cause_candidates),
        "primary_cause": root_cause_candidates[0] if root_cause_candidates else None,
        "contributing_factors": root_cause_candidates[1:5],
        "evidence_summary": self._summarize_evidence(correlation_analysis, dependency_analysis),
        "recommended_actions": self._generate_action_recommendations(root_cause_candidates)
    }

async def _analyze_dependency_impact(self) -> Dict:
    """의존성 서비스 영향 분석"""
    
    dependencies = [
        {"name": "postgres-db", "type": "database"},
        {"name": "redis-cache", "type": "cache"},
        {"name": "rabbitmq", "type": "message_queue"},
        {"name": "user-service", "type": "microservice"},
        {"name": "auth-service", "type": "microservice"}
    ]
    
    impact_analysis = {
        "dependency_status": {},
        "impact_sources": [],
        "cascade_effects": []
    }
    
    for dep in dependencies:
        # 각 의존성 서비스 상태 확인
        dep_status = await self._check_dependency_health(dep)
        impact_analysis["dependency_status"][dep["name"]] = dep_status
        
        # 영향도 분석
        if dep_status["health_score"] < 0.8:
            impact_analysis["impact_sources"].append({
                "service": dep["name"],
                "impact_level": "high" if dep_status["health_score"] < 0.5 else "medium",
                "issues": dep_status["issues"],
                "recommendation": dep_status["recommendation"]
            })
    
    return impact_analysis
```

### 1.3 실제 응답 예시

#### **성능 분석 결과 응답**
```markdown
# 🚨 프로덕션 API 서버 성능 분석 결과

## 📊 현재 상태 요약
- **심각도**: HIGH (즉시 조치 필요)
- **주요 문제**: 메모리 부족으로 인한 성능 저하
- **영향 범위**: API 서버 전체 (5개 Pod 중 3개 영향)
- **예상 복구 시간**: 15-20분

## 🔍 발견된 문제점

### 1. 리소스 사용률 이상
- **메모리 사용률**: 92% (4개 Pod에서 3.8GB/4GB 사용)
- **CPU 사용률**: 95% (지난 10분간 지속적 증가)
- **Pod 재시작**: 최근 15분간 3회 발생

### 2. 성능 지표 악화
- **응답 시간 (P95)**: 5.2초 (평소 800ms)
- **에러율**: 12% (평소 0.5%)
- **처리량**: 145 req/sec (평소 450 req/sec)

### 3. 근본 원인 분석
**주요 원인 (신뢰도 85%)**:
- 10분 전 대량 트래픽 유입 (평소 대비 300% 증가)
- Java 애플리케이션 메모리 누수 의심
- OutOfMemoryError 로그 패턴 발견

**기여 요인**:
- HPA 설정 부적절 (CPU 기준 80%, 메모리 기준 없음)
- 데이터베이스 커넥션 풀 고갈
- 캐시 미스율 증가 (Redis 연결 불안정)

## ⚡ 즉시 실행 조치 (우선순위순)

### 1. 긴급 스케일링 (30초 내 실행)
```bash
kubectl scale deployment api-server --replicas=8 -n production
```
**예상 효과**: 부하 분산으로 50% 성능 개선

### 2. 메모리 제한 증가 (2분 내 실행)
```bash
kubectl patch deployment api-server -n production -p='{"spec":{"template":{"spec":{"containers":[{"name":"api-server","resources":{"limits":{"memory":"6Gi"}}}]}}}}'
```
**예상 효과**: OOM 에러 해결

### 3. 문제 Pod 순차 재시작 (5분 내 실행)
```bash
kubectl rollout restart deployment api-server -n production
```
**예상 효과**: 메모리 누수 임시 해결

### 4. 트래픽 제한 활성화 (1분 내 실행)
```bash
kubectl apply -f /configs/rate-limit-emergency.yaml
```
**예상 효과**: 부하 감소, 안정성 확보

## 📈 실시간 모니터링

다음 메트릭을 실시간으로 모니터링하겠습니다:
- 메모리 사용률 감소 추이
- 응답 시간 정상화
- 에러율 감소
- 새로운 Pod 정상 시작

## 🔧 중장기 개선 권장사항

### 1. 즉시 개선 (24시간 내)
- HPA에 메모리 기준 추가 (메모리 70% 시 스케일 아웃)
- 애플리케이션 메모리 누수 코드 리뷰
- 데이터베이스 커넥션 풀 설정 최적화

### 2. 단기 개선 (1주일 내)
- JVM 메모리 설정 최적화
- 캐싱 전략 개선 (Redis 고가용성 구성)
- 로드 테스트 시나리오 추가

### 3. 장기 개선 (1개월 내)
- 서비스 메시 도입 검토 (트래픽 관리)
- 마이크로서비스 분해 검토
- 성능 테스트 자동화 파이프라인 구축

## 📞 에스컬레이션 조건

다음 상황 발생 시 즉시 에스컬레이션:
- 10분 후에도 응답 시간 3초 이상
- 추가 서비스에서 연쇄 장애 발생
- 데이터베이스 성능 저하 감지

---
**분석 완료 시간**: 8분 32초  
**신뢰도**: 85%  
**다음 상태 확인**: 5분 후
```

### 1.4 자동 복구 시스템

#### **지능형 자동 복구**
```python
class PerformanceAutoRecovery:
    """성능 문제 자동 복구 시스템"""
    
    def __init__(self, kubernetes_client, prometheus_client):
        self.kubernetes_client = kubernetes_client
        self.prometheus_client = prometheus_client
        self.recovery_rules = self._load_recovery_rules()
        self.safety_limits = self._load_safety_limits()
    
    async def execute_auto_recovery(self, 
                                  analysis_result: Dict,
                                  user_approval: bool = False) -> Dict:
        """분석 결과를 바탕으로 자동 복구 실행"""
        
        recovery_plan = self._create_recovery_plan(analysis_result)
        
        # 안전성 검증
        safety_check = self._verify_recovery_safety(recovery_plan)
        if not safety_check["safe"]:
            return {
                "status": "blocked",
                "reason": safety_check["reason"],
                "manual_intervention_required": True
            }
        
        # 사용자 승인 필요한 작업 확인
        critical_actions = [a for a in recovery_plan["actions"] if a["requires_approval"]]
        if critical_actions and not user_approval:
            return {
                "status": "approval_required",
                "critical_actions": critical_actions,
                "auto_executable_actions": [a for a in recovery_plan["actions"] if not a["requires_approval"]]
            }
        
        # 자동 복구 실행
        recovery_results = await self._execute_recovery_actions(recovery_plan["actions"])
        
        # 복구 효과 검증
        recovery_verification = await self._verify_recovery_effectiveness(recovery_results)
        
        return {
            "status": "completed" if recovery_verification["successful"] else "partial",
            "actions_executed": len(recovery_results),
            "recovery_time": recovery_verification["total_time"],
            "effectiveness": recovery_verification["effectiveness_score"],
            "remaining_issues": recovery_verification["remaining_issues"]
        }
    
    def _create_recovery_plan(self, analysis: Dict) -> Dict:
        """분석 결과를 바탕으로 복구 계획 수립"""
        
        primary_cause = analysis.get("primary_cause", {})
        contributing_factors = analysis.get("contributing_factors", [])
        
        recovery_actions = []
        
        # 주요 원인별 복구 전략
        if primary_cause.get("type") == "memory_exhaustion":
            recovery_actions.extend([
                {
                    "action": "scale_deployment",
                    "params": {"replicas": 8, "max_replicas": 12},
                    "priority": 1,
                    "requires_approval": False,
                    "estimated_time": 30
                },
                {
                    "action": "increase_memory_limit",
                    "params": {"memory": "6Gi"},
                    "priority": 2,
                    "requires_approval": False,
                    "estimated_time": 60
                },
                {
                    "action": "restart_deployment",
                    "params": {"strategy": "rolling"},
                    "priority": 3,
                    "requires_approval": True,
                    "estimated_time": 300
                }
            ])
        
        elif primary_cause.get("type") == "cpu_exhaustion":
            recovery_actions.extend([
                {
                    "action": "scale_deployment",
                    "params": {"replicas": 6},
                    "priority": 1,
                    "requires_approval": False,
                    "estimated_time": 30
                },
                {
                    "action": "enable_cpu_throttling",
                    "params": {"cpu_limit": "2000m"},
                    "priority": 2,
                    "requires_approval": False,
                    "estimated_time": 45
                }
            ])
        
        # 기여 요인별 추가 조치
        for factor in contributing_factors:
            if factor.get("type") == "traffic_spike":
                recovery_actions.append({
                    "action": "enable_rate_limiting",
                    "params": {"rate": "200/min"},
                    "priority": 4,
                    "requires_approval": False,
                    "estimated_time": 60
                })
        
        return {
            "plan_id": f"recovery_{int(time.time())}",
            "actions": sorted(recovery_actions, key=lambda x: x["priority"]),
            "estimated_total_time": sum(a["estimated_time"] for a in recovery_actions),
            "rollback_plan": self._create_rollback_plan(recovery_actions)
        }
```

---

## 다음 단계

성능 분석 시나리오를 완료했다면, 다음으로 비용 최적화 시나리오를 살펴보세요.

**[비용 최적화 →](02-cost-optimization.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: SRE, 운영 엔지니어, 성능 전문가
- **필수 배경 지식**: Kubernetes 운영, 성능 모니터링, 문제 해결 방법론
- **예상 읽기 시간**: 18분