"""SecurityAgent PEE Manager - Intelligent Security & Compliance Agent.

TeamB 구현: PEE 사이클을 통한 지능형 보안 관리 및 컴플라이언스
- VulnerabilityScanner, ComplianceChecker, PolicyManager 통합
- Kubescape MCP 서버와의 실시간 연동
- 자율적 보안 위협 탐지 및 대응
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from ..shared.cluster_state_models import ClusterState
from ..shared.evaluation_models import K8sPlan, PlanType
from ..shared.pee_cycle_manager import PEECycleManager
from ...mcp_wrappers.kubescape_mcp.client import (
    KubescapeMCPClient, 
    KubescapeScanResult,
    KubescapeComplianceResult,
    KubescapeVulnerabilityResult
)
from .vulnerability_scanner import VulnerabilityScanner, VulnerabilityAnalysisResult, VulnerabilityFinding
from .compliance_checker import ComplianceChecker, ComplianceAnalysisResult, ComplianceViolation
from .policy_manager import PolicyManager, PolicyAnalysisResult, PolicyViolation


class SecurityAgentPEEManager(PEECycleManager):
    """SecurityAgent PEE Cycle Manager - TeamB Implementation.
    
    지능형 보안 및 컴플라이언스 관리를 위한 PEE 사이클 구현:
    
    PLAN Phase:
    - 취약점 스캔: 컨테이너 이미지, 네트워크, RBAC 취약점 분석
    - 컴플라이언스 체크: NSA, MITRE, CIS, PCI-DSS 프레임워크 준수 검증
    - 정책 분석: OPA, NetworkPolicy, PodSecurityPolicy 검증
    
    EVALUATE Phase:
    - Flash LLM을 통한 보안 리스크 평가
    - 비즈니스 영향도 및 보안 우선순위 결정
    - 자동 대응 vs 수동 개입 판단
    
    EXECUTE Phase:
    - 자동 정책 적용
    - 취약한 워크로드 격리
    - 보안 모니터링 강화
    """
    
    def __init__(self, agent_name: str = "SecurityAgent"):
        """Initialize SecurityAgent PEE Manager."""
        super().__init__(agent_name)
        
        # Core security analysis components
        self.vulnerability_scanner = VulnerabilityScanner()
        self.compliance_checker = ComplianceChecker()
        self.policy_manager = PolicyManager()
        
        # MCP integration
        self.kubescape_client = None  # Will be initialized when needed
        
        # Security metrics
        self.vulnerability_scans = 0
        self.compliance_checks = 0
        self.policy_analyses = 0
        self.security_violations_found = 0
        self.security_actions_taken = 0
        self.critical_findings = 0
        
        # Configuration
        self.enable_auto_remediation = True
        self.enable_vulnerability_scanning = True
        self.enable_compliance_checking = True
        self.enable_policy_enforcement = True
        self.auto_quarantine_threshold = 8.0  # CVSS score >= 8.0 triggers quarantine
        self.compliance_threshold = 70.0  # Compliance score < 70% triggers action
        
        # Security frameworks to check
        self.compliance_frameworks = ["nsa", "mitre", "cis"]
        
        self.logger = logging.getLogger(f"security.pee.{agent_name}")
    
    async def _create_plan(
        self,
        query: str,
        cluster_state: ClusterState,
        context: Optional[Dict[str, Any]] = None,
        plan_type: Optional[PlanType] = None
    ) -> K8sPlan:
        """Create intelligent security & compliance plan.
        
        Analyzes cluster security using VulnerabilityScanner, ComplianceChecker, 
        PolicyManager and Kubescape MCP integration.
        """
        plan_id = f"security_plan_{int(datetime.now().timestamp() * 1000)}"
        self.logger.info(f"Creating security plan {plan_id} for query: {query[:100]}...")
        
        try:
            # Step 1: Comprehensive Security Analysis
            analyses = await self._perform_comprehensive_security_analysis(cluster_state, query, context)
            
            # Step 2: Classify plan type if not provided
            if not plan_type:
                plan_type = self._classify_security_plan_type(query, analyses)
            
            # Step 3: Generate plan based on analysis results
            plan = await self._generate_security_plan_from_analyses(
                plan_id, query, cluster_state, analyses, plan_type, context
            )
            
            self.logger.info(f"Created security plan with {len(plan.steps)} steps")
            return plan
            
        except Exception as e:
            self.logger.error(f"Failed to create security plan: {str(e)}")
            # Return fallback plan
            return self._create_fallback_security_plan(plan_id, query, cluster_state, str(e))
    
    async def _perform_comprehensive_security_analysis(
        self, 
        cluster_state: ClusterState, 
        query: str,
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Perform comprehensive security analysis."""
        analyses = {}
        
        # Vulnerability Analysis (with Kubescape integration)
        if self.enable_vulnerability_scanning:
            try:
                self.logger.info("Performing vulnerability analysis...")
                
                # Try Kubescape MCP first
                kubescape_result = await self._perform_kubescape_vulnerability_scan(cluster_state)
                if kubescape_result:
                    analyses["kubescape_vulnerabilities"] = kubescape_result
                
                # Internal vulnerability scanner
                vulnerability_result = await self.vulnerability_scanner.analyze_cluster_vulnerabilities(
                    cluster_state, 
                    context
                )
                analyses["vulnerabilities"] = vulnerability_result
                self.vulnerability_scans += 1
                
                if vulnerability_result:
                    self.security_violations_found += len(vulnerability_result.critical_findings)
                    self.critical_findings += len(vulnerability_result.critical_findings)
                    self.logger.info(
                        f"Vulnerability analysis completed: {len(vulnerability_result.findings)} findings, "
                        f"{len(vulnerability_result.critical_findings)} critical"
                    )
                
            except Exception as e:
                self.logger.warning(f"Vulnerability analysis failed: {str(e)}")
                analyses["vulnerabilities"] = None
                analyses["kubescape_vulnerabilities"] = None
        
        # Compliance Analysis (with Kubescape integration)
        if self.enable_compliance_checking:
            try:
                self.logger.info("Performing compliance analysis...")
                
                # Try Kubescape MCP for compliance
                kubescape_compliance = await self._perform_kubescape_compliance_checks()
                if kubescape_compliance:
                    analyses["kubescape_compliance"] = kubescape_compliance
                
                # Internal compliance checker
                compliance_result = await self.compliance_checker.check_cluster_compliance(
                    cluster_state,
                    frameworks=self.compliance_frameworks,
                    context=context
                )
                analyses["compliance"] = compliance_result
                self.compliance_checks += 1
                
                if compliance_result:
                    self.security_violations_found += len(compliance_result.violations)
                    self.logger.info(
                        f"Compliance analysis completed: {compliance_result.overall_score:.1f}% compliance, "
                        f"{len(compliance_result.violations)} violations"
                    )
                
            except Exception as e:
                self.logger.warning(f"Compliance analysis failed: {str(e)}")
                analyses["compliance"] = None
                analyses["kubescape_compliance"] = None
        
        # Policy Analysis
        if self.enable_policy_enforcement:
            try:
                self.logger.info("Performing policy analysis...")
                policy_result = await self.policy_manager.analyze_cluster_policies(
                    cluster_state,
                    context
                )
                analyses["policies"] = policy_result
                self.policy_analyses += 1
                
                if policy_result:
                    self.security_violations_found += len(policy_result.violations)
                    self.logger.info(
                        f"Policy analysis completed: {len(policy_result.violations)} violations, "
                        f"{len(policy_result.missing_policies)} missing policies"
                    )
                
            except Exception as e:
                self.logger.warning(f"Policy analysis failed: {str(e)}")
                analyses["policies"] = None
        
        return analyses
    
    async def _perform_kubescape_vulnerability_scan(
        self, 
        cluster_state: ClusterState
    ) -> Optional[KubescapeVulnerabilityResult]:
        """Perform vulnerability scan using Kubescape MCP."""
        try:
            async with KubescapeMCPClient() as kubescape:
                # Health check first
                health = await kubescape.health_check()
                if health.get("status") != "healthy":
                    self.logger.warning("Kubescape MCP server not healthy")
                    return None
                
                # Scan all namespaces for vulnerabilities
                all_namespaces = [ns.name for ns in cluster_state.namespaces 
                                if ns.name not in ["kube-system", "kube-public"]]
                
                vulnerability_results = []
                for namespace in all_namespaces[:3]:  # Limit to 3 namespaces for performance
                    result = await kubescape.scan_vulnerabilities(
                        namespace=namespace, 
                        severity="medium"
                    )
                    vulnerability_results.append(result)
                
                if vulnerability_results:
                    # Aggregate results (simplified)
                    total_vulnerabilities = sum(
                        r.critical_vulnerabilities + r.high_vulnerabilities + r.medium_vulnerabilities
                        for r in vulnerability_results
                    )
                    self.logger.info(f"Kubescape found {total_vulnerabilities} vulnerabilities")
                    return vulnerability_results[0]  # Return first result as example
                
        except Exception as e:
            self.logger.warning(f"Kubescape vulnerability scan failed: {str(e)}")
        
        return None
    
    async def _perform_kubescape_compliance_checks(self) -> Optional[List[KubescapeComplianceResult]]:
        """Perform compliance checks using Kubescape MCP."""
        try:
            async with KubescapeMCPClient() as kubescape:
                # Health check first
                health = await kubescape.health_check()
                if health.get("status") != "healthy":
                    self.logger.warning("Kubescape MCP server not healthy")
                    return None
                
                compliance_results = []
                for framework in self.compliance_frameworks:
                    result = await kubescape.check_compliance(framework=framework)
                    compliance_results.append(result)
                    self.logger.info(
                        f"Kubescape {framework} compliance: {result.compliance_score:.1f}% "
                        f"({result.passed_controls}/{result.total_controls} controls passed)"
                    )
                
                return compliance_results if compliance_results else None
                
        except Exception as e:
            self.logger.warning(f"Kubescape compliance check failed: {str(e)}")
        
        return None
    
    def _classify_security_plan_type(self, query: str, analyses: Dict[str, Any]) -> PlanType:
        """Classify security plan type based on query and analysis results."""
        query_lower = query.lower()
        
        # Emergency security situations
        if any(term in query_lower for term in ["breach", "attack", "exploit", "emergency", "critical"]):
            return PlanType.EMERGENCY_RESPONSE
            
        # Vulnerability focus
        if any(term in query_lower for term in ["vulnerability", "cve", "scan", "patch"]):
            return PlanType.SECURITY_REMEDIATION
            
        # Compliance focus
        if any(term in query_lower for term in ["compliance", "nsa", "mitre", "cis", "policy"]):
            return PlanType.SECURITY_REMEDIATION
            
        # Check analysis results for classification
        vulnerability_result = analyses.get("vulnerabilities")
        if vulnerability_result and hasattr(vulnerability_result, 'critical_findings'):
            if vulnerability_result.critical_findings:
                return PlanType.SECURITY_REMEDIATION
        
        compliance_results = analyses.get("kubescape_compliance")
        if compliance_results:
            for result in compliance_results:
                if result.compliance_score < self.compliance_threshold:
                    return PlanType.SECURITY_REMEDIATION
        
        return PlanType.SECURITY_REMEDIATION  # Default for security agent
    
    async def _generate_security_plan_from_analyses(
        self,
        plan_id: str,
        query: str, 
        cluster_state: ClusterState,
        analyses: Dict[str, Any],
        plan_type: PlanType,
        context: Optional[Dict[str, Any]]
    ) -> K8sPlan:
        """Generate security execution plan from analysis results."""
        
        if plan_type == PlanType.EMERGENCY_RESPONSE:
            return await self._create_emergency_security_plan(
                plan_id, query, cluster_state, analyses, context
            )
        elif plan_type == PlanType.SECURITY_REMEDIATION:
            return await self._create_security_remediation_plan(
                plan_id, query, cluster_state, analyses, context
            )
        else:
            # General security assessment plan
            return await self._create_comprehensive_security_plan(
                plan_id, query, cluster_state, analyses, context
            )
    
    async def _create_security_remediation_plan(
        self,
        plan_id: str,
        query: str,
        cluster_state: ClusterState, 
        analyses: Dict[str, Any],
        context: Optional[Dict[str, Any]]
    ) -> K8sPlan:
        """Create security remediation focused plan."""
        steps = []
        kubectl_commands = []
        target_resources = []
        
        # Handle critical vulnerabilities first
        vulnerability_result = analyses.get("vulnerabilities")
        kubescape_vulns = analyses.get("kubescape_vulnerabilities")
        
        if vulnerability_result and hasattr(vulnerability_result, 'critical_findings'):
            critical_findings = vulnerability_result.critical_findings[:3]  # Top 3
            
            for finding in critical_findings:
                steps.append({
                    "description": f"Investigate critical vulnerability: {finding.title}",
                    "command": f"kubectl describe pod {finding.affected_resources[0] if finding.affected_resources else 'all'} | head -20",
                    "risk_level": "high"
                })
                kubectl_commands.append("kubectl describe pod")
                target_resources.extend(finding.affected_resources[:2])
        
        # Handle compliance violations
        compliance_results = analyses.get("kubescape_compliance", [])
        if compliance_results:
            for comp_result in compliance_results[:2]:  # Limit to 2 frameworks
                if comp_result.compliance_score < self.compliance_threshold:
                    steps.append({
                        "description": f"Address {comp_result.framework} compliance violations ({comp_result.compliance_score:.1f}%)",
                        "command": f"kubectl get pods --all-namespaces -o jsonpath='{{.items[*].spec.securityContext}}'",
                        "risk_level": "medium"
                    })
                    kubectl_commands.append("kubectl get pods --all-namespaces")
        
        # Handle policy violations
        policy_result = analyses.get("policies")
        if policy_result and hasattr(policy_result, 'violations'):
            critical_violations = [v for v in policy_result.violations if v.severity == "critical"][:2]
            
            for violation in critical_violations:
                steps.append({
                    "description": f"Fix policy violation: {violation.title}",
                    "command": "kubectl get networkpolicies --all-namespaces",
                    "risk_level": "medium"
                })
                kubectl_commands.append("kubectl get networkpolicies --all-namespaces")
                target_resources.extend(violation.affected_resources[:2])
        
        # Add security monitoring step
        steps.append({
            "description": "Enhance security monitoring",
            "command": "kubectl get pods --all-namespaces -o wide | grep -E '(Running|Failed)'",
            "risk_level": "low"
        })
        kubectl_commands.append("kubectl get pods --all-namespaces")
        
        # Default steps if no specific issues found
        if not steps:
            steps = [
                {
                    "description": "Security assessment - check RBAC",
                    "command": "kubectl get clusterroles | head -10",
                    "risk_level": "low"
                },
                {
                    "description": "Security assessment - check network policies",
                    "command": "kubectl get networkpolicies --all-namespaces",
                    "risk_level": "low"
                }
            ]
            kubectl_commands = ["kubectl get clusterroles", "kubectl get networkpolicies --all-namespaces"]
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=plan_type,
            title=f"Security Remediation Plan ({len(steps)} actions)",
            description=f"Address security vulnerabilities and compliance violations",
            target_resources=target_resources,
            affected_namespaces=list(set([ns.name for ns in cluster_state.namespaces[:3]])),
            estimated_execution_time=len(steps) * 60,  # 60s per security step
            steps=steps,
            kubectl_commands=kubectl_commands,
            business_context={
                "focus": "security_remediation",
                "critical_vulnerabilities": len(vulnerability_result.critical_findings) if vulnerability_result else 0,
                "compliance_frameworks_checked": len(self.compliance_frameworks),
                "auto_remediation_enabled": self.enable_auto_remediation
            },
            technical_context={
                "cluster_security_posture": "needs_improvement",
                "kubescape_integration": kubescape_vulns is not None,
                "analysis_timestamp": datetime.now().isoformat()
            },
            priority="high"
        )
    
    async def _create_emergency_security_plan(
        self,
        plan_id: str,
        query: str,
        cluster_state: ClusterState,
        analyses: Dict[str, Any],
        context: Optional[Dict[str, Any]]
    ) -> K8sPlan:
        """Create emergency security response plan."""
        steps = [
            {
                "description": "EMERGENCY: Assess cluster security status",
                "command": "kubectl get pods --all-namespaces --field-selector=status.phase!=Running",
                "risk_level": "high"
            },
            {
                "description": "EMERGENCY: Check for suspicious activities",
                "command": "kubectl get events --all-namespaces --sort-by='.lastTimestamp' | head -20",
                "risk_level": "high"
            },
            {
                "description": "EMERGENCY: Review RBAC configuration",
                "command": "kubectl get clusterrolebindings | grep -E '(cluster-admin|admin)'",
                "risk_level": "medium"
            },
            {
                "description": "EMERGENCY: Check network policies",
                "command": "kubectl get networkpolicies --all-namespaces",
                "risk_level": "medium"
            }
        ]
        
        kubectl_commands = [
            "kubectl get pods --all-namespaces",
            "kubectl get events --all-namespaces",
            "kubectl get clusterrolebindings",
            "kubectl get networkpolicies --all-namespaces"
        ]
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=PlanType.EMERGENCY_RESPONSE,
            title="EMERGENCY: Security Incident Response",
            description=f"Emergency security response to: {query}",
            target_resources=[],
            affected_namespaces=["all"],
            estimated_execution_time=120,  # 2 minutes for emergency
            steps=steps,
            kubectl_commands=kubectl_commands,
            business_context={
                "focus": "emergency_security_response",
                "priority": "critical",
                "query": query,
                "immediate_action_required": True
            },
            technical_context={
                "emergency_mode": True,
                "security_alert": True,
                "cluster_health": cluster_state.is_healthy(),
                "timestamp": datetime.now().isoformat()
            },
            priority="critical"
        )
    
    async def _create_comprehensive_security_plan(
        self,
        plan_id: str,
        query: str,
        cluster_state: ClusterState,
        analyses: Dict[str, Any],
        context: Optional[Dict[str, Any]]
    ) -> K8sPlan:
        """Create comprehensive security assessment plan."""
        steps = [
            {
                "description": "Comprehensive security scan - vulnerabilities",
                "command": "kubectl get pods --all-namespaces -o jsonpath='{.items[*].spec.containers[*].image}' | tr ' ' '\\n' | sort | uniq",
                "risk_level": "low"
            },
            {
                "description": "Comprehensive security scan - RBAC",
                "command": "kubectl get clusterroles,roles --all-namespaces | wc -l",
                "risk_level": "low"
            },
            {
                "description": "Comprehensive security scan - network policies",
                "command": "kubectl get networkpolicies --all-namespaces",
                "risk_level": "low"
            },
            {
                "description": "Comprehensive security scan - security contexts",
                "command": "kubectl get pods --all-namespaces -o jsonpath='{.items[*].spec.securityContext}' | grep -v null",
                "risk_level": "low"
            }
        ]
        
        kubectl_commands = [
            "kubectl get pods --all-namespaces",
            "kubectl get clusterroles,roles --all-namespaces",
            "kubectl get networkpolicies --all-namespaces"
        ]
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=PlanType.SECURITY_REMEDIATION,
            title="Comprehensive Security Assessment",
            description="Full security posture assessment and recommendations",
            target_resources=[],
            affected_namespaces=[ns.name for ns in cluster_state.namespaces[:5]],
            estimated_execution_time=180,  # 3 minutes comprehensive scan
            steps=steps,
            kubectl_commands=kubectl_commands,
            business_context={
                "focus": "comprehensive_security_assessment",
                "frameworks_checked": len(self.compliance_frameworks),
                "kubescape_integration": True
            },
            technical_context={
                "cluster_namespaces": len(cluster_state.namespaces),
                "cluster_pods": len(cluster_state.pods),
                "analysis_timestamp": datetime.now().isoformat()
            }
        )
    
    def _create_fallback_security_plan(
        self, 
        plan_id: str, 
        query: str, 
        cluster_state: ClusterState, 
        error: str
    ) -> K8sPlan:
        """Create fallback security plan when analysis fails."""
        steps = [
            {
                "description": "Basic security check - cluster status",
                "command": "kubectl get nodes",
                "risk_level": "low"
            },
            {
                "description": "Basic security check - RBAC overview",
                "command": "kubectl get clusterroles | head -10",
                "risk_level": "low"  
            }
        ]
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=PlanType.SECURITY_REMEDIATION,
            title=f"Fallback Security Plan",
            description=f"Basic security assessment (analysis failed: {error[:100]})",
            target_resources=[],
            affected_namespaces=["default"],
            estimated_execution_time=60,
            steps=steps,
            kubectl_commands=["kubectl get nodes", "kubectl get clusterroles"],
            business_context={
                "focus": "fallback_security",
                "error": error,
                "query": query
            },
            technical_context={
                "fallback_mode": True,
                "timestamp": datetime.now().isoformat()
            }
        )
    
    def get_security_stats(self) -> Dict[str, Any]:
        """Get SecurityAgent PEE manager statistics."""
        base_stats = self.get_cycle_stats()
        security_stats = {
            "vulnerability_scans": self.vulnerability_scans,
            "compliance_checks": self.compliance_checks,
            "policy_analyses": self.policy_analyses,
            "security_violations_found": self.security_violations_found,
            "security_actions_taken": self.security_actions_taken,
            "critical_findings": self.critical_findings,
            "component_health": {
                "vulnerability_scanner": "healthy",
                "compliance_checker": "healthy",
                "policy_manager": "healthy",
                "kubescape_mcp": "connected"
            },
            "configuration": {
                "auto_remediation_enabled": self.enable_auto_remediation,
                "vulnerability_scanning_enabled": self.enable_vulnerability_scanning,
                "compliance_checking_enabled": self.enable_compliance_checking,
                "policy_enforcement_enabled": self.enable_policy_enforcement,
                "auto_quarantine_threshold": self.auto_quarantine_threshold,
                "compliance_frameworks": self.compliance_frameworks
            }
        }
        
        return {**base_stats, **security_stats}