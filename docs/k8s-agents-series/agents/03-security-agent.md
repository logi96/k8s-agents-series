# K8s 지능형 운영 시스템 - 보안 에이전트

> **K8s 지능형 운영 시스템** - 보안 에이전트 구현  
> 취약점 스캔, 정책 검증, 위협 탐지를 담당하는 보안 전문 에이전트

## 📖 문서 네비게이션

**에이전트 시스템**
- [마스터 오케스트레이터](01-master-orchestrator.md)
- [운영 에이전트](02-ops-agent.md)
- **[보안 에이전트](03-security-agent.md)** ← 현재 문서
- [배포 에이전트](04-deployment-agent.md)
- [에이전트 통신](05-agent-communication.md)

---

## 4. 보안 에이전트 (Security Agent)

### 4.1 보안 에이전트 개요

보안 에이전트는 쿠버네티스 클러스터의 보안을 담당하는 전문 에이전트입니다. 컨테이너 이미지 취약점 스캔, 보안 정책 검증, 컴플라이언스 체크, 위협 탐지 등 보안 관련 모든 작업을 자동화합니다.

#### **핵심 역할**
- **취약점 스캔**: Kubescape를 이용한 이미지 및 클러스터 보안 스캔
- **정책 검증**: OPA/Kyverno 정책 컴플라이언스 확인
- **위협 탐지**: 비정상적인 활동 패턴 및 보안 위협 탐지
- **컴플라이언스**: CIS, PCI-DSS 등 보안 표준 준수 검증
- **RBAC 분석**: 권한 설정 검토 및 최소 권한 원칙 검증

### 4.2 아키텍처 설계

#### **클래스 구조**

```python
# agents/security_agent/src/agent.py
from strands_agents import Agent, AgentConfig
from typing import Dict, Any, List, Optional
import asyncio
from datetime import datetime, timedelta

class SecurityAgent(Agent):
    """보안 에이전트 메인 클래스"""
    
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        
        # MCP 클라이언트들
        self.mcp_clients = {
            "kubescape": None,  # Kubescape 취약점 스캐너
            "kom": None,    # Kubernetes Operations Management
            "prometheus": None,  # 보안 메트릭 수집
        }
        
        # 전문 모듈들
        self.vulnerability_scanner = VulnerabilityScanner(self.mcp_clients)
        self.compliance_checker = ComplianceChecker(self.mcp_clients)
        self.threat_detector = ThreatDetector(self.mcp_clients)
        self.rbac_analyzer = RBACAnalyzer(self.mcp_clients)
        
        self._init_mcp_clients()
        
    async def process(self, query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """메인 쿼리 처리 메서드"""
        task_type = context.get("task_type", "general")
        
        self.logger.info("Processing security query",
                        task_type=task_type,
                        query=query[:100])
        
        try:
            # 작업 유형에 따른 처리 분기
            if "scan" in query.lower() or "취약점" in query:
                return await self._handle_vulnerability_scan(query, context)
            elif "compliance" in query.lower() or "컴플라이언스" in query:
                return await self._handle_compliance_check(query, context)
            elif "rbac" in query.lower() or "권한" in query:
                return await self._handle_rbac_analysis(query, context)
            elif "threat" in query.lower() or "위협" in query:
                return await self._handle_threat_detection(query, context)
            else:
                return await self._handle_general_security_check(query, context)
                
        except Exception as e:
            self.logger.error("Security agent processing failed", error=str(e))
            return {
                "status": "error",
                "error": str(e),
                "agent": "SecurityAgent"
            }
    
    async def _handle_vulnerability_scan(self, query: str, context: Dict) -> Dict[str, Any]:
        """취약점 스캔 쿼리 처리"""
        scan_target = self._extract_scan_target(query, context)
        
        if scan_target["type"] == "image":
            return await self.vulnerability_scanner.scan_image(scan_target["name"])
        elif scan_target["type"] == "cluster":
            return await self.vulnerability_scanner.scan_cluster(context.get("namespace"))
        else:
            return await self.vulnerability_scanner.scan_comprehensive()
    
    async def _handle_compliance_check(self, query: str, context: Dict) -> Dict[str, Any]:
        """컴플라이언스 체크 쿼리 처리"""
        framework = context.get("compliance_framework", "cis")
        namespace = context.get("namespace")
        
        compliance_result = await self.compliance_checker.check_compliance(framework, namespace)
        
        return {
            "status": "success",
            "summary": f"{framework.upper()} 컴플라이언스 검사 완료",
            "data": compliance_result,
            "recommendations": compliance_result.get("recommendations", []),
            "actions": self._generate_compliance_actions(compliance_result)
        }
    
    async def _handle_rbac_analysis(self, query: str, context: Dict) -> Dict[str, Any]:
        """RBAC 분석 쿼리 처리"""
        rbac_analysis = await self.rbac_analyzer.analyze_rbac()
        
        return {
            "status": "success",
            "summary": "RBAC 권한 분석 완료",
            "data": rbac_analysis,
            "recommendations": rbac_analysis.get("recommendations", []),
            "actions": rbac_analysis.get("actions", [])
        }
    
    def _extract_scan_target(self, query: str, context: Dict) -> Dict[str, str]:
        """스캔 대상 추출"""
        # 이미지 이름 패턴 검색
        import re
        image_pattern = r'([a-zA-Z0-9._-]+/)?([a-zA-Z0-9._-]+):([a-zA-Z0-9._-]+)'
        image_match = re.search(image_pattern, query)
        
        if image_match:
            return {
                "type": "image",
                "name": image_match.group(0)
            }
        elif "cluster" in query.lower() or "클러스터" in query:
            return {"type": "cluster", "name": "current_cluster"}
        else:
            return {"type": "comprehensive", "name": "all"}
```

### 4.3 취약점 스캔 모듈

#### **VulnerabilityScanner 구현**

```python
# agents/security_agent/src/vulnerability_scanner.py
from typing import Dict, Any, List
import asyncio
from datetime import datetime

class VulnerabilityScanner:
    """취약점 스캔 전문 모듈"""
    
    def __init__(self, mcp_clients: Dict[str, Any]):
        self.mcp_clients = mcp_clients
        
        # 심각도 매핑
        self.severity_levels = {
            "CRITICAL": 4,
            "HIGH": 3,
            "MEDIUM": 2,
            "LOW": 1,
            "UNKNOWN": 0
        }
    
    async def scan_image(self, image_name: str) -> Dict[str, Any]:
        """컨테이너 이미지 취약점 스캔"""
        try:
            # Kubescape를 통한 이미지 스캔
            scan_result = await self.mcp_clients["kubescape"].call_tool(
                "scan_image",
                {
                    "image": image_name,
                    "format": "json",
                    "severity": ["CRITICAL", "HIGH", "MEDIUM"],
                    "scanners": ["vuln", "secret", "config"]
                }
            )
            
            # 결과 분석
            analyzed_result = self._analyze_scan_result(scan_result, "image")
            
            # 클러스터 내 사용 현황 확인
            usage_info = await self._check_image_usage_in_cluster(image_name)
            
            return {
                "status": "success",
                "scan_type": "image",
                "target": image_name,
                "timestamp": datetime.now().isoformat(),
                "vulnerabilities": analyzed_result["vulnerabilities"],
                "summary": analyzed_result["summary"],
                "cluster_usage": usage_info,
                "recommendations": self._generate_image_recommendations(analyzed_result, usage_info),
                "actions": self._generate_remediation_actions(analyzed_result)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": f"Image scan failed: {str(e)}",
                "target": image_name
            }
    
    async def scan_cluster(self, namespace: str = None) -> Dict[str, Any]:
        """클러스터 보안 스캔"""
        try:
            # 클러스터 전체 또는 특정 네임스페이스 스캔
            scan_params = {
                "format": "json",
                "scanners": ["vuln", "config", "rbac"]
            }
            
            if namespace:
                scan_params["namespace"] = namespace
            
            scan_result = await self.mcp_clients["kubescape"].call_tool(
                "scan_cluster",
                scan_params
            )
            
            # 결과 분석
            analyzed_result = self._analyze_scan_result(scan_result, "cluster")
            
            # 추가 클러스터 정보 수집
            cluster_info = await self._collect_cluster_security_info(namespace)
            
            return {
                "status": "success",
                "scan_type": "cluster",
                "target": namespace or "entire_cluster",
                "timestamp": datetime.now().isoformat(),
                "vulnerabilities": analyzed_result["vulnerabilities"],
                "misconfigurations": analyzed_result.get("misconfigurations", []),
                "summary": analyzed_result["summary"],
                "cluster_info": cluster_info,
                "recommendations": self._generate_cluster_recommendations(analyzed_result),
                "actions": self._generate_cluster_actions(analyzed_result)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": f"Cluster scan failed: {str(e)}",
                "target": namespace or "cluster"
            }
    
    async def scan_comprehensive(self) -> Dict[str, Any]:
        """종합 보안 스캔"""
        try:
            # 병렬로 여러 스캔 수행
            tasks = [
                self._scan_all_images(),
                self._scan_cluster_configs(),
                self._scan_rbac_policies(),
                self._scan_network_policies()
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 결과 통합
            comprehensive_result = self._integrate_scan_results(results)
            
            return {
                "status": "success",
                "scan_type": "comprehensive",
                "timestamp": datetime.now().isoformat(),
                "image_scan": results[0] if not isinstance(results[0], Exception) else None,
                "config_scan": results[1] if not isinstance(results[1], Exception) else None,
                "rbac_scan": results[2] if not isinstance(results[2], Exception) else None,
                "network_scan": results[3] if not isinstance(results[3], Exception) else None,
                "summary": comprehensive_result["summary"],
                "overall_score": comprehensive_result["score"],
                "critical_issues": comprehensive_result["critical_issues"],
                "recommendations": comprehensive_result["recommendations"]
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": f"Comprehensive scan failed: {str(e)}"
            }
    
    def _analyze_scan_result(self, scan_result: Dict, scan_type: str) -> Dict[str, Any]:
        """스캔 결과 분석"""
        vulnerabilities = []
        misconfigurations = []
        
        # Kubescape 결과 파싱
        scan_data = scan_result.get("data", {})
        
        if "Results" in scan_data:
            for result in scan_data["Results"]:
                target = result.get("Target", "unknown")
                
                # 취약점 처리
                if "Vulnerabilities" in result:
                    for vuln in result["Vulnerabilities"]:
                        vulnerabilities.append({
                            "target": target,
                            "vulnerability_id": vuln.get("VulnerabilityID"),
                            "package_name": vuln.get("PkgName"),
                            "installed_version": vuln.get("InstalledVersion"),
                            "fixed_version": vuln.get("FixedVersion"),
                            "severity": vuln.get("Severity"),
                            "title": vuln.get("Title"),
                            "description": vuln.get("Description", "")[:200],
                            "references": vuln.get("References", [])
                        })
                
                # 설정 오류 처리
                if "Misconfigurations" in result:
                    for misconfig in result["Misconfigurations"]:
                        misconfigurations.append({
                            "target": target,
                            "type": misconfig.get("Type"),
                            "id": misconfig.get("ID"),
                            "title": misconfig.get("Title"),
                            "description": misconfig.get("Description"),
                            "severity": misconfig.get("Severity"),
                            "message": misconfig.get("Message"),
                            "resolution": misconfig.get("Resolution")
                        })
        
        # 요약 통계 생성
        summary = self._generate_scan_summary(vulnerabilities, misconfigurations)
        
        return {
            "vulnerabilities": vulnerabilities,
            "misconfigurations": misconfigurations,
            "summary": summary
        }
    
    def _generate_scan_summary(self, vulnerabilities: List[Dict], 
                              misconfigurations: List[Dict]) -> Dict[str, Any]:
        """스캔 결과 요약 생성"""
        vuln_by_severity = {}
        misconfig_by_severity = {}
        
        # 취약점 집계
        for vuln in vulnerabilities:
            severity = vuln.get("severity", "UNKNOWN")
            vuln_by_severity[severity] = vuln_by_severity.get(severity, 0) + 1
        
        # 설정 오류 집계
        for misconfig in misconfigurations:
            severity = misconfig.get("severity", "UNKNOWN")
            misconfig_by_severity[severity] = misconfig_by_severity.get(severity, 0) + 1
        
        # 전체 점수 계산 (100점 만점)
        total_score = self._calculate_security_score(vuln_by_severity, misconfig_by_severity)
        
        return {
            "total_vulnerabilities": len(vulnerabilities),
            "total_misconfigurations": len(misconfigurations),
            "vulnerabilities_by_severity": vuln_by_severity,
            "misconfigurations_by_severity": misconfig_by_severity,
            "security_score": total_score,
            "risk_level": self._determine_risk_level(total_score)
        }
    
    def _calculate_security_score(self, vuln_counts: Dict, misconfig_counts: Dict) -> int:
        """보안 점수 계산 (100점 만점)"""
        base_score = 100
        
        # 취약점 점수 차감
        for severity, count in vuln_counts.items():
            weight = self.severity_levels.get(severity, 0)
            base_score -= (count * weight * 2)  # 취약점은 더 큰 가중치
        
        # 설정 오류 점수 차감
        for severity, count in misconfig_counts.items():
            weight = self.severity_levels.get(severity, 0)
            base_score -= (count * weight)
        
        return max(0, base_score)  # 0점 이하로 내려가지 않도록
    
    def _determine_risk_level(self, score: int) -> str:
        """위험 수준 결정"""
        if score >= 80:
            return "LOW"
        elif score >= 60:
            return "MEDIUM"
        elif score >= 40:
            return "HIGH"
        else:
            return "CRITICAL"
    
    async def _check_image_usage_in_cluster(self, image_name: str) -> Dict[str, Any]:
        """클러스터 내 이미지 사용 현황 확인"""
        try:
            # 해당 이미지를 사용하는 Pod들 조회
            pods_result = await self.mcp_clients["kom"].call_tool(
                "get_pods",
                {"image_filter": image_name}
            )
            
            pods = pods_result.get("data", [])
            
            return {
                "total_pods": len(pods),
                "namespaces": list(set(pod.get("namespace") for pod in pods)),
                "deployments": list(set(pod.get("owner", {}).get("name") for pod in pods if pod.get("owner"))),
                "pods_info": [
                    {
                        "name": pod.get("name"),
                        "namespace": pod.get("namespace"),
                        "status": pod.get("status")
                    } for pod in pods[:10]  # 최대 10개만
                ]
            }
            
        except Exception as e:
            self.logger.warning("Failed to check image usage", error=str(e))
            return {"error": str(e)}
    
    def _generate_image_recommendations(self, scan_result: Dict, usage_info: Dict) -> List[Dict[str, Any]]:
        """이미지 스캔 결과 기반 권장사항"""
        recommendations = []
        
        vulnerabilities = scan_result.get("vulnerabilities", [])
        summary = scan_result.get("summary", {})
        
        # Critical/High 취약점이 있는 경우
        critical_count = summary.get("vulnerabilities_by_severity", {}).get("CRITICAL", 0)
        high_count = summary.get("vulnerabilities_by_severity", {}).get("HIGH", 0)
        
        if critical_count > 0:
            recommendations.append({
                "type": "critical_vulnerabilities",
                "priority": "critical",
                "description": f"{critical_count}개의 치명적 취약점 발견",
                "action": "즉시 이미지 업데이트 또는 패치 적용 필요",
                "affected_pods": usage_info.get("total_pods", 0)
            })
        
        if high_count > 5:
            recommendations.append({
                "type": "high_vulnerabilities",
                "priority": "high",
                "description": f"{high_count}개의 높은 수준 취약점 발견",
                "action": "가능한 빠른 시일 내 패치 적용 권장",
                "timeline": "1주일 이내"
            })
        
        # 오래된 베이스 이미지 사용 감지
        old_packages = [v for v in vulnerabilities if self._is_old_package(v)]
        if len(old_packages) > 10:
            recommendations.append({
                "type": "outdated_base_image",
                "priority": "medium",
                "description": "오래된 베이스 이미지 사용으로 인한 다수 취약점",
                "action": "최신 베이스 이미지로 리빌드 권장"
            })
        
        return recommendations
    
    def _is_old_package(self, vulnerability: Dict) -> bool:
        """오래된 패키지인지 확인"""
        # 간단한 휴리스틱: 패키지에 많은 취약점이 있으면 오래된 것으로 판단
        return vulnerability.get("severity") in ["HIGH", "CRITICAL"]
```

### 4.4 컴플라이언스 체크 모듈

#### **ComplianceChecker 구현**

```python
# agents/security_agent/src/compliance_checker.py
from typing import Dict, Any, List
import asyncio

class ComplianceChecker:
    """컴플라이언스 검증 전문 모듈"""
    
    def __init__(self, mcp_clients: Dict[str, Any]):
        self.mcp_clients = mcp_clients
        
        # 컴플라이언스 프레임워크 정의
        self.frameworks = {
            "cis": {
                "name": "CIS Kubernetes Benchmark",
                "checks": [
                    "api_server_config",
                    "etcd_config", 
                    "kubelet_config",
                    "rbac_policies",
                    "network_policies",
                    "pod_security_standards"
                ]
            },
            "pci": {
                "name": "PCI DSS Requirements",
                "checks": [
                    "network_segmentation",
                    "encryption_in_transit",
                    "access_controls",
                    "logging_monitoring"
                ]
            },
            "nist": {
                "name": "NIST Cybersecurity Framework",
                "checks": [
                    "identify_assets",
                    "protect_data",
                    "detect_threats",
                    "respond_incidents",
                    "recover_operations"
                ]
            }
        }
    
    async def check_compliance(self, framework: str = "cis", namespace: str = None) -> Dict[str, Any]:
        """컴플라이언스 검사 수행"""
        try:
            if framework not in self.frameworks:
                return {
                    "status": "error",
                    "error": f"Unsupported framework: {framework}"
                }
            
            framework_info = self.frameworks[framework]
            
            # 프레임워크별 검사 수행
            if framework == "cis":
                return await self._check_cis_compliance(namespace)
            elif framework == "pci":
                return await self._check_pci_compliance(namespace)
            elif framework == "nist":
                return await self._check_nist_compliance(namespace)
            
        except Exception as e:
            return {
                "status": "error",
                "error": f"Compliance check failed: {str(e)}"
            }
    
    async def _check_cis_compliance(self, namespace: str = None) -> Dict[str, Any]:
        """CIS Kubernetes Benchmark 검사"""
        
        checks = [
            self._check_api_server_security(),
            self._check_rbac_configuration(),
            self._check_pod_security_standards(namespace),
            self._check_network_policies(namespace),
            self._check_resource_quotas(namespace)
        ]
        
        results = await asyncio.gather(*checks, return_exceptions=True)
        
        # 결과 통합
        compliance_results = []
        passed = 0
        failed = 0
        
        check_names = [
            "API Server Security",
            "RBAC Configuration",
            "Pod Security Standards",
            "Network Policies",
            "Resource Quotas"
        ]
        
        for i, result in enumerate(results):
            if not isinstance(result, Exception):
                compliance_results.append(result)
                if result.get("status") == "pass":
                    passed += 1
                else:
                    failed += 1
            else:
                compliance_results.append({
                    "check": check_names[i],
                    "status": "error",
                    "error": str(result)
                })
                failed += 1
        
        overall_score = (passed / (passed + failed)) * 100 if (passed + failed) > 0 else 0
        
        return {
            "status": "success",
            "framework": "CIS Kubernetes Benchmark",
            "overall_score": overall_score,
            "passed_checks": passed,
            "failed_checks": failed,
            "total_checks": len(checks),
            "compliance_level": self._determine_compliance_level(overall_score),
            "detailed_results": compliance_results,
            "recommendations": self._generate_cis_recommendations(compliance_results)
        }
    
    async def _check_api_server_security(self) -> Dict[str, Any]:
        """API 서버 보안 설정 검사"""
        try:
            # API 서버 설정 확인
            api_config = await self.mcp_clients["kom"].call_tool(
                "get_api_server_config",
                {}
            )
            
            checks = []
            
            # 1. Anonymous auth 비활성화 확인
            anonymous_auth = api_config.get("data", {}).get("enable-anonymous-auth", True)
            checks.append({
                "name": "Anonymous Authentication Disabled",
                "status": "pass" if not anonymous_auth else "fail",
                "description": "API 서버에서 익명 인증이 비활성화되어 있는지 확인",
                "current_value": anonymous_auth
            })
            
            # 2. Audit logging 활성화 확인
            audit_enabled = api_config.get("data", {}).get("audit-log-path") is not None
            checks.append({
                "name": "Audit Logging Enabled",
                "status": "pass" if audit_enabled else "fail",
                "description": "API 서버 감사 로깅이 활성화되어 있는지 확인",
                "current_value": audit_enabled
            })
            
            # 3. TLS 설정 확인
            tls_enabled = api_config.get("data", {}).get("tls-cert-file") is not None
            checks.append({
                "name": "TLS Configuration",
                "status": "pass" if tls_enabled else "fail",
                "description": "API 서버 TLS 설정이 올바른지 확인",
                "current_value": tls_enabled
            })
            
            passed = sum(1 for check in checks if check["status"] == "pass")
            total = len(checks)
            
            return {
                "check": "API Server Security",
                "status": "pass" if passed == total else "fail",
                "score": (passed / total) * 100,
                "details": checks,
                "summary": f"{passed}/{total} checks passed"
            }
            
        except Exception as e:
            return {
                "check": "API Server Security",
                "status": "error",
                "error": str(e)
            }
    
    async def _check_pod_security_standards(self, namespace: str = None) -> Dict[str, Any]:
        """Pod 보안 표준 검사"""
        try:
            # Pod 보안 정책 확인
            pods_result = await self.mcp_clients["kom"].call_tool(
                "get_pods",
                {"namespace": namespace, "include_security_context": True}
            )
            
            pods = pods_result.get("data", [])
            if not pods:
                return {
                    "check": "Pod Security Standards",
                    "status": "pass",
                    "message": "No pods found to check"
                }
            
            security_violations = []
            
            for pod in pods:
                pod_name = pod.get("name", "unknown")
                pod_namespace = pod.get("namespace", "unknown")
                
                # 보안 컨텍스트 검사
                security_context = pod.get("security_context", {})
                
                # 1. runAsNonRoot 검사
                if not security_context.get("runAsNonRoot", False):
                    security_violations.append({
                        "pod": pod_name,
                        "namespace": pod_namespace,
                        "violation": "Running as root user",
                        "severity": "high",
                        "recommendation": "Set runAsNonRoot: true"
                    })
                
                # 2. readOnlyRootFilesystem 검사
                if not security_context.get("readOnlyRootFilesystem", False):
                    security_violations.append({
                        "pod": pod_name,
                        "namespace": pod_namespace,
                        "violation": "Root filesystem is writable",
                        "severity": "medium",
                        "recommendation": "Set readOnlyRootFilesystem: true"
                    })
                
                # 3. privileged 컨테이너 검사
                if security_context.get("privileged", False):
                    security_violations.append({
                        "pod": pod_name,
                        "namespace": pod_namespace,
                        "violation": "Privileged container detected",
                        "severity": "critical",
                        "recommendation": "Remove privileged: true"
                    })
            
            compliance_rate = ((len(pods) - len(security_violations)) / len(pods)) * 100
            
            return {
                "check": "Pod Security Standards",
                "status": "pass" if len(security_violations) == 0 else "fail",
                "score": compliance_rate,
                "total_pods": len(pods),
                "violations": len(security_violations),
                "details": security_violations[:10],  # 최대 10개만
                "summary": f"{len(security_violations)} violations found in {len(pods)} pods"
            }
            
        except Exception as e:
            return {
                "check": "Pod Security Standards",
                "status": "error",
                "error": str(e)
            }
    
    async def _check_network_policies(self, namespace: str = None) -> Dict[str, Any]:
        """네트워크 정책 검사"""
        try:
            # 네트워크 정책 조회
            netpols_result = await self.mcp_clients["kom"].call_tool(
                "get_network_policies",
                {"namespace": namespace}
            )
            
            # 네임스페이스 목록 조회
            namespaces_result = await self.mcp_clients["kom"].call_tool(
                "get_namespaces",
                {}
            )
            
            netpols = netpols_result.get("data", [])
            namespaces = namespaces_result.get("data", [])
            
            # 중요 네임스페이스에 네트워크 정책이 있는지 확인
            important_namespaces = ["default", "kube-system", "kube-public"]
            if namespace:
                important_namespaces.append(namespace)
            
            coverage_analysis = []
            for ns in namespaces:
                ns_name = ns.get("name")
                if ns_name in important_namespaces:
                    has_policy = any(np.get("namespace") == ns_name for np in netpols)
                    coverage_analysis.append({
                        "namespace": ns_name,
                        "has_network_policy": has_policy,
                        "status": "pass" if has_policy else "fail"
                    })
            
            covered_namespaces = sum(1 for analysis in coverage_analysis if analysis["status"] == "pass")
            total_namespaces = len(coverage_analysis)
            coverage_rate = (covered_namespaces / total_namespaces) * 100 if total_namespaces > 0 else 0
            
            return {
                "check": "Network Policies",
                "status": "pass" if coverage_rate >= 80 else "fail",
                "score": coverage_rate,
                "total_policies": len(netpols),
                "coverage_analysis": coverage_analysis,
                "summary": f"{covered_namespaces}/{total_namespaces} important namespaces have network policies"
            }
            
        except Exception as e:
            return {
                "check": "Network Policies",
                "status": "error",
                "error": str(e)
            }
    
    def _determine_compliance_level(self, score: float) -> str:
        """컴플라이언스 수준 결정"""
        if score >= 95:
            return "EXCELLENT"
        elif score >= 85:
            return "GOOD"
        elif score >= 70:
            return "FAIR"
        elif score >= 50:
            return "POOR"
        else:
            return "CRITICAL"
    
    def _generate_cis_recommendations(self, results: List[Dict]) -> List[Dict[str, Any]]:
        """CIS 컴플라이언스 권장사항 생성"""
        recommendations = []
        
        for result in results:
            if result.get("status") == "fail":
                check_name = result.get("check", "Unknown")
                
                if "API Server" in check_name:
                    recommendations.append({
                        "type": "api_server_hardening",
                        "priority": "high",
                        "description": "API 서버 보안 설정 강화 필요",
                        "actions": [
                            "익명 인증 비활성화",
                            "감사 로깅 활성화",
                            "TLS 설정 확인"
                        ]
                    })
                
                elif "Pod Security" in check_name:
                    recommendations.append({
                        "type": "pod_security_hardening",
                        "priority": "high",
                        "description": "Pod 보안 표준 적용 필요",
                        "actions": [
                            "runAsNonRoot 설정",
                            "readOnlyRootFilesystem 활성화",
                            "privileged 컨테이너 제거"
                        ]
                    })
                
                elif "Network Policies" in check_name:
                    recommendations.append({
                        "type": "network_security",
                        "priority": "medium",
                        "description": "네트워크 정책 구성 필요",
                        "actions": [
                            "중요 네임스페이스에 네트워크 정책 적용",
                            "기본 거부 정책 구현",
                            "마이크로세그멘테이션 적용"
                        ]
                    })
        
        return recommendations[:5]  # 최대 5개 권장사항
```

### 4.5 위협 탐지 모듈

#### **ThreatDetector 구현**

```python
# agents/security_agent/src/threat_detector.py
from typing import Dict, Any, List
import asyncio
from datetime import datetime, timedelta

class ThreatDetector:
    """위협 탐지 전문 모듈"""
    
    def __init__(self, mcp_clients: Dict[str, Any]):
        self.mcp_clients = mcp_clients
        
        # 위협 탐지 규칙
        self.threat_rules = [
            {
                "name": "Suspicious Process Execution",
                "query": 'increase(container_processes_total{process=~".*(nc|netcat|wget|curl).*"}[5m]) > 0',
                "severity": "high",
                "description": "의심스러운 프로세스 실행 감지"
            },
            {
                "name": "Privilege Escalation Attempt", 
                "query": 'increase(container_security_violations_total{type="privilege_escalation"}[5m]) > 0',
                "severity": "critical",
                "description": "권한 상승 시도 감지"
            },
            {
                "name": "Unusual Network Activity",
                "query": 'rate(container_network_transmit_bytes_total[5m]) > 1000000',
                "severity": "medium",
                "description": "비정상적인 네트워크 활동 감지"
            },
            {
                "name": "Container Breakout Attempt",
                "query": 'increase(container_runtime_security_events_total{event="breakout_attempt"}[5m]) > 0',
                "severity": "critical",
                "description": "컨테이너 탈출 시도 감지"
            }
        ]
    
    async def detect_threats(self, time_range: str = "1h") -> Dict[str, Any]:
        """위협 탐지 수행"""
        try:
            # 병렬로 위협 탐지 규칙 실행
            threat_tasks = []
            for rule in self.threat_rules:
                task = self._execute_threat_rule(rule, time_range)
                threat_tasks.append(task)
            
            threat_results = await asyncio.gather(*threat_tasks, return_exceptions=True)
            
            # 위협 분석 및 분류
            detected_threats = []
            for i, result in enumerate(threat_results):
                if not isinstance(result, Exception) and result.get("detected"):
                    detected_threats.append({
                        "rule": self.threat_rules[i],
                        "detection_data": result
                    })
            
            # 추가 컨텍스트 분석
            context_analysis = await self._analyze_threat_context(detected_threats)
            
            return {
                "status": "success",
                "detection_time": datetime.now().isoformat(),
                "time_range": time_range,
                "threats_detected": len(detected_threats),
                "threat_level": self._calculate_threat_level(detected_threats),
                "detailed_threats": detected_threats,
                "context_analysis": context_analysis,
                "recommendations": self._generate_threat_recommendations(detected_threats)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": f"Threat detection failed: {str(e)}"
            }
    
    async def _execute_threat_rule(self, rule: Dict, time_range: str) -> Dict[str, Any]:
        """개별 위협 탐지 규칙 실행"""
        try:
            # Prometheus 쿼리 실행
            query_result = await self.mcp_clients["prometheus"].call_tool(
                "query",
                {"query": rule["query"]}
            )
            
            query_data = query_result.get("data", {}).get("result", [])
            
            if query_data:
                # 위협 탐지됨
                return {
                    "detected": True,
                    "rule_name": rule["name"],
                    "severity": rule["severity"],
                    "description": rule["description"],
                    "detection_count": len(query_data),
                    "affected_resources": [
                        {
                            "metric": item.get("metric", {}),
                            "value": item.get("value", [None, None])[1]
                        } for item in query_data
                    ]
                }
            else:
                return {"detected": False, "rule_name": rule["name"]}
                
        except Exception as e:
            return {
                "detected": False,
                "rule_name": rule["name"],
                "error": str(e)
            }
    
    async def _analyze_threat_context(self, threats: List[Dict]) -> Dict[str, Any]:
        """위협 컨텍스트 분석"""
        if not threats:
            return {"analysis": "No threats detected"}
        
        # 영향을 받는 네임스페이스 분석
        affected_namespaces = set()
        affected_pods = set()
        severity_distribution = {}
        
        for threat in threats:
            rule = threat["rule"]
            detection_data = threat["detection_data"]
            
            # 심각도 분포
            severity = rule["severity"]
            severity_distribution[severity] = severity_distribution.get(severity, 0) + 1
            
            # 영향받는 리소스 추출
            for resource in detection_data.get("affected_resources", []):
                metric = resource.get("metric", {})
                if "namespace" in metric:
                    affected_namespaces.add(metric["namespace"])
                if "pod" in metric:
                    affected_pods.add(metric["pod"])
        
        # 위협 패턴 분석
        threat_patterns = self._analyze_threat_patterns(threats)
        
        return {
            "affected_namespaces": list(affected_namespaces),
            "affected_pods": list(affected_pods),
            "severity_distribution": severity_distribution,
            "threat_patterns": threat_patterns,
            "risk_assessment": self._assess_overall_risk(threats)
        }
    
    def _analyze_threat_patterns(self, threats: List[Dict]) -> List[Dict[str, Any]]:
        """위협 패턴 분석"""
        patterns = []
        
        # 동시다발적 위협 패턴
        if len(threats) >= 3:
            patterns.append({
                "type": "coordinated_attack",
                "description": "다수의 위협이 동시에 탐지됨 - 조직적 공격 가능성",
                "confidence": "high"
            })
        
        # 권한 상승 관련 패턴
        privilege_threats = [t for t in threats if "privilege" in t["rule"]["name"].lower()]
        if privilege_threats:
            patterns.append({
                "type": "privilege_escalation_campaign",
                "description": "권한 상승 시도가 탐지됨 - 내부 침투 가능성",
                "confidence": "high"
            })
        
        # 네트워크 관련 패턴
        network_threats = [t for t in threats if "network" in t["rule"]["name"].lower()]
        if network_threats:
            patterns.append({
                "type": "data_exfiltration_attempt",
                "description": "비정상적 네트워크 활동 - 데이터 유출 시도 가능성",
                "confidence": "medium"
            })
        
        return patterns
    
    def _calculate_threat_level(self, threats: List[Dict]) -> str:
        """전체 위협 수준 계산"""
        if not threats:
            return "NONE"
        
        severity_scores = {"critical": 4, "high": 3, "medium": 2, "low": 1}
        total_score = 0
        
        for threat in threats:
            severity = threat["rule"]["severity"]
            total_score += severity_scores.get(severity, 1)
        
        if total_score >= 10:
            return "CRITICAL"
        elif total_score >= 6:
            return "HIGH"
        elif total_score >= 3:
            return "MEDIUM"
        else:
            return "LOW"
    
    def _assess_overall_risk(self, threats: List[Dict]) -> Dict[str, Any]:
        """전체 위험도 평가"""
        risk_factors = []
        
        # 치명적 위협 수
        critical_threats = [t for t in threats if t["rule"]["severity"] == "critical"]
        if critical_threats:
            risk_factors.append({
                "factor": "Critical threats detected",
                "count": len(critical_threats),
                "impact": "immediate_action_required"
            })
        
        # 다중 네임스페이스 영향
        namespaces = set()
        for threat in threats:
            for resource in threat["detection_data"].get("affected_resources", []):
                if "namespace" in resource.get("metric", {}):
                    namespaces.add(resource["metric"]["namespace"])
        
        if len(namespaces) > 1:
            risk_factors.append({
                "factor": "Multiple namespaces affected",
                "count": len(namespaces),
                "impact": "lateral_movement_possible"
            })
        
        return {
            "overall_risk": self._calculate_threat_level(threats),
            "risk_factors": risk_factors,
            "immediate_actions_required": len(critical_threats) > 0
        }
    
    def _generate_threat_recommendations(self, threats: List[Dict]) -> List[Dict[str, Any]]:
        """위협 대응 권장사항"""
        recommendations = []
        
        if not threats:
            return [{"type": "monitoring", "description": "지속적인 모니터링 유지"}]
        
        # 치명적 위협에 대한 즉시 대응
        critical_threats = [t for t in threats if t["rule"]["severity"] == "critical"]
        if critical_threats:
            recommendations.append({
                "type": "immediate_response",
                "priority": "critical",
                "description": "치명적 위협 탐지 - 즉시 대응 필요",
                "actions": [
                    "영향받는 Pod 격리",
                    "네트워크 접근 차단",
                    "상세 포렌식 조사",
                    "보안팀 에스컬레이션"
                ]
            })
        
        # 권한 상승 대응
        privilege_threats = [t for t in threats if "privilege" in t["rule"]["name"].lower()]
        if privilege_threats:
            recommendations.append({
                "type": "privilege_hardening",
                "priority": "high", 
                "description": "권한 상승 시도 차단",
                "actions": [
                    "RBAC 권한 재검토",
                    "Pod Security Standards 강화",
                    "Security Context 설정 검토"
                ]
            })
        
        # 네트워크 보안 강화
        network_threats = [t for t in threats if "network" in t["rule"]["name"].lower()]
        if network_threats:
            recommendations.append({
                "type": "network_security",
                "priority": "medium",
                "description": "네트워크 보안 강화",
                "actions": [
                    "Network Policy 추가",
                    "Egress 트래픽 제한",
                    "Network segmentation 구현"
                ]
            })
        
        return recommendations
```

---

## 다음 단계

보안 에이전트의 구현을 확인했다면, 다음 문서에서 배포를 담당하는 전문 에이전트를 살펴보세요.

**[배포 에이전트 →](04-deployment-agent.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: 보안 엔지니어, DevSecOps 엔지니어, 컴플라이언스 관리자
- **필수 배경 지식**: Kubernetes 보안, 취약점 관리, 컴플라이언스 프레임워크
- **예상 읽기 시간**: 20분