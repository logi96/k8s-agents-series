# K8s 지능형 운영 시스템 - 보안 스캐닝 시나리오

> **K8s 지능형 운영 시스템** - 보안 취약점 스캐닝 및 대응 시나리오  
> 실제 프로덕션 환경에서의 보안 위협 탐지 및 해결 과정

## 📖 문서 네비게이션

- [성능 분석](01-performance-analysis.md)
- [비용 최적화](02-cost-optimization.md)
- **[보안 스캐닝](03-security-scanning.md)** ← 현재 문서
- [배포 문제 해결](04-deployment-troubleshooting.md)
- [멀티 에이전트 협력](05-multi-agent-coordination.md)

---

## 3. 보안 스캐닝 시나리오 개요

### 3.1 시나리오: "컨테이너 이미지 보안 검사를 해주세요"

#### **사용자 입력**
```text
"새로운 컨테이너 이미지를 프로덕션에 배포하기 전에 보안 검사를 해주세요. 
최근에 보안 취약점이 많이 발견되고 있어서 걱정이에요. 
전체 클러스터의 보안 상태도 함께 확인해주세요."
```

#### **시스템 처리 흐름**
```yaml
보안 스캐닝 워크플로우:

1. 입력 분석:
   - 자연어 처리: "보안 검사", "취약점", "보안 상태"
   - 의도 분류: [SECURITY_SCAN, VULNERABILITY_CHECK]
   - 우선순위: HIGH

2. 마스터 오케스트레이터:
   - 작업 분류: [SECURITY, COMPLIANCE]
   - 라우팅: 보안 에이전트 (종합 스캔 모드)
   - 컨텍스트: 전체 클러스터, 신규 이미지

3. 보안 에이전트 실행 순서:
   a) 이미지 취약점 스캔 (0-3분)
   b) 클러스터 보안 정책 검사 (3-6분)
   c) 런타임 보안 분석 (6-10분)
   d) 컴플라이언스 검증 (10-13분)
   e) 보안 권장사항 생성 (13-15분)
```

### 3.2 상세 실행 과정

#### **Step 1: 이미지 취약점 스캔**
```python
async def comprehensive_image_scan(self, image_references: List[str]):
    """종합 이미지 보안 스캔"""
    
    scan_results = {
        "scan_summary": {},
        "vulnerability_analysis": {},
        "security_compliance": {},
        "risk_assessment": {},
        "remediation_plan": {}
    }
    
    # 1. 모든 이미지에 대한 병렬 스캔
    scan_tasks = []
    for image_ref in image_references:
        scan_tasks.append(self._scan_single_image(image_ref))
    
    individual_scans = await asyncio.gather(*scan_tasks, return_exceptions=True)
    
    # 2. 스캔 결과 통합 분석
    consolidated_vulnerabilities = self._consolidate_vulnerabilities(individual_scans)
    
    # 3. 보안 등급 평가
    security_rating = self._calculate_security_rating(consolidated_vulnerabilities)
    
    # 4. 위험도 우선순위 분석
    risk_prioritization = self._prioritize_security_risks(consolidated_vulnerabilities)
    
    scan_results.update({
        "scan_summary": {
            "total_images_scanned": len(image_references),
            "scan_duration": sum(scan.get("scan_time", 0) for scan in individual_scans if isinstance(scan, dict)),
            "overall_security_rating": security_rating,
            "critical_vulnerabilities": len([v for v in consolidated_vulnerabilities if v["severity"] == "CRITICAL"]),
            "high_vulnerabilities": len([v for v in consolidated_vulnerabilities if v["severity"] == "HIGH"]),
            "compliance_status": "COMPLIANT" if security_rating >= 85 else "NON_COMPLIANT"
        },
        "vulnerability_analysis": consolidated_vulnerabilities,
        "risk_assessment": risk_prioritization
    })
    
    return scan_results

async def _scan_single_image(self, image_reference: str) -> Dict:
    """단일 이미지 상세 스캔"""
    
    scan_result = {
        "image": image_reference,
        "scan_timestamp": datetime.now().isoformat(),
        "vulnerabilities": [],
        "misconfigurations": [],
        "secrets": [],
        "licenses": [],
        "scan_metadata": {}
    }
    
    try:
        # Kubescape를 사용한 종합 스캔
        kubescape_result = await self.kubescape_client.call_tool("scan_image", {
            "image": image_reference,
            "severity": ["UNKNOWN", "LOW", "MEDIUM", "HIGH", "CRITICAL"],
            "scan_types": ["vuln", "config", "secret", "license"],
            "format_for_ai": True
        })
        
        if kubescape_result.get("success"):
            scan_data = json.loads(kubescape_result["content"][0]["text"])
            
            # 취약점 정보 추출
            scan_result["vulnerabilities"] = self._process_vulnerabilities(
                scan_data.get("vulnerabilities", [])
            )
            
            # 설정 오류 정보 추출
            scan_result["misconfigurations"] = self._process_misconfigurations(
                scan_data.get("misconfigurations", [])
            )
            
            # 시크릿 정보 추출
            scan_result["secrets"] = self._process_secrets(
                scan_data.get("secrets", [])
            )
            
            # 라이센스 정보 추출
            scan_result["licenses"] = self._process_licenses(
                scan_data.get("licenses", [])
            )
            
            # 메타데이터 설정
            scan_result["scan_metadata"] = {
                "scan_duration": scan_data.get("scan_time", 0),
                "database_version": scan_data.get("database_version"),
                "scanner_version": scan_data.get("scanner_version")
            }
        
        # 추가 보안 분석
        additional_analysis = await self._perform_additional_security_analysis(image_reference)
        scan_result.update(additional_analysis)
        
        return scan_result
        
    except Exception as e:
        return {
            "image": image_reference,
            "scan_error": str(e),
            "scan_status": "failed"
        }

def _process_vulnerabilities(self, vulnerabilities: List[Dict]) -> List[Dict]:
    """취약점 정보 처리 및 강화"""
    
    processed_vulns = []
    
    for vuln in vulnerabilities:
        processed_vuln = {
            "id": vuln.get("id"),
            "package": vuln.get("package"),
            "version": vuln.get("version"),
            "fixed_version": vuln.get("fixed_version"),
            "severity": vuln.get("severity"),
            "title": vuln.get("title"),
            "description": vuln.get("description", "")[:200],
            "cvss_score": vuln.get("cvss_score"),
            "published_date": vuln.get("published_date"),
            "references": vuln.get("references", [])[:3],
            
            # 강화된 분석 정보
            "exploitability": self._assess_exploitability(vuln),
            "business_impact": self._assess_business_impact(vuln),
            "remediation_effort": self._assess_remediation_effort(vuln),
            "priority_score": self._calculate_vulnerability_priority(vuln)
        }
        
        processed_vulns.append(processed_vuln)
    
    # 우선순위순으로 정렬
    return sorted(processed_vulns, key=lambda x: x["priority_score"], reverse=True)

def _assess_exploitability(self, vulnerability: Dict) -> Dict:
    """취약점 악용 가능성 평가"""
    
    cvss_score = vulnerability.get("cvss_score", 0)
    severity = vulnerability.get("severity", "UNKNOWN")
    
    # 공개된 익스플로잇 존재 여부 확인
    exploit_exists = self._check_public_exploits(vulnerability.get("id"))
    
    # 네트워크 접근성 평가
    network_accessible = self._assess_network_accessibility(vulnerability)
    
    exploitability = {
        "level": "LOW",
        "factors": [],
        "mitigation_urgency": "LOW"
    }
    
    if cvss_score >= 9.0 or severity == "CRITICAL":
        exploitability["level"] = "HIGH"
        exploitability["factors"].append("high_cvss_score")
        
    if exploit_exists:
        exploitability["level"] = "HIGH"
        exploitability["factors"].append("public_exploit_available")
        
    if network_accessible:
        exploitability["factors"].append("network_accessible")
        
    # 완화 긴급도 설정
    if exploitability["level"] == "HIGH":
        exploitability["mitigation_urgency"] = "IMMEDIATE"
    elif len(exploitability["factors"]) >= 2:
        exploitability["mitigation_urgency"] = "HIGH"
    
    return exploitability
```

#### **Step 2: 클러스터 보안 정책 검사**
```python
async def cluster_security_audit(self, namespace_filter: Optional[str] = None):
    """클러스터 보안 정책 종합 검사"""
    
    audit_results = {
        "policy_compliance": {},
        "rbac_analysis": {},
        "network_security": {},
        "pod_security": {},
        "secrets_management": {},
        "overall_score": 0
    }
    
    # 1. RBAC 정책 분석
    rbac_analysis = await self._audit_rbac_policies(namespace_filter)
    audit_results["rbac_analysis"] = rbac_analysis
    
    # 2. 네트워크 정책 검증
    network_analysis = await self._audit_network_policies(namespace_filter)
    audit_results["network_security"] = network_analysis
    
    # 3. Pod 보안 컨텍스트 검사
    pod_security = await self._audit_pod_security_contexts(namespace_filter)
    audit_results["pod_security"] = pod_security
    
    # 4. 시크릿 관리 검증
    secrets_analysis = await self._audit_secrets_management(namespace_filter)
    audit_results["secrets_management"] = secrets_analysis
    
    # 5. 컴플라이언스 프레임워크 검증
    compliance_check = await self._check_compliance_frameworks()
    audit_results["policy_compliance"] = compliance_check
    
    # 6. 전체 보안 점수 계산
    audit_results["overall_score"] = self._calculate_security_score(audit_results)
    
    return audit_results

async def _audit_rbac_policies(self, namespace_filter: Optional[str]) -> Dict:
    """RBAC 정책 감사"""
    
    rbac_audit = {
        "overprivileged_accounts": [],
        "unused_permissions": [],
        "policy_violations": [],
        "recommendations": []
    }
    
    # RBAC 정보 수집
    rbac_data = await self.kubernetes_client.call_tool("audit_rbac", {
        "namespace": namespace_filter,
        "include_system": False,
        "check_permissions": True
    })
    
    # 과도한 권한 계정 탐지
    for account in rbac_data.get("service_accounts", []):
        permissions = account.get("permissions", [])
        
        # 클러스터 관리자 권한 확인
        if any("cluster-admin" in perm for perm in permissions):
            rbac_audit["overprivileged_accounts"].append({
                "account": account["name"],
                "namespace": account["namespace"],
                "permissions": permissions,
                "risk_level": "HIGH",
                "recommendation": "Reduce to minimal required permissions"
            })
        
        # 와일드카드 권한 확인
        wildcard_perms = [p for p in permissions if "*" in p]
        if wildcard_perms:
            rbac_audit["overprivileged_accounts"].append({
                "account": account["name"],
                "namespace": account["namespace"],
                "wildcard_permissions": wildcard_perms,
                "risk_level": "MEDIUM",
                "recommendation": "Replace wildcards with specific permissions"
            })
    
    # 미사용 권한 탐지
    permission_usage = await self._analyze_permission_usage(rbac_data)
    rbac_audit["unused_permissions"] = permission_usage["unused"]
    
    # 권장사항 생성
    rbac_audit["recommendations"] = self._generate_rbac_recommendations(rbac_audit)
    
    return rbac_audit

async def _audit_network_policies(self, namespace_filter: Optional[str]) -> Dict:
    """네트워크 정책 감사"""
    
    network_audit = {
        "network_policies_count": 0,
        "unprotected_namespaces": [],
        "overly_permissive_policies": [],
        "segmentation_analysis": {},
        "recommendations": []
    }
    
    # 네트워크 정책 정보 수집
    network_policies = await self.kubernetes_client.call_tool("list_network_policies", {
        "namespace": namespace_filter
    })
    
    # 보호되지 않은 네임스페이스 탐지
    all_namespaces = await self.kubernetes_client.call_tool("list_namespaces", {})
    
    protected_namespaces = set()
    for policy in network_policies.get("data", []):
        protected_namespaces.add(policy.get("namespace"))
    
    for ns in all_namespaces.get("data", []):
        if (ns["name"] not in protected_namespaces and 
            not ns["name"].startswith("kube-") and 
            ns["name"] != "default"):
            network_audit["unprotected_namespaces"].append({
                "namespace": ns["name"],
                "risk_level": "HIGH",
                "pod_count": ns.get("pod_count", 0),
                "recommendation": "Implement default-deny network policy"
            })
    
    # 과도하게 허용적인 정책 탐지
    for policy in network_policies.get("data", []):
        if self._is_overly_permissive_policy(policy):
            network_audit["overly_permissive_policies"].append({
                "policy_name": policy["name"],
                "namespace": policy["namespace"],
                "issues": self._identify_policy_issues(policy),
                "risk_level": "MEDIUM"
            })
    
    # 네트워크 세그멘테이션 분석
    network_audit["segmentation_analysis"] = await self._analyze_network_segmentation(
        network_policies.get("data", [])
    )
    
    network_audit["network_policies_count"] = len(network_policies.get("data", []))
    network_audit["recommendations"] = self._generate_network_recommendations(network_audit)
    
    return network_audit

async def _audit_pod_security_contexts(self, namespace_filter: Optional[str]) -> Dict:
    """Pod 보안 컨텍스트 감사"""
    
    pod_security_audit = {
        "insecure_pods": [],
        "privileged_containers": [],
        "root_containers": [],
        "security_score": 0,
        "recommendations": []
    }
    
    # Pod 정보 수집
    pods = await self.kubernetes_client.call_tool("list_pods", {
        "namespace": namespace_filter,
        "include_security_context": True
    })
    
    total_pods = 0
    secure_pods = 0
    
    for pod in pods.get("data", []):
        total_pods += 1
        security_issues = []
        
        # 특권 컨테이너 확인
        for container in pod.get("containers", []):
            security_context = container.get("securityContext", {})
            
            if security_context.get("privileged", False):
                security_issues.append("privileged_container")
                pod_security_audit["privileged_containers"].append({
                    "pod": pod["name"],
                    "namespace": pod["namespace"],
                    "container": container["name"]
                })
            
            # root 사용자 실행 확인
            if security_context.get("runAsUser") == 0 or not security_context.get("runAsUser"):
                security_issues.append("running_as_root")
                pod_security_audit["root_containers"].append({
                    "pod": pod["name"],
                    "namespace": pod["namespace"],
                    "container": container["name"]
                })
            
            # 읽기 전용 루트 파일시스템 확인
            if not security_context.get("readOnlyRootFilesystem", False):
                security_issues.append("writable_root_filesystem")
            
            # 권한 상승 허용 확인
            if security_context.get("allowPrivilegeEscalation", True):
                security_issues.append("privilege_escalation_allowed")
        
        # 보안 이슈가 있는 Pod 기록
        if security_issues:
            pod_security_audit["insecure_pods"].append({
                "pod": pod["name"],
                "namespace": pod["namespace"],
                "security_issues": security_issues,
                "risk_level": "HIGH" if "privileged_container" in security_issues else "MEDIUM"
            })
        else:
            secure_pods += 1
    
    # 보안 점수 계산
    pod_security_audit["security_score"] = (secure_pods / total_pods * 100) if total_pods > 0 else 0
    pod_security_audit["recommendations"] = self._generate_pod_security_recommendations(pod_security_audit)
    
    return pod_security_audit
```

#### **Step 3: 런타임 보안 분석**
```python
async def runtime_security_analysis(self, monitoring_duration: int = 300):
    """런타임 보안 분석 (5분간 모니터링)"""
    
    runtime_analysis = {
        "suspicious_activities": [],
        "anomalous_behaviors": [],
        "security_events": [],
        "threat_indicators": [],
        "analysis_summary": {}
    }
    
    # 1. 실시간 보안 이벤트 모니터링
    security_events = await self._monitor_security_events(monitoring_duration)
    runtime_analysis["security_events"] = security_events
    
    # 2. 비정상적인 네트워크 활동 탐지
    network_anomalies = await self._detect_network_anomalies(monitoring_duration)
    runtime_analysis["anomalous_behaviors"].extend(network_anomalies)
    
    # 3. 의심스러운 프로세스 활동 탐지
    process_anomalies = await self._detect_process_anomalies(monitoring_duration)
    runtime_analysis["suspicious_activities"].extend(process_anomalies)
    
    # 4. 파일 시스템 변경 모니터링
    filesystem_changes = await self._monitor_filesystem_changes(monitoring_duration)
    runtime_analysis["suspicious_activities"].extend(filesystem_changes)
    
    # 5. 위협 지표 분석
    threat_indicators = await self._analyze_threat_indicators(runtime_analysis)
    runtime_analysis["threat_indicators"] = threat_indicators
    
    # 6. 종합 분석 요약
    runtime_analysis["analysis_summary"] = self._summarize_runtime_analysis(runtime_analysis)
    
    return runtime_analysis

async def _monitor_security_events(self, duration: int) -> List[Dict]:
    """보안 이벤트 실시간 모니터링"""
    
    security_events = []
    
    # Kubernetes 이벤트 모니터링  
    events_task = asyncio.create_task(
        self.kubernetes_client.call_tool("watch_resources", {
            "resource_type": "events",
            "watch_duration": duration,
            "event_types": ["Warning", "Error"]
        })
    )
    
    # 로그 기반 보안 이벤트 탐지
    log_events_task = asyncio.create_task(
        self.fluentbit_client.call_tool("extract_error_patterns", {
            "time_range": f"{duration}s",
            "severity_levels": ["error", "fatal", "critical"],
            "pattern_threshold": 1,
            "ai_analysis": True
        })
    )
    
    # 두 모니터링 작업 완료 대기
    k8s_events, log_events = await asyncio.gather(events_task, log_events_task)
    
    # Kubernetes 이벤트 처리
    for event in k8s_events.get("events", []):
        if self._is_security_relevant_event(event):
            security_events.append({
                "type": "kubernetes_event",
                "timestamp": event.get("timestamp"),
                "reason": event.get("reason"),
                "message": event.get("message"),
                "object": event.get("object"),
                "severity": self._assess_event_severity(event)
            })
    
    # 로그 이벤트 처리
    for log_event in log_events.get("patterns", []):
        if log_event.get("category") == "security":
            security_events.append({
                "type": "log_security_event",
                "timestamp": log_event.get("timestamp"),
                "pattern": log_event.get("name"),
                "message": log_event.get("message"),
                "severity": log_event.get("severity"),
                "source_pod": log_event.get("source_pod")
            })
    
    return security_events

async def _detect_network_anomalies(self, duration: int) -> List[Dict]:
    """네트워크 이상 활동 탐지"""
    
    network_anomalies = []
    
    # 네트워크 메트릭 수집
    network_metrics = await self.prometheus_client.call_tool("query_range", {
        "query": "rate(container_network_transmit_bytes_total[1m])",
        "start": f"-{duration}s",
        "end": "now",
        "step": "10s"
    })
    
    # 이상 트래픽 패턴 분석
    for metric in network_metrics.get("data", []):
        traffic_pattern = self._analyze_traffic_pattern(metric)
        
        if traffic_pattern["anomaly_detected"]:
            network_anomalies.append({
                "type": "network_anomaly",
                "pod": metric.get("pod"),
                "namespace": metric.get("namespace"),
                "anomaly_type": traffic_pattern["anomaly_type"],
                "severity": traffic_pattern["severity"],
                "details": traffic_pattern["details"]
            })
    
    # 외부 연결 분석
    external_connections = await self._analyze_external_connections()
    for connection in external_connections:
        if connection.get("suspicious", False):
            network_anomalies.append({
                "type": "suspicious_external_connection",
                "source_pod": connection["source_pod"],
                "destination": connection["destination"],
                "threat_level": connection["threat_level"],
                "reason": connection["reason"]
            })
    
    return network_anomalies

def _analyze_traffic_pattern(self, metric_data: Dict) -> Dict:
    """트래픽 패턴 이상 탐지"""
    
    values = metric_data.get("values", [])
    if len(values) < 10:  # 충분한 데이터 포인트가 없음
        return {"anomaly_detected": False}
    
    # 트래픽 량 분석
    traffic_values = [float(v[1]) for v in values]
    avg_traffic = sum(traffic_values) / len(traffic_values)
    max_traffic = max(traffic_values)
    
    # 이상 패턴 탐지
    anomaly_analysis = {
        "anomaly_detected": False,
        "anomaly_type": None,
        "severity": "LOW",
        "details": {}
    }
    
    # 급격한 트래픽 증가 탐지
    if max_traffic > avg_traffic * 10:  # 평균의 10배 이상
        anomaly_analysis.update({
            "anomaly_detected": True,
            "anomaly_type": "traffic_spike",
            "severity": "HIGH",
            "details": {
                "avg_traffic": avg_traffic,
                "max_traffic": max_traffic,
                "spike_ratio": max_traffic / avg_traffic
            }
        })
    
    # 지속적인 높은 트래픽 탐지
    high_traffic_count = len([v for v in traffic_values if v > avg_traffic * 3])
    if high_traffic_count > len(traffic_values) * 0.7:  # 70% 이상이 높은 트래픽
        anomaly_analysis.update({
            "anomaly_detected": True,
            "anomaly_type": "sustained_high_traffic",
            "severity": "MEDIUM",
            "details": {
                "high_traffic_percentage": high_traffic_count / len(traffic_values) * 100,
                "avg_traffic": avg_traffic
            }
        })
    
    return anomaly_analysis
```

### 3.3 실제 응답 예시

#### **보안 스캐닝 결과 응답**
```markdown
# 🔒 종합 보안 스캐닝 결과

## 📊 보안 상태 요약
- **전체 보안 등급**: B- (73/100점)
- **스캔 대상**: 12개 컨테이너 이미지, 전체 클러스터
- **치명적 취약점**: 3개 (즉시 해결 필요)
- **높은 위험도 취약점**: 15개
- **컴플라이언스 상태**: 부분 준수 (68% 달성)

## 🚨 치명적 보안 이슈 (즉시 조치 필요)

### 1. 컨테이너 이미지 취약점

#### 이미지: `nginx:1.18.0`
- **CVE-2021-23017**: Nginx 요청 처리 버퍼 오버플로우
  - **CVSS 점수**: 9.8/10
  - **영향**: 원격 코드 실행 가능
  - **해결 방법**: `nginx:1.21.6` 이상으로 업그레이드
  
#### 이미지: `postgres:12.5`  
- **CVE-2023-39417**: PostgreSQL 권한 상승 취약점
  - **CVSS 점수**: 9.1/10
  - **영향**: 데이터베이스 관리자 권한 탈취 가능
  - **해결 방법**: `postgres:12.16` 이상으로 업그레이드

#### 이미지: `app-server:v2.1.0`
- **시크릿 노출**: 하드코딩된 데이터베이스 패스워드 발견
  - **위치**: `/app/config/database.yml`
  - **위험도**: CRITICAL
  - **해결 방법**: 시크릿을 Kubernetes Secret으로 분리

### 2. 클러스터 보안 정책 위반

#### RBAC 과도한 권한
- **`api-service` ServiceAccount**: cluster-admin 권한 보유
  - **위험도**: HIGH
  - **권장사항**: 최소 권한으로 제한
  
```yaml
# 권장 RBAC 설정
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: api-service-role
rules:
- apiGroups: [""]
  resources: ["pods", "services"]
  verbs: ["get", "list", "watch"]
```

#### 네트워크 정책 부재
- **보호되지 않은 네임스페이스**: 5개
  - `production`, `staging`, `development`, `monitoring`, `logging`
- **위험도**: HIGH
- **해결책**: 기본 거부 네트워크 정책 적용

```yaml
# 기본 거부 네트워크 정책
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
spec:
  podSelector: {}
  policyTypes:
  - Ingress
  - Egress
```

## ⚠️ 높은 위험도 보안 이슈

### 1. Pod 보안 컨텍스트 미설정
- **특권 컨테이너**: 8개 Pod에서 발견
- **Root 사용자 실행**: 12개 Pod에서 발견
- **쓰기 가능한 루트 파일시스템**: 15개 Pod에서 발견

**즉시 적용 권장 설정**:
```yaml
securityContext:
  runAsNonRoot: true
  runAsUser: 1000
  readOnlyRootFilesystem: true
  allowPrivilegeEscalation: false
  capabilities:
    drop:
    - ALL
```

### 2. 시크릿 관리 미흡
- **평문 저장 시크릿**: 3개 발견
- **과도한 시크릿 권한**: 7개 ServiceAccount
- **시크릿 로테이션 미설정**: 모든 시크릿

### 3. 런타임 보안 이상
- **비정상적인 네트워크 트래픽**: 2개 Pod에서 탐지
  - `analytics-worker`: 외부 IP로 대량 데이터 전송
  - `log-processor`: 알려지지 않은 도메인 접근
- **의심스러운 프로세스**: 1개 Pod에서 탐지
  - `web-server`: 쉘 스크립트 비정상 실행

## ✅ 즉시 실행 보안 조치

### 1. 치명적 취약점 해결 (30분 내)
```bash
# 취약한 이미지 교체
kubectl set image deployment/nginx-server nginx=nginx:1.21.6 -n production
kubectl set image deployment/postgres-db postgres=postgres:12.16 -n production

# 하드코딩된 시크릿 제거
kubectl create secret generic db-secret --from-literal=password='새로운_안전한_패스워드' -n production
kubectl patch deployment app-server -p='{"spec":{"template":{"spec":{"containers":[{"name":"app","env":[{"name":"DB_PASSWORD","valueFrom":{"secretKeyRef":{"name":"db-secret","key":"password"}}}]}]}}}}'
```

### 2. RBAC 권한 최소화 (15분 내)
```bash
# cluster-admin 권한 제거
kubectl delete clusterrolebinding api-service-binding

# 최소 권한 Role 생성 및 적용
kubectl apply -f minimal-rbac-policy.yaml
```

### 3. 네트워크 정책 적용 (10분 내)
```bash
# 기본 거부 정책 적용
kubectl apply -f default-deny-networkpolicy.yaml

# 필요한 통신만 허용
kubectl apply -f production-allowed-networkpolicy.yaml
```

## 📈 보안 개선 로드맵

### Phase 1: 긴급 조치 (24시간 내)
- [x] 치명적 취약점 패치
- [ ] RBAC 권한 최소화
- [ ] 네트워크 정책 적용
- [ ] 특권 컨테이너 제거

### Phase 2: 보안 강화 (1주일 내)
- [ ] Pod 보안 컨텍스트 전면 적용
- [ ] 시크릿 관리 시스템 구축
- [ ] 이미지 스캔 자동화 파이프라인
- [ ] 런타임 보안 모니터링 구축

### Phase 3: 컴플라이언스 달성 (1개월 내)
- [ ] CIS Kubernetes Benchmark 100% 준수
- [ ] SOC 2 Type II 요구사항 충족
- [ ] 정기적 보안 감사 체계 구축
- [ ] 보안 교육 프로그램 운영

## 🔄 지속적 보안 모니터링

### 자동화된 보안 검사
- **일일 이미지 스캔**: 새로운 취약점 자동 탐지
- **실시간 네트워크 모니터링**: 비정상 트래픽 즉시 알림
- **정책 위반 자동 탐지**: RBAC, 보안 컨텍스트 위반 실시간 알림

### 보안 메트릭 대시보드
- 취약점 트렌드 추적
- 보안 정책 준수율 모니터링
- 인시던트 대응 시간 측정
- 보안 교육 완료율 추적

## 🚨 에스컬레이션 기준

다음 상황 발생 시 즉시 보안팀 에스컬레이션:
- CVSS 9.0 이상 새로운 취약점 발견
- 런타임에서 악성코드 활동 탐지
- 데이터 유출 의심 활동 발견
- 관리자 권한 무단 사용 탐지

## 📞 긴급 연락처
- **보안팀**: security@company.com
- **인프라팀**: infra@company.com
- **24시간 보안 핫라인**: +82-2-xxx-xxxx

---
**스캔 완료 시간**: 14분 23초  
**신뢰도**: 96%  
**다음 자동 스캔**: 24시간 후  
**보안 등급 목표**: A (85점 이상)
```

### 3.4 자동 보안 대응 시스템

#### **지능형 보안 오케스트레이션**
```python
class SecurityOrchestrationEngine:
    """자동 보안 대응 및 오케스트레이션 엔진"""
    
    def __init__(self, kubescape_client, kubernetes_client, notification_client):
        self.kubescape_client = kubescape_client
        self.kubernetes_client = kubernetes_client
        self.notification_client = notification_client
        self.security_policies = self._load_security_policies()
        self.auto_remediation_rules = self._load_auto_remediation_rules()
    
    async def setup_continuous_security_monitoring(self, config: Dict):
        """지속적 보안 모니터링 설정"""
        
        monitoring_tasks = [
            # 일일 이미지 스캔
            asyncio.create_task(self._daily_image_scanning()),
            
            # 실시간 런타임 모니터링
            asyncio.create_task(self._realtime_runtime_monitoring()),
            
            # 정책 준수 검사
            asyncio.create_task(self._continuous_policy_compliance_check()),
            
            # 위협 인텔리전스 업데이트
            asyncio.create_task(self._threat_intelligence_updates()),
            
            # 자동 패치 관리
            asyncio.create_task(self._automated_patch_management())
        ]
        
        # 모든 모니터링 태스크 시작
        await asyncio.gather(*monitoring_tasks, return_exceptions=True)
    
    async def _daily_image_scanning(self):
        """일일 이미지 스캔"""
        while True:
            try:
                # 클러스터의 모든 이미지 수집
                all_images = await self._collect_cluster_images()
                
                # 새로운 이미지 및 업데이트된 이미지 스캔
                scan_results = await self._scan_images_for_updates(all_images)
                
                # 새로운 취약점 탐지
                new_vulnerabilities = self._identify_new_vulnerabilities(scan_results)
                
                if new_vulnerabilities:
                    # 심각도별 대응
                    await self._handle_new_vulnerabilities(new_vulnerabilities)
                
                # 24시간 후 다시 실행
                await asyncio.sleep(86400)
                
            except Exception as e:
                self.logger.error(f"Daily image scanning failed: {e}")
                await asyncio.sleep(3600)  # 1시간 후 재시도
    
    async def _handle_new_vulnerabilities(self, vulnerabilities: List[Dict]):
        """새로운 취약점 처리"""
        
        critical_vulns = [v for v in vulnerabilities if v["severity"] == "CRITICAL"]
        high_vulns = [v for v in vulnerabilities if v["severity"] == "HIGH"]
        
        # 치명적 취약점 즉시 대응
        for vuln in critical_vulns:
            await self._immediate_critical_response(vuln)
        
        # 높은 위험도 취약점 계획된 대응
        for vuln in high_vulns:
            await self._scheduled_high_risk_response(vuln)
        
        # 보안팀 알림
        await self._notify_security_team(vulnerabilities)
    
    async def _immediate_critical_response(self, vulnerability: Dict):
        """치명적 취약점 즉시 대응"""
        
        image = vulnerability["image"]
        affected_deployments = await self._find_affected_deployments(image)
        
        # 자동 대응 규칙 확인
        auto_response = self._get_auto_response_rule(vulnerability)
        
        if auto_response["action"] == "isolate":
            # 영향받은 Pod 네트워크 격리
            await self._isolate_affected_pods(affected_deployments)
            
        elif auto_response["action"] == "patch":
            # 안전한 버전으로 자동 패치
            safe_version = auto_response["safe_version"]
            await self._auto_patch_deployments(affected_deployments, safe_version)
            
        elif auto_response["action"] == "scale_down":
            # 영향받은 Deployment 스케일 다운
            await self._emergency_scale_down(affected_deployments)
        
        # 모든 액션 로깅
        await self._log_security_action(vulnerability, auto_response)
    
    async def _realtime_runtime_monitoring(self):
        """실시간 런타임 보안 모니터링"""
        
        while True:
            try:
                # 5분간 런타임 분석
                runtime_analysis = await self.runtime_security_analysis(300)
                
                # 위협 탐지
                threats = self._identify_runtime_threats(runtime_analysis)
                
                for threat in threats:
                    await self._respond_to_runtime_threat(threat)
                
                # 5분 후 다시 분석
                await asyncio.sleep(300)
                
            except Exception as e:
                self.logger.error(f"Runtime monitoring failed: {e}")
                await asyncio.sleep(60)  # 1분 후 재시도
    
    async def _respond_to_runtime_threat(self, threat: Dict):
        """런타임 위협 대응"""
        
        threat_type = threat["type"]
        severity = threat["severity"]
        
        if severity == "CRITICAL":
            if threat_type == "malware_detected":
                # 즉시 Pod 격리 및 종료
                await self._immediate_pod_isolation(threat["pod_info"])
                
            elif threat_type == "data_exfiltration":
                # 네트워크 차단 및 포렌식 데이터 수집
                await self._block_network_and_collect_forensics(threat["pod_info"])
                
            elif threat_type == "privilege_escalation":
                # RBAC 권한 즉시 취소
                await self._revoke_elevated_permissions(threat["account_info"])
        
        # 인시던트 리포트 생성
        await self._create_incident_report(threat)
```

---

## 다음 단계

보안 스캐닝 시나리오를 완료했다면, 다음으로 배포 문제 해결 시나리오를 살펴보세요.

**[배포 문제 해결 →](04-deployment-troubleshooting.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: 보안 엔지니어, DevSecOps 팀, 컴플라이언스 담당자
- **필수 배경 지식**: 컨테이너 보안, Kubernetes 보안 정책, 취약점 관리
- **예상 읽기 시간**: 26분