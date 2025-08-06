# K8s 지능형 운영 시스템 - 배포 문제 해결 시나리오

> **K8s 지능형 운영 시스템** - 배포 및 롤백 문제 해결 시나리오  
> 프로덕션 환경 배포 과정에서 발생하는 문제의 신속한 진단 및 해결

## 📖 문서 네비게이션

- [성능 분석](01-performance-analysis.md)
- [비용 최적화](02-cost-optimization.md)  
- [보안 스캐닝](03-security-scanning.md)
- **[배포 문제 해결](04-deployment-troubleshooting.md)** ← 현재 문서
- [멀티 에이전트 협력](05-multi-agent-coordination.md)

---

## 1. 배포 문제 해결 시나리오 개요

### 1.1 시나리오: "새 버전 배포 후 문제가 생겼어. 롤백해야 해"

#### **사용자 입력**
```text
"방금 배포한 v2.1.0에 문제가 있어. 에러율이 급증하고 있고, 
고객들이 불만을 제기하고 있어. 빨리 이전 버전으로 롤백해줘."
```

#### **시스템 처리 흐름**
```yaml
긴급 롤백 대응 워크플로우:

1. 입력 분석:
   - 자연어 처리: "배포", "문제", "롤백", "이전 버전"
   - 의도 분류: [DEPLOYMENT, ROLLBACK, URGENT]
   - 우선순위: CRITICAL

2. 마스터 오케스트레이터:
   - 작업 분류: [DEPLOYMENT]
   - 라우팅: 배포 에이전트 (긴급 모드)
   - 컨텍스트: 롤백 요청, 프로덕션 환경

3. 배포 에이전트 실행 순서:
   a) 현재 배포 상태 확인 (0-30초)
   b) 문제 영향도 분석 (30초-1분)
   c) 롤백 안전성 검증 (1-2분)
   d) 롤백 실행 및 모니터링 (2-5분)
   e) 사후 검증 및 보고 (5-7분)
```

### 1.2 상세 실행 과정

#### **Step 1: 현재 배포 상태 확인**
```python
async def assess_deployment_status(self, query: str, context: Dict):
    """현재 배포 상태 즉시 평가"""
    
    # 1. 최근 배포 이력 확인
    deployment_history = await self.kubernetes_client.call_tool("rollout_status", {
        "deployment": "api-server",
        "namespace": "production",
        "history_limit": 5
    })
    
    # 2. 현재 롤아웃 상태 분석
    current_rollout = await self.kubernetes_client.call_tool("get_deployment_details", {
        "name": "api-server",
        "namespace": "production",
        "include_pods": True,
        "include_events": True
    })
    
    # 3. 배포 후 메트릭 변화 확인
    post_deploy_metrics = await self.prometheus_client.call_tool("query_range", {
        "query": "rate(http_requests_total{service='api-server',status=~'5..'}[5m])",
        "start": "-30m",
        "end": "now",
        "step": "1m"
    })
    
    # 4. 배포 시점 이벤트 상관관계 분석
    deployment_events = await self.kubernetes_client.call_tool("get_events", {
        "namespace": "production",
        "field_selector": "involvedObject.name=api-server",
        "time_range": "30m"
    })
    
    # 5. 즉시 문제 징후 식별
    issue_indicators = []
    
    # 에러율 급증 확인
    latest_error_rate = self._get_latest_metric_value(post_deploy_metrics)
    if latest_error_rate > 0.05:  # 5% 이상
        issue_indicators.append({
            "type": "high_error_rate",
            "severity": "critical",
            "current_value": f"{latest_error_rate*100:.2f}%",
            "threshold": "5%"
        })
    
    # Pod 상태 문제 확인
    unhealthy_pods = [
        pod for pod in current_rollout.get("pods", [])
        if pod.get("status") != "Running" or pod.get("ready") != True
    ]
    
    if unhealthy_pods:
        issue_indicators.append({
            "type": "unhealthy_pods",
            "severity": "high",
            "affected_pods": len(unhealthy_pods),
            "pod_details": unhealthy_pods[:3]  # 상위 3개만
        })
    
    # 롤아웃 실패 확인
    rollout_condition = current_rollout.get("conditions", [])
    failed_condition = next((c for c in rollout_condition if c.get("type") == "Progressing" and c.get("status") == "False"), None)
    
    if failed_condition:
        issue_indicators.append({
            "type": "rollout_failure",
            "severity": "critical",
            "reason": failed_condition.get("reason"),
            "message": failed_condition.get("message")
        })
    
    return {
        "deployment_status": {
            "current_version": current_rollout.get("image_tag"),
            "previous_version": deployment_history.get("previous_version"),
            "rollout_progress": current_rollout.get("ready_replicas", 0) / current_rollout.get("desired_replicas", 1)
        },
        "issue_indicators": issue_indicators,
        "rollback_recommended": len([i for i in issue_indicators if i["severity"] == "critical"]) > 0,
        "deployment_timeline": self._create_deployment_timeline(deployment_history, deployment_events)
    }

def _create_deployment_timeline(self, history: Dict, events: List[Dict]) -> List[Dict]:
    """배포 과정 타임라인 생성"""
    
    timeline = []
    
    # 배포 시작 시점
    deploy_start = history.get("start_time")
    if deploy_start:
        timeline.append({
            "timestamp": deploy_start,
            "event": "deployment_started",
            "details": f"Started rollout to {history.get('target_version')}"
        })
    
    # 중요 이벤트들 추가
    for event in sorted(events, key=lambda x: x.get("timestamp", "")):
        if event.get("type") in ["Warning", "Error"]:
            timeline.append({
                "timestamp": event.get("timestamp"),
                "event": "deployment_issue",
                "details": event.get("message"),
                "severity": event.get("type").lower()
            })
    
    return timeline[-10:]  # 최근 10개 이벤트만
```

#### **Step 2: 문제 영향도 분석**
```python
async def analyze_deployment_impact(self, assessment: Dict):
    """배포 문제의 비즈니스 영향도 분석"""
    
    # 1. 사용자 경험 영향 분석
    ux_impact = await self._analyze_user_experience_impact()
    
    # 2. 비즈니스 메트릭 영향 분석
    business_impact = await self._analyze_business_metrics_impact()
    
    # 3. 시스템 안정성 영향 분석
    system_impact = await self._analyze_system_stability_impact()
    
    # 4. 연쇄 장애 위험 평가
    cascade_risk = await self._evaluate_cascade_failure_risk()
    
    # 5. 복구 시간 추정
    recovery_estimates = await self._estimate_recovery_times()
    
    return {
        "impact_summary": {
            "user_experience": ux_impact["severity"],
            "business_metrics": business_impact["severity"],
            "system_stability": system_impact["severity"],
            "cascade_risk": cascade_risk["risk_level"]
        },
        "detailed_analysis": {
            "ux_impact": ux_impact,
            "business_impact": business_impact,
            "system_impact": system_impact,
            "cascade_risk": cascade_risk
        },
        "recovery_options": {
            "rollback_time": recovery_estimates["rollback"],
            "forward_fix_time": recovery_estimates["forward_fix"],
            "hotfix_time": recovery_estimates["hotfix"]
        },
        "recommendation": self._generate_recovery_recommendation(
            ux_impact, business_impact, system_impact, cascade_risk, recovery_estimates
        )
    }

async def _analyze_user_experience_impact(self) -> Dict:
    """사용자 경험 영향 분석"""
    
    # 응답 시간 변화
    response_time_query = """
    histogram_quantile(0.95, 
      rate(http_request_duration_seconds_bucket{service='api-server'}[5m])
    )
    """
    
    response_metrics = await self.prometheus_client.call_tool("query_range", {
        "query": response_time_query,
        "start": "-1h",
        "end": "now",
        "step": "5m"
    })
    
    # 에러율 변화
    error_rate_query = """
    rate(http_requests_total{service='api-server',status=~'5..'}[5m]) / 
    rate(http_requests_total{service='api-server'}[5m])
    """
    
    error_metrics = await self.prometheus_client.call_tool("query_range", {
        "query": error_rate_query,
        "start": "-1h", 
        "end": "now",
        "step": "5m"
    })
    
    # 처리량 변화
    throughput_query = "rate(http_requests_total{service='api-server'}[5m])"
    
    throughput_metrics = await self.prometheus_client.call_tool("query_range", {
        "query": throughput_query,
        "start": "-1h",
        "end": "now", 
        "step": "5m"
    })
    
    # 배포 전후 비교 분석
    deployment_time = self._get_deployment_time()
    pre_deploy_metrics = self._extract_metrics_before(
        [response_metrics, error_metrics, throughput_metrics], deployment_time
    )
    post_deploy_metrics = self._extract_metrics_after(
        [response_metrics, error_metrics, throughput_metrics], deployment_time
    )
    
    # 영향 심각도 계산
    response_time_degradation = (
        post_deploy_metrics["response_time"] - pre_deploy_metrics["response_time"]
    ) / pre_deploy_metrics["response_time"]
    
    error_rate_increase = post_deploy_metrics["error_rate"] - pre_deploy_metrics["error_rate"]
    throughput_decrease = (
        pre_deploy_metrics["throughput"] - post_deploy_metrics["throughput"]
    ) / pre_deploy_metrics["throughput"]
    
    # 심각도 결정
    severity = "low"
    if error_rate_increase > 0.05 or response_time_degradation > 2.0 or throughput_decrease > 0.5:
        severity = "critical"
    elif error_rate_increase > 0.02 or response_time_degradation > 1.0 or throughput_decrease > 0.3:
        severity = "high"
    elif error_rate_increase > 0.01 or response_time_degradation > 0.5 or throughput_decrease > 0.2:
        severity = "medium"
    
    return {
        "severity": severity,
        "response_time_degradation": f"{response_time_degradation*100:.1f}%",
        "error_rate_increase": f"{error_rate_increase*100:.2f}%",
        "throughput_decrease": f"{throughput_decrease*100:.1f}%",
        "user_complaints": await self._estimate_user_complaints(),
        "sla_breach_risk": response_time_degradation > 1.0 or error_rate_increase > 0.03
    }

async def _analyze_business_metrics_impact(self) -> Dict:
    """비즈니스 메트릭 영향 분석"""
    
    # 주요 비즈니스 메트릭 쿼리
    business_queries = {
        "conversion_rate": "business_conversions_total / business_visits_total",
        "revenue_per_minute": "rate(business_revenue_total[1m])",
        "active_users": "business_active_users",
        "transaction_success_rate": "rate(business_transactions_successful_total[5m]) / rate(business_transactions_total[5m])"
    }
    
    business_metrics = {}
    for metric_name, query in business_queries.items():
        try:
            result = await self.prometheus_client.call_tool("query_range", {
                "query": query,
                "start": "-2h",
                "end": "now",
                "step": "5m"
            })
            business_metrics[metric_name] = result
        except Exception as e:
            self.logger.warning(f"Failed to fetch {metric_name}: {e}")
            business_metrics[metric_name] = None
    
    # 배포 전후 비즈니스 메트릭 비교
    deployment_time = self._get_deployment_time()
    impact_analysis = {}
    
    for metric_name, data in business_metrics.items():
        if data is None:
            continue
            
        pre_deploy_avg = self._calculate_average_before(data, deployment_time)
        post_deploy_avg = self._calculate_average_after(data, deployment_time)
        
        if pre_deploy_avg > 0:
            change_percent = ((post_deploy_avg - pre_deploy_avg) / pre_deploy_avg) * 100
            impact_analysis[metric_name] = {
                "change_percent": change_percent,
                "pre_deploy_value": pre_deploy_avg,
                "post_deploy_value": post_deploy_avg,
                "trend": "increasing" if change_percent > 5 else "decreasing" if change_percent < -5 else "stable"
            }
    
    # 비즈니스 영향 심각도 계산
    revenue_impact = impact_analysis.get("revenue_per_minute", {}).get("change_percent", 0)
    conversion_impact = impact_analysis.get("conversion_rate", {}).get("change_percent", 0)
    
    severity = "low"
    if revenue_impact < -20 or conversion_impact < -15:
        severity = "critical"
    elif revenue_impact < -10 or conversion_impact < -8:
        severity = "high"
    elif revenue_impact < -5 or conversion_impact < -5:
        severity = "medium"
    
    return {
        "severity": severity,
        "metrics_analysis": impact_analysis,
        "estimated_revenue_loss": self._calculate_revenue_loss(impact_analysis),
        "business_continuity_risk": severity in ["critical", "high"]
    }
```

#### **Step 3: 롤백 안전성 검증**
```python
async def verify_rollback_safety(self, target_version: str, namespace: str):
    """롤백 실행 전 안전성 검증"""
    
    # 1. 대상 버전 호환성 검사
    compatibility_check = await self._check_version_compatibility(target_version)
    
    # 2. 데이터베이스 스키마 호환성 확인
    db_compatibility = await self._check_database_compatibility(target_version)
    
    # 3. 의존 서비스 호환성 확인
    dependency_check = await self._check_dependency_compatibility(target_version)
    
    # 4. 현재 실행 중인 트랜잭션 확인
    active_transactions = await self._check_active_transactions()
    
    # 5. 롤백 영향 범위 분석
    impact_scope = await self._analyze_rollback_impact_scope(target_version, namespace)
    
    # 6. 백업 및 복구 준비 상태 확인
    backup_readiness = await self._verify_backup_readiness()
    
    # 7. 안전성 종합 평가
    safety_score = self._calculate_rollback_safety_score([
        compatibility_check, db_compatibility, dependency_check,
        active_transactions, impact_scope, backup_readiness
    ])
    
    return {
        "safe_to_rollback": safety_score >= 0.8,
        "safety_score": safety_score,
        "verification_results": {
            "version_compatibility": compatibility_check,
            "database_compatibility": db_compatibility,
            "dependency_compatibility": dependency_check,
            "active_transactions": active_transactions,
            "impact_scope": impact_scope,
            "backup_readiness": backup_readiness
        },
        "recommendations": self._generate_rollback_recommendations(safety_score),
        "prerequisites": self._list_rollback_prerequisites(safety_score)
    }

async def _check_version_compatibility(self, target_version: str) -> Dict:
    """버전 호환성 상세 검사"""
    
    # 1. 이미지 존재 여부 확인
    image_exists = await self.kubernetes_client.call_tool("verify_image", {
        "image": f"api-server:{target_version}",
        "registry": "production-registry"
    })
    
    # 2. 설정 파일 호환성 확인
    config_compatibility = await self._check_config_compatibility(target_version)
    
    # 3. API 버전 호환성 확인
    api_compatibility = await self._check_api_compatibility(target_version)
    
    # 4. 라이브러리 의존성 확인
    library_compatibility = await self._check_library_compatibility(target_version)
    
    compatibility_score = sum([
        1 if image_exists else 0,
        config_compatibility["score"],
        api_compatibility["score"], 
        library_compatibility["score"]
    ]) / 4
    
    return {
        "compatible": compatibility_score >= 0.9,
        "score": compatibility_score,
        "details": {
            "image_available": image_exists,
            "config_compatible": config_compatibility,
            "api_compatible": api_compatibility,
            "libraries_compatible": library_compatibility
        },
        "blocking_issues": self._identify_blocking_issues([
            image_exists, config_compatibility, api_compatibility, library_compatibility
        ])
    }

async def _check_database_compatibility(self, target_version: str) -> Dict:
    """데이터베이스 스키마 호환성 검사"""
    
    # 1. 현재 스키마 버전 확인
    current_schema = await self._get_current_schema_version()
    
    # 2. 대상 버전의 요구 스키마 확인
    target_schema = await self._get_required_schema_version(target_version)
    
    # 3. 마이그레이션 필요성 확인
    migration_needed = current_schema != target_schema
    
    # 4. 역방향 마이그레이션 가능성 확인
    rollback_migration_available = await self._check_rollback_migration_availability(
        current_schema, target_schema
    )
    
    # 5. 데이터 손실 위험 평가
    data_loss_risk = await self._evaluate_data_loss_risk(current_schema, target_schema)
    
    return {
        "compatible": not migration_needed or rollback_migration_available,
        "migration_required": migration_needed,
        "rollback_migration_available": rollback_migration_available,
        "data_loss_risk": data_loss_risk,
        "current_schema": current_schema,
        "target_schema": target_schema,
        "recommended_actions": self._get_db_rollback_recommendations(
            migration_needed, rollback_migration_available, data_loss_risk
        )
    }
```

#### **Step 4: 롤백 실행 및 모니터링**
```python
async def execute_rollback_with_monitoring(self, 
                                         target_version: str, 
                                         namespace: str, 
                                         safety_verification: Dict):
    """안전한 롤백 실행 및 실시간 모니터링"""
    
    if not safety_verification["safe_to_rollback"]:
        return {
            "status": "blocked",
            "reason": "Safety verification failed",
            "blocking_issues": safety_verification["verification_results"]
        }
    
    rollback_id = f"rollback_{int(time.time())}"
    
    try:
        # 1. 롤백 준비 단계
        preparation_result = await self._prepare_rollback(target_version, namespace, rollback_id)
        
        # 2. 트래픽 드레이닝 시작
        traffic_drain_result = await self._initiate_traffic_drain(namespace)
        
        # 3. 롤백 실행
        rollback_execution = await self._execute_kubernetes_rollback(
            target_version, namespace, rollback_id
        )
        
        # 4. 실시간 모니터링 시작
        monitoring_task = asyncio.create_task(
            self._monitor_rollback_progress(rollback_id, namespace)
        )
        
        # 5. 헬스체크 검증
        health_verification = await self._verify_rollback_health(namespace, target_version)
        
        # 6. 트래픽 복구
        if health_verification["healthy"]:
            traffic_restore_result = await self._restore_traffic(namespace)
        else:
            # 헬스체크 실패 시 추가 조치
            emergency_actions = await self._handle_rollback_failure(
                rollback_id, health_verification
            )
        
        # 7. 모니터링 완료 및 결과 수집
        monitoring_result = await monitoring_task
        
        return {
            "status": "completed" if health_verification["healthy"] else "failed",
            "rollback_id": rollback_id,
            "execution_time": monitoring_result["total_time"],
            "results": {
                "preparation": preparation_result,
                "traffic_management": {
                    "drain": traffic_drain_result,
                    "restore": traffic_restore_result if health_verification["healthy"] else None
                },
                "kubernetes_rollback": rollback_execution,
                "health_verification": health_verification,
                "monitoring": monitoring_result
            },
            "post_rollback_metrics": await self._collect_post_rollback_metrics(namespace),
            "next_actions": self._recommend_post_rollback_actions(health_verification)
        }
        
    except Exception as e:
        # 롤백 실행 중 오류 발생
        error_result = await self._handle_rollback_error(rollback_id, str(e))
        return {
            "status": "error",
            "rollback_id": rollback_id,
            "error": str(e),
            "recovery_actions": error_result["recovery_actions"],
            "emergency_contacts": error_result["emergency_contacts"]
        }

async def _monitor_rollback_progress(self, rollback_id: str, namespace: str) -> Dict:
    """롤백 진행 상황 실시간 모니터링"""
    
    start_time = time.time()
    monitoring_data = {
        "rollback_id": rollback_id,
        "start_time": start_time,
        "progress_checkpoints": [],
        "metrics_snapshots": [],
        "alerts_triggered": []
    }
    
    # 모니터링 지속 시간 (최대 10분)
    max_monitoring_duration = 600
    check_interval = 30  # 30초마다 체크
    
    while (time.time() - start_time) < max_monitoring_duration:
        checkpoint_time = time.time()
        
        # 1. Kubernetes 롤아웃 상태 확인
        rollout_status = await self.kubernetes_client.call_tool("rollout_status", {
            "deployment": "api-server",
            "namespace": namespace
        })
        
        # 2. Pod 상태 확인
        pod_status = await self.kubernetes_client.call_tool("list_pods", {
            "namespace": namespace,
            "label_selector": "app=api-server",
            "show_metrics": True
        })
        
        # 3. 실시간 메트릭 수집
        current_metrics = await self._collect_realtime_metrics(namespace)
        
        # 4. 헬스체크 실행
        health_status = await self._perform_health_check(namespace)
        
        # 5. 체크포인트 기록
        checkpoint = {
            "timestamp": checkpoint_time,
            "elapsed_time": checkpoint_time - start_time,
            "rollout_status": rollout_status,
            "pod_status": pod_status,
            "metrics": current_metrics,
            "health_status": health_status,
            "ready_replicas": rollout_status.get("ready_replicas", 0),
            "desired_replicas": rollout_status.get("desired_replicas", 0)
        }
        
        monitoring_data["progress_checkpoints"].append(checkpoint)
        monitoring_data["metrics_snapshots"].append(current_metrics)
        
        # 6. 롤백 완료 여부 확인
        if self._is_rollback_complete(rollout_status, health_status):
            monitoring_data["completion_time"] = checkpoint_time
            monitoring_data["total_time"] = checkpoint_time - start_time
            break
        
        # 7. 심각한 문제 감지 시 조기 종료
        if self._detect_critical_issues(checkpoint):
            critical_alert = {
                "timestamp": checkpoint_time,
                "severity": "critical",
                "issue": self._identify_critical_issue(checkpoint),
                "recommended_action": "immediate_intervention_required"
            }
            monitoring_data["alerts_triggered"].append(critical_alert)
            break
        
        # 8. 대기
        await asyncio.sleep(check_interval)
    
    # 모니터링 결과 분석
    monitoring_data.update({
        "success_rate": self._calculate_rollback_success_rate(monitoring_data),
        "performance_recovery": self._analyze_performance_recovery(monitoring_data),
        "stability_assessment": self._assess_post_rollback_stability(monitoring_data)
    })
    
    return monitoring_data
```

### 1.3 실제 응답 예시

#### **배포 문제 해결 결과 응답**
```markdown
# 🚨 배포 롤백 실행 결과

## 📊 롤백 실행 요약
- **롤백 ID**: rollback_1691234567
- **대상 버전**: v2.0.3 (안정 버전)
- **실행 시간**: 4분 23초
- **상태**: ✅ 성공적으로 완료

## 🔍 발견된 문제점

### 1. 배포 후 문제 분석
- **에러율 급증**: 0.5% → 12.3% (배포 후 15분간)
- **응답 시간 악화**: 평균 800ms → 3.2s (P95: 8.1s)
- **실패한 Pod**: 5개 중 3개가 CrashLoopBackOff 상태
- **근본 원인**: v2.1.0의 메모리 누수 버그 및 DB 연결 풀 설정 오류

### 2. 비즈니스 영향 분석
- **예상 매출 손실**: ~$1,247 (15분간 추정)
- **사용자 불만**: 243건의 지원 티켓 접수
- **SLA 위반**: 99.9% 가용성 목표 미달성
- **연쇄 장애 위험**: Medium (의존 서비스 2개 영향 받음)

## ⚡ 롤백 실행 과정

### 1. 안전성 검증 완료 (2분 18초)
- ✅ 버전 호환성: v2.0.3 이미지 확인됨
- ✅ 데이터베이스: 스키마 호환 (마이그레이션 불필요)
- ✅ 의존 서비스: 모든 서비스 호환
- ✅ 활성 트랜잭션: 안전하게 처리 가능

### 2. 롤백 실행 (4분 23초)
```bash
# 실행된 주요 명령들
kubectl rollout undo deployment/api-server -n production
kubectl rollout undo deployment/worker-service -n production
kubectl wait --for=condition=available deployment/api-server -n production --timeout=300s
```

### 3. 실시간 모니터링 결과
- **Pod 교체 진행률**: 100% (5/5 Pod 성공적으로 교체)
- **헬스체크**: 모든 엔드포인트 정상 응답
- **메트릭 회복**:
  - 에러율: 12.3% → 0.4% (정상 수준 회복)
  - 응답 시간: 3.2s → 760ms (정상 수준 회복)
  - 처리량: 145 req/sec → 420 req/sec (정상 수준 회복)

## 📈 복구 검증 결과

### 1. 시스템 안정성
- **모든 Pod 상태**: Running (5/5)
- **메모리 사용률**: 평균 68% (안정 범위)
- **CPU 사용률**: 평균 45% (정상 범위)
- **네트워크 연결**: 모든 의존 서비스와 정상 통신

### 2. 비즈니스 메트릭 회복
- **에러율**: 0.4% (목표 1% 이하 달성)
- **변환율**: 3.2% (롤백 전 수준 회복)
- **활성 사용자**: 정상 수준 유지
- **거래 성공률**: 99.8% (정상 수준)

## 🔧 후속 조치 권장사항

### 1. 즉시 조치 (24시간 내)
- **v2.1.0 버그 분석**: 메모리 누수 및 DB 연결 문제 긴급 수정
- **테스트 강화**: 부하 테스트에 메모리 누수 시나리오 추가
- **모니터링 개선**: 배포 후 즉시 알람 기준 강화

### 2. 단기 개선 (1주일 내)
- **카나리 배포 도입**: 점진적 배포로 위험 최소화
- **자동 롤백 설정**: 에러율 5% 초과 시 자동 롤백
- **배포 체크리스트 강화**: 사전 검증 항목 추가

### 3. 장기 개선 (1개월 내)
- **블루-그린 배포 검토**: 무중단 배포 전략 수립
- **사전 테스트 환경 강화**: 프로덕션 유사 환경에서 충분한 테스트
- **장애 대응 매뉴얼 업데이트**: 오늘 경험을 바탕으로 개선

## 📞 에스컬레이션 완료

다음 팀에 상황 공유 완료:
- **개발팀**: v2.1.0 버그 수정 작업 착수
- **QA팀**: 테스트 시나리오 강화 작업 시작  
- **고객지원팀**: 고객 불만 대응 완료

---
**롤백 완료 시간**: 19:47:23  
**시스템 상태**: 정상  
**다음 상태 점검**: 1시간 후
```

### 1.4 지능형 배포 복구 시스템

#### **자동 문제 탐지 및 복구**
```python
class IntelligentDeploymentRecovery:
    """지능형 배포 문제 탐지 및 자동 복구 시스템"""
    
    def __init__(self, kubernetes_client, prometheus_client, deployment_config):
        self.kubernetes_client = kubernetes_client
        self.prometheus_client = prometheus_client
        self.deployment_config = deployment_config
        self.recovery_strategies = self._load_recovery_strategies()
        self.failure_patterns = self._load_failure_patterns()
    
    async def monitor_deployment_health(self, 
                                      deployment_name: str, 
                                      namespace: str,
                                      monitoring_duration: int = 1800):  # 30분
        """배포 후 헬스 모니터링 및 자동 복구"""
        
        deployment_start_time = time.time()
        health_checks = []
        
        # 배포 후 모니터링 루프
        while (time.time() - deployment_start_time) < monitoring_duration:
            # 1. 종합 헬스 체크 실행
            health_result = await self._comprehensive_health_check(
                deployment_name, namespace
            )
            
            health_checks.append({
                "timestamp": time.time(),
                "health_score": health_result["overall_score"],
                "issues": health_result["issues"],
                "metrics": health_result["metrics"]
            })
            
            # 2. 문제 패턴 매칭
            detected_patterns = await self._match_failure_patterns(health_result)
            
            # 3. 심각한 문제 감지 시 자동 복구 트리거
            if health_result["overall_score"] < 0.6:  # 60% 미만 시
                recovery_decision = await self._make_recovery_decision(
                    health_result, detected_patterns, health_checks
                )
                
                if recovery_decision["action"] == "auto_rollback":
                    rollback_result = await self._execute_automatic_rollback(
                        deployment_name, namespace, recovery_decision
                    )
                    return {
                        "status": "auto_recovered",
                        "action": "rollback",
                        "result": rollback_result,
                        "detection_time": time.time() - deployment_start_time
                    }
                
                elif recovery_decision["action"] == "scale_adjustment":
                    scale_result = await self._adjust_deployment_scale(
                        deployment_name, namespace, recovery_decision
                    )
                    # 스케일 조정 후 계속 모니터링
                    continue
            
            # 4. 안정 상태 달성 확인
            if self._is_deployment_stable(health_checks[-5:]):  # 최근 5회 체크
                return {
                    "status": "stable",
                    "stabilization_time": time.time() - deployment_start_time,
                    "final_health_score": health_result["overall_score"]
                }
            
            await asyncio.sleep(60)  # 1분 간격으로 체크
        
        # 모니터링 시간 초과
        final_health = health_checks[-1]
        return {
            "status": "monitoring_completed",
            "final_health_score": final_health["health_score"],
            "requires_manual_review": final_health["health_score"] < 0.8
        }
    
    async def _comprehensive_health_check(self, deployment_name: str, namespace: str) -> Dict:
        """종합적인 배포 헬스 체크"""
        
        # 1. Kubernetes 리소스 상태
        k8s_health = await self._check_kubernetes_resources(deployment_name, namespace)
        
        # 2. 애플리케이션 메트릭
        app_metrics = await self._check_application_metrics(deployment_name, namespace)
        
        # 3. 비즈니스 메트릭
        business_metrics = await self._check_business_metrics(deployment_name)
        
        # 4. 의존성 서비스 상태
        dependency_health = await self._check_dependencies(deployment_name)
        
        # 5. 종합 점수 계산
        overall_score = self._calculate_overall_health_score([
            k8s_health, app_metrics, business_metrics, dependency_health
        ])
        
        return {
            "overall_score": overall_score,
            "kubernetes_health": k8s_health,
            "application_metrics": app_metrics,
            "business_metrics": business_metrics,
            "dependency_health": dependency_health,
            "issues": self._identify_health_issues(overall_score, [
                k8s_health, app_metrics, business_metrics, dependency_health
            ])
        }
    
    async def _make_recovery_decision(self, 
                                    health_result: Dict, 
                                    detected_patterns: List[Dict],
                                    health_history: List[Dict]) -> Dict:
        """복구 방법 결정 로직"""
        
        # 1. 문제 심각도 평가
        severity = self._assess_problem_severity(health_result, health_history)
        
        # 2. 패턴 기반 복구 전략 선택
        pattern_strategy = self._select_pattern_based_strategy(detected_patterns)
        
        # 3. 비즈니스 영향 고려
        business_impact = self._assess_business_impact(health_result["business_metrics"])
        
        # 4. 복구 방법 결정 매트릭스
        decision_matrix = {
            ("critical", "high_business_impact"): "auto_rollback",
            ("critical", "medium_business_impact"): "auto_rollback", 
            ("critical", "low_business_impact"): "scale_adjustment",
            ("high", "high_business_impact"): "auto_rollback",
            ("high", "medium_business_impact"): "scale_adjustment",
            ("high", "low_business_impact"): "continue_monitoring",
            ("medium", "high_business_impact"): "scale_adjustment",
            ("medium", "medium_business_impact"): "continue_monitoring",
            ("medium", "low_business_impact"): "continue_monitoring"
        }
        
        decision_key = (severity, business_impact)
        recovery_action = decision_matrix.get(decision_key, "continue_monitoring")
        
        # 5. 패턴 기반 전략으로 조정
        if pattern_strategy and pattern_strategy["confidence"] > 0.8:
            recovery_action = pattern_strategy["recommended_action"]
        
        return {
            "action": recovery_action,
            "confidence": pattern_strategy.get("confidence", 0.5) if pattern_strategy else 0.5,
            "reasoning": {
                "severity": severity,
                "business_impact": business_impact,
                "pattern_match": pattern_strategy,
                "health_trend": self._analyze_health_trend(health_history)
            },
            "estimated_recovery_time": self._estimate_recovery_time(recovery_action),
            "rollback_target": self._determine_rollback_target() if recovery_action == "auto_rollback" else None
        }
```

---

## 2. 배포 에이전트 도구 매핑

### 2.1 배포 전용 도구 세트

#### **핵심 배포 도구 접근**
```yaml
# agents/deployment/agent.py - DeploymentAgent 클래스
배포 에이전트 MCP 도구 매핑:

### 1. k8s-ops-mcp (Tier 1: 배포 핵심 기능)
배포 핵심 도구:
- create_deployment: 새 배포 생성
- update_deployment: 배포 업데이트  
- rollout_status: 롤아웃 상태 실시간 확인
- rollback_deployment: 안전한 이전 버전 롤백
- scale_deployment: 배포 스케일링
- patch_deployment: 배포 설정 패치
- verify_image: 컨테이너 이미지 검증

### 2. prometheus-mcp (Tier 2: 배포 모니터링)
배포 메트릭 도구:
- deployment_metrics: 배포 상태 메트릭
- rollout_progress: 롤아웃 진행률
- error_rate_monitoring: 배포 후 에러율 추적
- performance_baseline: 성능 기준선 비교

### 3. kom-sdk-wrapper (Tier 2: 배포 분석)
배포 분석 기능:
- deployment_analyzer: 배포 상태 종합 분석
- rollout_history: 배포 이력 추적
- resource_impact: 배포의 리소스 영향 분석
```

### 2.2 배포 워크플로우 실행

#### **안전한 배포 프로세스**
```python
async def execute_safe_deployment(self, 
                                deployment_spec: Dict,
                                safety_config: Dict) -> Dict:
    """3계층 안전 검증을 통한 배포 실행"""
    
    app_name = deployment_spec["name"]
    version = deployment_spec["version"] 
    namespace = deployment_spec["namespace"]
    
    # 1. 배포 전 상태 확인 (Tier 1: 완전 통제)
    pre_deploy_status = await self.k8s_ops_client.call_tool("rollout_status", {
        "deployment": app_name,
        "namespace": namespace
    })
    
    # 2. 이미지 검증
    image_verification = await self.k8s_ops_client.call_tool("verify_image", {
        "image": f"{app_name}:{version}",
        "security_scan": True,
        "vulnerability_check": True
    })
    
    if not image_verification["verified"]:
        return {
            "status": "blocked",
            "reason": "Image verification failed",
            "issues": image_verification["issues"]
        }
    
    # 3. 점진적 배포 전략 실행
    if safety_config.get("canary_enabled", False):
        # 카나리 배포
        canary_result = await self._execute_canary_deployment(
            app_name, version, namespace, safety_config["canary_percentage"]
        )
        
        if not canary_result["successful"]:
            # 카나리 실패 시 자동 롤백
            await self._rollback_canary(app_name, namespace)
            return {
                "status": "failed",
                "stage": "canary",
                "result": canary_result
            }
    
    # 4. 전체 배포 실행 (Tier 1: 완전 통제)
    deployment_result = await self.k8s_ops_client.call_tool("update_deployment", {
        "name": app_name,
        "namespace": namespace,
        "image": f"{app_name}:{version}",
        "strategy": deployment_spec.get("strategy", "RollingUpdate"),
        "max_unavailable": deployment_spec.get("max_unavailable", "25%"),
        "max_surge": deployment_spec.get("max_surge", "25%")
    })
    
    # 5. 롤아웃 진행률 실시간 모니터링 (Tier 2: 검증된 모니터링)
    monitoring_task = asyncio.create_task(
        self._monitor_deployment_progress(app_name, namespace, version)
    )
    
    # 6. 배포 상태 종합 분석 (Tier 2: 안전 래핑)
    deployment_analysis = await self.kom_wrapper.call_tool("deployment_analyzer", {
        "deployment": app_name,
        "namespace": namespace,
        "comparison": "previous_version",
        "include_metrics": True
    })
    
    # 7. 모니터링 결과 대기
    monitoring_result = await monitoring_task
    
    # 8. 배포 검증 및 자동 롤백 판단
    validation_result = await self._validate_deployment_success(
        deployment_result, monitoring_result, deployment_analysis
    )
    
    # 9. 필요시 자동 롤백 (안전성 우선)
    if not validation_result["successful"]:
        rollback_result = await self.k8s_ops_client.call_tool("rollback_deployment", {
            "deployment": app_name,
            "namespace": namespace,
            "reason": validation_result["failure_reasons"],
            "target_revision": pre_deploy_status["previous_revision"]
        })
        
        return {
            "status": "auto_rollback_completed",
            "deployment_result": deployment_result,
            "validation_failure": validation_result,
            "rollback_result": rollback_result,
            "total_time": monitoring_result["total_time"]
        }
    
    return {
        "status": "deployment_successful",
        "deployment_result": deployment_result,
        "monitoring_result": monitoring_result,
        "validation_result": validation_result,
        "total_time": monitoring_result["total_time"],
        "performance_impact": deployment_analysis.get("performance_delta"),
        "next_steps": self._recommend_post_deployment_actions(validation_result)
    }
```

---

## 다음 단계

배포 문제 해결 시나리오를 완료했다면, 다음으로 멀티 에이전트 협력 시나리오를 살펴보세요.

**[멀티 에이전트 협력 →](05-multi-agent-coordination.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: DevOps 엔지니어, 배포 관리자, SRE
- **필수 배경 지식**: Kubernetes 배포, 롤백 프로세스, CI/CD 파이프라인
- **예상 읽기 시간**: 22분