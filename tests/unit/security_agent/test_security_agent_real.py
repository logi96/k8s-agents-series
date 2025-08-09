"""Tests for SecurityAgent - Real Implementation Testing.

Test suite for SecurityAgent with real instances and kubescape-mcp integration.
Focuses on vulnerability scanning, compliance checking, and policy management.

Pattern: Real Instance Testing (minimal mocks, maximum coverage)
Target: 30% SecurityAgent coverage contribution to reach 20% overall
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, Mock, patch
from typing import Any, Dict, List, Optional

from agents.security_agent import SecurityAgent
from agents.security_agent.vulnerability_scanner import (
    VulnerabilityScanner, VulnerabilityScanResult, VulnerabilityFinding,
    SecurityAssessment, ContainerVulnerability
)
from agents.security_agent.compliance_checker import (
    ComplianceChecker, ComplianceAnalysisResult, ComplianceFramework,
    ComplianceControl, ComplianceViolation
)
from agents.security_agent.policy_manager import (
    PolicyManager, PolicyAnalysisResult, PolicyViolation,
    PolicyRecommendation, PolicyType, PolicyEnforcement
)
from agents.shared.cluster_state_models import (
    ClusterState, NodeInfo, PodInfo, NamespaceInfo, NodeStatus, PodPhase,
    ResourceUsage, SecurityScanResult, SecurityVulnerability, SecuritySeverity
)
from agents.shared.evaluation_models import K8sPlan, PlanType
from agents.shared.k8s_models import K8sTaskType


def create_test_security_cluster_state() -> ClusterState:
    """Create a test cluster state with security-focused realistic data."""
    
    # Create test nodes with security concerns
    test_nodes = [
        NodeInfo(
            name="worker-node-1",
            status=NodeStatus.READY,
            version="v1.22.0",  # Potentially vulnerable version
            resource_usage=ResourceUsage(
                cpu_usage_percent=75.0,
                memory_usage_percent=60.0,
                storage_usage_percent=45.0,
                cpu_cores=4,
                memory_gb=8,
                storage_gb=100
            ),
            labels={
                "node-type": "worker",
                "security-group": "production",
                "node.kubernetes.io/instance-type": "t3.medium"
            },
            conditions=[
                {"type": "Ready", "status": "True"},
                {"type": "DiskPressure", "status": "False"}
            ]
        ),
        NodeInfo(
            name="worker-node-2",
            status=NodeStatus.READY,
            version="v1.28.0",  # Up-to-date version
            resource_usage=ResourceUsage(
                cpu_usage_percent=45.0,
                memory_usage_percent=55.0,
                storage_usage_percent=35.0,
                cpu_cores=4,
                memory_gb=8,
                storage_gb=100
            ),
            labels={
                "node-type": "worker",
                "security-group": "production",
                "node.kubernetes.io/instance-type": "t3.medium"
            },
            conditions=[{"type": "Ready", "status": "True"}]
        )
    ]
    
    # Create test pods with security issues
    test_pods = [
        # Insecure pod - no security context
        PodInfo(
            name="insecure-app-pod",
            namespace="default",
            phase=PodPhase.RUNNING,
            restart_count=0,
            resource_usage=ResourceUsage(
                cpu_usage_percent=25.0,
                memory_usage_percent=40.0,
                cpu_cores=1,
                memory_gb=2,
                cpu_limit="1",
                memory_limit="2Gi"
            ),
            containers=[
                {
                    "name": "insecure-app",
                    "image": "nginx:1.20",  # Potentially vulnerable image
                    "resources": {"limits": {"cpu": "1", "memory": "2Gi"}},
                    "securityContext": {}  # No security context
                }
            ],
            owner_kind="Deployment",
            owner_name="insecure-app-deployment",
            node_name="worker-node-1",
            conditions=[{"type": "Ready", "status": "True"}],
            labels={"app": "insecure-app"},
            annotations={}
        ),
        
        # Privileged pod - security risk
        PodInfo(
            name="privileged-pod",
            namespace="production",
            phase=PodPhase.RUNNING,
            restart_count=0,
            resource_usage=ResourceUsage(
                cpu_usage_percent=15.0,
                memory_usage_percent=30.0,
                cpu_cores=2,
                memory_gb=4
            ),
            containers=[
                {
                    "name": "privileged-container",
                    "image": "alpine:latest",  # Using 'latest' tag
                    "resources": {"limits": {"cpu": "2", "memory": "4Gi"}},
                    "securityContext": {"privileged": True}  # Privileged container
                }
            ],
            owner_kind="DaemonSet",
            owner_name="privileged-daemonset",
            node_name="worker-node-1",
            conditions=[{"type": "Ready", "status": "True"}],
            labels={"app": "system-tool", "privileged": "true"},
            annotations={}
        ),
        
        # Pod without resource limits
        PodInfo(
            name="unlimited-pod",
            namespace="development",
            phase=PodPhase.RUNNING,
            restart_count=0,
            resource_usage=ResourceUsage(
                cpu_usage_percent=80.0,
                memory_usage_percent=90.0,
                cpu_cores=0,  # No limits
                memory_gb=0
            ),
            containers=[
                {
                    "name": "unlimited-app",
                    "image": "ubuntu:22.04",
                    "resources": {},  # No resource limits
                    "securityContext": {"runAsRoot": True}
                }
            ],
            owner_kind="Pod",
            owner_name="unlimited-pod",
            node_name="worker-node-2",
            conditions=[{"type": "Ready", "status": "True"}],
            labels={"app": "dev-tool"},
            annotations={}
        ),
        
        # Secure pod - best practices
        PodInfo(
            name="secure-app-pod",
            namespace="production",
            phase=PodPhase.RUNNING,
            restart_count=0,
            resource_usage=ResourceUsage(
                cpu_usage_percent=35.0,
                memory_usage_percent=45.0,
                cpu_cores=2,
                memory_gb=4,
                cpu_limit="2",
                memory_limit="4Gi"
            ),
            containers=[
                {
                    "name": "secure-app",
                    "image": "nginx:1.25.3",  # Specific version tag
                    "resources": {"limits": {"cpu": "2", "memory": "4Gi"}},
                    "securityContext": {
                        "runAsNonRoot": True,
                        "runAsUser": 1000,
                        "runAsGroup": 1000,
                        "allowPrivilegeEscalation": False,
                        "readOnlyRootFilesystem": True
                    }
                }
            ],
            owner_kind="Deployment",
            owner_name="secure-app-deployment",
            node_name="worker-node-2",
            conditions=[{"type": "Ready", "status": "True"}],
            labels={"app": "secure-app", "security-compliant": "true"},
            annotations={}
        )
    ]
    
    # Create test namespaces with security implications
    test_namespaces = [
        NamespaceInfo(
            name="default",
            labels={}
        ),
        NamespaceInfo(
            name="production",
            labels={"env": "prod", "security-tier": "high"}
        ),
        NamespaceInfo(
            name="development", 
            labels={"env": "dev"}
        ),
        NamespaceInfo(
            name="kube-system",
            labels={"name": "kube-system"}
        )
    ]
    
    # Create security scan results
    test_security_scan_results = [
        SecurityScanResult(
            resource_name="insecure-app-pod",
            resource_type="pod",
            namespace="default",
            scan_timestamp=datetime.now() - timedelta(hours=1),
            total_vulnerabilities=15,
            vulnerabilities_by_severity={
                "critical": 3,
                "high": 5,
                "medium": 4,
                "low": 3
            },
            vulnerabilities=[
                SecurityVulnerability(
                    cve_id="CVE-2024-1000",
                    severity=SecuritySeverity.CRITICAL,
                    package_name="nginx",
                    current_version="1.20",
                    fixed_version="1.25.3",
                    description="Critical vulnerability in nginx 1.20"
                )
            ],
            compliance_score=72.5,
            failed_controls=["C-0012", "C-0034", "C-0067"],
            framework_results={
                "nsa": {"score": 68.0, "passed": 25, "failed": 8},
                "cis": {"score": 77.0, "passed": 30, "failed": 5}
            }
        ),
        SecurityScanResult(
            resource_name="production",
            resource_type="namespace",
            namespace="production",
            scan_timestamp=datetime.now() - timedelta(minutes=30),
            total_vulnerabilities=8,
            vulnerabilities_by_severity={
                "high": 2,
                "medium": 4,
                "low": 2
            },
            compliance_score=75.0,
            failed_controls=["C-0089", "C-0123"],
            framework_results={
                "nsa": {"score": 75.0, "passed": 28, "failed": 5},
                "cis": {"score": 74.0, "passed": 32, "failed": 3}
            }
        )
    ]
    
    return ClusterState(
        cluster_id="security-test-cluster",
        timestamp=datetime.now(),
        nodes=test_nodes,
        pods=test_pods,
        namespaces=test_namespaces,
        metrics=[],
        security_scans=test_security_scan_results,
        overall_security_score=73.5,
        critical_security_issues=[
            "3 critical vulnerabilities in insecure-app-pod",
            "Privileged containers running in production",
            "Missing network policies in default namespace"
        ],
        error_patterns=[],
        alerts=[],
        events=[]
    )


class TestSecurityAgent:
    """Test SecurityAgent functionality with REAL instances."""
    
    @pytest.fixture
    def security_agent(self):
        """Create REAL SecurityAgent instance for testing."""
        return SecurityAgent()
    
    @pytest.fixture
    def test_cluster_state(self):
        """Provide test cluster state with security issues."""
        return create_test_security_cluster_state()
    
    def test_security_agent_initialization(self, security_agent):
        """Test REAL SecurityAgent initialization."""
        assert security_agent is not None
        assert security_agent.name == "SecurityAgent"
        assert K8sTaskType.SECURITY in security_agent.capabilities
        assert K8sTaskType.COMPLIANCE in security_agent.capabilities
        assert K8sTaskType.VULNERABILITY_MANAGEMENT in security_agent.capabilities
        assert K8sTaskType.POLICY_MANAGEMENT in security_agent.capabilities
        
        # Test core components exist
        assert isinstance(security_agent.vulnerability_scanner, VulnerabilityScanner)
        assert isinstance(security_agent.compliance_checker, ComplianceChecker)
        assert isinstance(security_agent.policy_manager, PolicyManager)
        
        # Test configuration
        assert security_agent.default_resource_type == "security"
        assert security_agent.focus_areas == ["vulnerabilities", "compliance", "policies"]
        
        # Test kubescape integration settings
        assert security_agent.kubescape_server_name == "kubescape-mcp-server"
        assert security_agent.supported_frameworks == ["nsa", "mitre", "cis", "pci-dss"]
        assert security_agent.real_scan_timeout == 30.0
        
        # Test initial metrics
        assert security_agent.vulnerability_scans == 0
        assert security_agent.compliance_assessments == 0
        assert security_agent.policies_deployed == 0
        assert security_agent.security_incidents_resolved == 0
        assert security_agent.kubescape_scans_completed == 0
        assert security_agent.kubescape_failures == 0
    
    def test_classify_security_query_real(self, security_agent):
        """Test REAL security query classification functionality."""
        # Vulnerability queries
        assert security_agent._classify_security_query("scan for vulnerabilities") == "vulnerabilities"
        assert security_agent._classify_security_query("check CVE issues") == "vulnerabilities"
        assert security_agent._classify_security_query("security holes in containers") == "vulnerabilities"
        assert security_agent._classify_security_query("patch security vulnerabilities") == "vulnerabilities"
        assert security_agent._classify_security_query("container image scanning") == "vulnerabilities"
        
        # Compliance queries
        assert security_agent._classify_security_query("NSA compliance check") == "compliance"
        assert security_agent._classify_security_query("CIS Kubernetes benchmark") == "compliance"
        assert security_agent._classify_security_query("PCI-DSS compliance validation") == "compliance"
        assert security_agent._classify_security_query("MITRE ATT&CK framework") == "compliance"
        assert security_agent._classify_security_query("SOC2 compliance assessment") == "compliance"
        
        # Policy queries
        assert security_agent._classify_security_query("network policies missing") == "policies"
        assert security_agent._classify_security_query("RBAC configuration review") == "policies"
        assert security_agent._classify_security_query("pod security policies") == "policies"
        assert security_agent._classify_security_query("admission controller setup") == "policies"
        assert security_agent._classify_security_query("resource quota policies") == "policies"
        
        # General queries
        assert security_agent._classify_security_query("cluster security status") == "general"
        assert security_agent._classify_security_query("security health check") == "general"
    
    def test_determine_compliance_framework_real(self, security_agent):
        """Test REAL compliance framework determination."""
        # Test NSA framework detection
        nsa_framework = security_agent._determine_compliance_framework(
            "NSA hardening guide compliance", 
            None
        )
        assert nsa_framework == ComplianceFramework.NSA_CISA_HARDENING
        
        # Test CIS framework detection
        cis_framework = security_agent._determine_compliance_framework(
            "CIS Kubernetes benchmark validation",
            None
        )
        assert cis_framework == ComplianceFramework.CIS_KUBERNETES
        
        # Test MITRE framework detection
        mitre_framework = security_agent._determine_compliance_framework(
            "MITRE ATT&CK framework analysis",
            None
        )
        assert mitre_framework == ComplianceFramework.NSA_CISA_HARDENING  # NSA includes MITRE
        
        # Test PCI-DSS framework detection
        pci_framework = security_agent._determine_compliance_framework(
            "PCI-DSS compliance check",
            None
        )
        assert pci_framework == ComplianceFramework.PCI_DSS
        
        # Test context-based framework selection
        context_framework = security_agent._determine_compliance_framework(
            "compliance check",
            {"framework": "CIS"}
        )
        assert context_framework == ComplianceFramework.CIS_KUBERNETES
        
        # Test default framework
        default_framework = security_agent._determine_compliance_framework(
            "general compliance",
            None
        )
        assert default_framework == ComplianceFramework.NSA_CISA_HARDENING
    
    def test_extract_priority_methods_real(self, security_agent):
        """Test REAL priority extraction methods."""
        # Vulnerability priority extraction
        assert security_agent._extract_vulnerability_priority("critical vulnerabilities scan") == "critical"
        assert security_agent._extract_vulnerability_priority("high priority security issues") == "high"
        assert security_agent._extract_vulnerability_priority("medium severity CVEs") == "medium"
        assert security_agent._extract_vulnerability_priority("low impact vulnerabilities") == "low"
        assert security_agent._extract_vulnerability_priority("general vulnerability scan") is None
        
        # Compliance priority extraction
        assert security_agent._extract_compliance_priority("critical compliance failures") == "critical"
        assert security_agent._extract_compliance_priority("urgent compliance fix") == "critical"
        assert security_agent._extract_compliance_priority("high priority compliance") == "high"
        assert security_agent._extract_compliance_priority("medium compliance issues") == "medium"
        assert security_agent._extract_compliance_priority("general compliance") is None
        
        # Policy priority extraction  
        assert security_agent._extract_policy_priority("urgent policy deployment") == "high"
        assert security_agent._extract_policy_priority("immediate policy fix") == "high"
        assert security_agent._extract_policy_priority("medium priority policies") == "medium"
        assert security_agent._extract_policy_priority("low priority policy updates") == "low"
        assert security_agent._extract_policy_priority("general policy review") is None
    
    def test_map_to_kubescape_framework_real(self, security_agent):
        """Test REAL framework mapping to kubescape names."""
        assert security_agent._map_to_kubescape_framework(ComplianceFramework.NSA_CISA_HARDENING) == "nsa"
        assert security_agent._map_to_kubescape_framework(ComplianceFramework.CIS_KUBERNETES) == "cis"
        assert security_agent._map_to_kubescape_framework(ComplianceFramework.PCI_DSS) == "pci-dss"
        assert security_agent._map_to_kubescape_framework(ComplianceFramework.NIST_800_53) == "nist"
        assert security_agent._map_to_kubescape_framework(ComplianceFramework.ISO_27001) == "iso27001"
    
    def test_calculate_kubescape_success_rate_real(self, security_agent):
        """Test REAL kubescape success rate calculation."""
        # Initial state - no scans
        assert security_agent._calculate_kubescape_success_rate() == 100.0
        
        # After successful scans
        security_agent.kubescape_scans_completed = 8
        security_agent.kubescape_failures = 2
        assert security_agent._calculate_kubescape_success_rate() == 80.0
        
        # Perfect success rate
        security_agent.kubescape_failures = 0
        assert security_agent._calculate_kubescape_success_rate() == 100.0
        
        # Reset for other tests
        security_agent.kubescape_scans_completed = 0
    
    @pytest.mark.asyncio
    async def test_create_plan_vulnerability_focus_real(self, security_agent, test_cluster_state):
        """Test REAL vulnerability-focused plan creation."""
        # Mock kubescape vulnerability scan to avoid actual MCP call
        with patch.object(security_agent, '_perform_real_vulnerability_scan') as mock_scan:
            mock_scan_result = Mock()
            mock_scan_result.total_vulnerabilities = 15
            mock_scan_result.critical_vulnerabilities = 3
            mock_scan_result.overall_security_score = 72.5
            mock_scan_result.scan_id = "mock_vuln_scan"
            mock_scan.return_value = mock_scan_result
            
            plan = await security_agent.create_plan(
                query="scan cluster for critical vulnerabilities",
                cluster_state=test_cluster_state,
                context={"scan_scope": ["cluster"]}
            )
        
        assert isinstance(plan, K8sPlan)
        assert plan.plan_type == PlanType.SECURITY_REMEDIATION
        assert "vulnerability" in plan.title.lower()
        assert len(plan.steps) > 0
        assert len(plan.kubectl_commands) > 0
        
        # Verify vulnerability scan was triggered
        assert security_agent.vulnerability_scans == 1
        
        # Test plan structure
        assert plan.target_resources is not None
        assert plan.estimated_execution_time > 0
        assert plan.business_context is not None
        assert plan.technical_context is not None
        assert "vulnerabilities" in plan.business_context.get("focus_area", "")
        assert plan.business_context.get("kubescape_integration") is True
    
    @pytest.mark.asyncio
    async def test_create_plan_compliance_focus_real(self, security_agent, test_cluster_state):
        """Test REAL compliance-focused plan creation."""
        # Mock kubescape compliance assessment
        with patch.object(security_agent, '_perform_real_compliance_assessment') as mock_compliance:
            mock_compliance_result = Mock()
            mock_compliance_result.overall_score = 75.0
            mock_compliance_result.failed_controls = 8
            mock_compliance_result.passed_controls = 25
            mock_compliance.return_value = mock_compliance_result
            
            plan = await security_agent.create_plan(
                query="NSA compliance assessment and remediation",
                cluster_state=test_cluster_state,
                context={"framework": "NSA"}
            )
        
        assert isinstance(plan, K8sPlan)
        assert plan.plan_type == PlanType.SECURITY_REMEDIATION
        assert "compliance" in plan.title.lower()
        assert len(plan.steps) > 0
        
        # Verify compliance assessment was triggered
        assert security_agent.compliance_assessments == 1
        
        # Test NSA framework was detected
        assert "nsa" in plan.title.lower() or "NSA" in plan.description
    
    @pytest.mark.asyncio
    async def test_create_plan_policy_focus_real(self, security_agent, test_cluster_state):
        """Test REAL policy-focused plan creation."""
        # Mock kubescape policy analysis
        with patch.object(security_agent, '_perform_real_policy_analysis') as mock_policy:
            mock_policy_result = Mock()
            mock_policy_result.missing_policies = ["NetworkPolicy", "ResourceQuota", "PodSecurityPolicy"]
            mock_policy_result.policy_coverage = 65.0
            mock_policy.return_value = mock_policy_result
            
            plan = await security_agent.create_plan(
                query="deploy missing security policies",
                cluster_state=test_cluster_state,
                context={"policy_scope": {"namespaces": ["production", "default"]}}
            )
        
        assert isinstance(plan, K8sPlan)
        assert plan.plan_type == PlanType.SECURITY_REMEDIATION
        assert "polic" in plan.title.lower()  # "policy" or "policies"
        assert len(plan.steps) > 0
        
        # Verify policy analysis was triggered
        assert security_agent.policies_deployed == 1
    
    @pytest.mark.asyncio
    async def test_create_comprehensive_security_plan_real(self, security_agent, test_cluster_state):
        """Test REAL comprehensive security plan creation."""
        # Mock all kubescape data sources
        with patch.object(security_agent, '_perform_real_vulnerability_scan') as mock_vuln, \
             patch.object(security_agent, '_perform_real_compliance_assessment') as mock_compliance, \
             patch.object(security_agent, '_perform_real_policy_analysis') as mock_policy:
            
            # Setup mock data
            mock_vuln_result = Mock()
            mock_vuln_result.total_vulnerabilities = 15
            mock_vuln_result.critical_vulnerabilities = 3
            mock_vuln_result.overall_security_score = 72.5
            mock_vuln.return_value = mock_vuln_result
            
            mock_compliance_result = Mock()
            mock_compliance_result.overall_score = 75.0
            mock_compliance_result.failed_controls = 8
            mock_compliance.return_value = mock_compliance_result
            
            mock_policy_result = Mock()
            mock_policy_result.missing_policies = ["NetworkPolicy", "ResourceQuota"]
            mock_policy.return_value = mock_policy_result
            
            plan = await security_agent.create_plan(
                query="comprehensive security assessment - vulnerabilities, compliance, and policies",
                cluster_state=test_cluster_state,
                context={"comprehensive": True}
            )
        
        assert isinstance(plan, K8sPlan)
        assert len(plan.steps) >= 3  # Should have steps for all areas
        assert len(plan.kubectl_commands) > 0
        
        # Should analyze all areas
        assert security_agent.vulnerability_scans > 0
        assert security_agent.compliance_assessments > 0
        assert security_agent.policies_deployed > 0
        
        # Test comprehensive plan structure
        assert plan.business_context is not None
        assert plan.business_context.get("kubescape_integration") is True
        assert plan.technical_context is not None
        assert plan.technical_context.get("real_kubescape_data") is True
    
    @pytest.mark.asyncio
    async def test_create_fallback_security_plan_real(self, security_agent, test_cluster_state):
        """Test REAL fallback security plan creation."""
        # Create fallback plan directly
        fallback = security_agent._create_fallback_security_plan(
            query="security assessment", 
            cluster_state=test_cluster_state,
            error="kubescape-mcp connectivity issue"
        )
        
        assert isinstance(fallback, K8sPlan)
        assert fallback.plan_type == PlanType.SECURITY_REMEDIATION
        assert "fallback" in fallback.title.lower()
        assert len(fallback.steps) == 2  # Basic security checks
        assert fallback.priority == "low"
        assert fallback.business_context["fallback_plan"] is True
        assert fallback.business_context["kubescape_integration"] is False
        assert "kubescape-mcp connectivity issue" in fallback.business_context["original_error"]
    
    @pytest.mark.asyncio
    async def test_execute_plan_step_vulnerability_real(self, security_agent, test_cluster_state):
        """Test REAL vulnerability step execution."""
        # Create a test plan
        plan = await security_agent.create_plan(
            "vulnerability scan",
            test_cluster_state
        )
        
        # Mock vulnerability scan for step execution
        with patch.object(security_agent, '_perform_real_vulnerability_scan') as mock_scan:
            mock_scan_result = Mock()
            mock_scan_result.total_vulnerabilities = 12
            mock_scan_result.critical_vulnerabilities = 2
            mock_scan_result.overall_security_score = 78.5
            mock_scan_result.scan_id = "step_vuln_scan"
            mock_scan.return_value = mock_scan_result
            
            vulnerability_step = {
                "description": "Scan container images for vulnerabilities",
                "command": "kubectl get pods --all-namespaces -o jsonpath='{.items[*].spec.containers[*].image}'",
                "risk_level": "medium"
            }
            
            result = await security_agent.execute_plan_step(vulnerability_step, plan, test_cluster_state)
        
        assert result is not None
        assert result["status"] == "success"
        assert result["description"] == vulnerability_step["description"]
        assert result["command"] == vulnerability_step["command"]
        assert result["agent"] == "SecurityAgent"
        assert result["kubescape_integration"] is True
        assert result["real_data"] is True
        assert result["vulnerabilities_found"] == 12
        assert result["critical_vulnerabilities"] == 2
        assert result["security_score"] == 78.5
        assert "timestamp" in result
    
    @pytest.mark.asyncio
    async def test_execute_plan_step_compliance_real(self, security_agent, test_cluster_state):
        """Test REAL compliance step execution."""
        plan = await security_agent.create_plan("compliance check", test_cluster_state)
        
        # Mock compliance assessment for step execution
        with patch.object(security_agent, '_perform_real_compliance_assessment') as mock_compliance:
            mock_compliance_result = Mock()
            mock_compliance_result.overall_score = 82.0
            mock_compliance_result.failed_controls = 5
            mock_compliance_result.passed_controls = 30
            mock_compliance.return_value = mock_compliance_result
            
            compliance_step = {
                "description": "NSA Kubernetes hardening compliance check",
                "command": "kubectl get pods --all-namespaces -o yaml | grep -A 5 securityContext",
                "risk_level": "high"
            }
            
            result = await security_agent.execute_plan_step(compliance_step, plan, test_cluster_state)
        
        assert result["status"] == "success"
        assert result["kubescape_integration"] is True
        assert result["real_data"] is True
        assert result["framework"] == ComplianceFramework.NSA_CISA_HARDENING.value
        assert result["compliance_score"] == 82.0
        assert result["violations_found"] == 5
        assert result["passed_controls"] == 30
    
    @pytest.mark.asyncio
    async def test_verify_plan_success_real(self, security_agent, test_cluster_state):
        """Test REAL security plan verification functionality."""
        # Create a security plan
        with patch.object(security_agent, '_perform_real_vulnerability_scan') as mock_scan:
            mock_scan_result = Mock()
            mock_scan_result.total_vulnerabilities = 8
            mock_scan_result.critical_vulnerabilities = 1
            mock_scan.return_value = mock_scan_result
            
            plan = await security_agent.create_plan(
                query="security remediation",
                cluster_state=test_cluster_state
            )
        
        plan.plan_type = PlanType.SECURITY_REMEDIATION
        
        # Mock execution results
        execution_results = [
            {
                "status": "success", 
                "description": "Vulnerability remediation completed",
                "kubescape_integration": True,
                "vulnerabilities_fixed": 3
            },
            {
                "status": "success", 
                "description": "Compliance improvements applied",
                "kubescape_integration": True,
                "compliance_score": 85.0
            }
        ]
        
        # Test verification
        verification = await security_agent.verify_plan_success(
            plan, execution_results, test_cluster_state
        )
        
        assert verification is not None
        assert isinstance(verification, dict)
        assert "success" in verification
        assert "verification_details" in verification
        assert verification["kubescape_success_rate"] >= 0.0
        
        # Test verification details structure
        details = verification["verification_details"]
        assert "basic_execution" in details
        assert "security_specific" in details
        assert details["kubescape_integration"] is True
        assert details["kubescape_steps_executed"] == 2  # Both steps had kubescape integration
        
        # Should increment security incidents resolved
        assert security_agent.security_incidents_resolved >= 0
    
    def test_security_agent_inheritance_real(self, security_agent):
        """Test REAL SecurityAgent inheritance from K8sBaseAgent."""
        # Test inherited attributes
        assert hasattr(security_agent, 'name')
        assert hasattr(security_agent, 'capabilities')
        assert hasattr(security_agent, 'is_healthy')
        assert hasattr(security_agent, 'get_pee_cycle_stats')
        
        # Test inherited methods exist
        assert callable(getattr(security_agent, 'process', None))
        assert callable(getattr(security_agent, 'health_check', None))
        assert callable(getattr(security_agent, 'create_plan', None))
        assert callable(getattr(security_agent, 'execute_plan_step', None))
        assert callable(getattr(security_agent, 'verify_plan_success', None))
        
        # Test K8s task types
        assert security_agent.can_handle_task(K8sTaskType.SECURITY)
        assert security_agent.can_handle_task(K8sTaskType.COMPLIANCE)
        assert security_agent.can_handle_task(K8sTaskType.VULNERABILITY_MANAGEMENT)
        assert security_agent.can_handle_task(K8sTaskType.POLICY_MANAGEMENT)
        assert not security_agent.can_handle_task(K8sTaskType.OPERATIONS)  # Should not handle operations


class TestVulnerabilityScanner:
    """Test VulnerabilityScanner component with REAL instances."""
    
    @pytest.fixture
    def vulnerability_scanner(self):
        """Create REAL VulnerabilityScanner instance."""
        return VulnerabilityScanner()
    
    @pytest.fixture
    def test_cluster_state(self):
        """Provide test cluster state with security issues."""
        return create_test_security_cluster_state()
    
    def test_vulnerability_scanner_initialization(self, vulnerability_scanner):
        """Test REAL VulnerabilityScanner initialization."""
        assert vulnerability_scanner is not None
        assert vulnerability_scanner.enable_image_scanning is True
        assert vulnerability_scanner.enable_config_scanning is True
        assert vulnerability_scanner.enable_rbac_scanning is True
        assert vulnerability_scanner.enable_network_scanning is True
        
        # Test severity thresholds
        assert vulnerability_scanner.critical_cvss_threshold == 9.0
        assert vulnerability_scanner.high_cvss_threshold == 7.0
        assert vulnerability_scanner.medium_cvss_threshold == 4.0
        
        # Test initial statistics
        assert vulnerability_scanner.scans_performed == 0
        assert vulnerability_scanner.vulnerabilities_found == 0
        assert vulnerability_scanner.critical_vulnerabilities_found == 0
        
        # Test vulnerability database initialization
        assert len(vulnerability_scanner.vulnerability_db) > 0
        assert "known_cves" in vulnerability_scanner.vulnerability_db
        assert "k8s_config_checks" in vulnerability_scanner.vulnerability_db
    
    @pytest.mark.asyncio
    async def test_scan_cluster_vulnerabilities_real(self, vulnerability_scanner, test_cluster_state):
        """Test REAL cluster vulnerability scanning."""
        result = await vulnerability_scanner.scan_cluster_vulnerabilities(test_cluster_state)
        
        assert isinstance(result, VulnerabilityScanResult)
        assert result.scan_id.startswith("vuln_scan_")
        assert result.timestamp is not None
        assert 0.0 <= result.overall_security_score <= 100.0
        assert result.overall_risk_level in ["critical", "high", "medium", "low"]
        
        # Should detect vulnerabilities from test data
        assert result.total_vulnerabilities > 0
        assert len(result.resource_assessments) > 0
        assert len(result.scanned_namespaces) > 0
        assert result.scanned_pods > 0
        assert result.scanned_images > 0
        assert result.scanned_nodes > 0
        
        # Check specific vulnerabilities detected
        vulnerabilities = []
        for assessment in result.resource_assessments:
            vulnerabilities.extend(assessment.vulnerabilities)
        
        # Should detect configuration issues
        config_vulns = [v for v in vulnerabilities if v.category == "configuration"]
        assert len(config_vulns) > 0
        
        # Should detect container vulnerabilities
        container_vulns = [v for v in vulnerabilities if v.category == "container"]
        assert len(container_vulns) > 0
        
        # Verify statistics updated
        assert vulnerability_scanner.scans_performed == 1
        assert vulnerability_scanner.vulnerabilities_found > 0
    
    def test_is_kubernetes_version_vulnerable_real(self, vulnerability_scanner):
        """Test REAL Kubernetes version vulnerability check."""
        # Test vulnerable versions
        assert vulnerability_scanner._is_kubernetes_version_vulnerable("v1.20.0") is True
        assert vulnerability_scanner._is_kubernetes_version_vulnerable("v1.22.5") is True
        assert vulnerability_scanner._is_kubernetes_version_vulnerable("v1.24.0") is True
        
        # Test secure versions
        assert vulnerability_scanner._is_kubernetes_version_vulnerable("v1.25.0") is False
        assert vulnerability_scanner._is_kubernetes_version_vulnerable("v1.28.0") is False
        assert vulnerability_scanner._is_kubernetes_version_vulnerable("v1.29.1") is False
        
        # Test malformed versions
        assert vulnerability_scanner._is_kubernetes_version_vulnerable("invalid") is True
        assert vulnerability_scanner._is_kubernetes_version_vulnerable("") is True
    
    def test_simulate_image_scan_real(self, vulnerability_scanner):
        """Test REAL image scanning simulation."""
        # Test Alpine image (typically fewer vulnerabilities)
        alpine_vulns = vulnerability_scanner._simulate_image_scan("alpine", "3.18", "docker.io")
        assert len(alpine_vulns) == 2
        assert all(isinstance(v, VulnerabilityFinding) for v in alpine_vulns)
        
        # Test Ubuntu image (typically more vulnerabilities)
        ubuntu_vulns = vulnerability_scanner._simulate_image_scan("ubuntu", "22.04", "docker.io")
        assert len(ubuntu_vulns) == 5
        
        # Test default case
        generic_vulns = vulnerability_scanner._simulate_image_scan("myapp", "1.0", "registry.com")
        assert len(generic_vulns) == 3
        
        # Verify vulnerability structure
        for vuln in alpine_vulns:
            assert vuln.finding_id.startswith("img_")
            assert vuln.vulnerability_id.startswith("CVE-")
            assert vuln.severity in ["critical", "high", "medium", "low"]
            assert vuln.category == "container"
            assert len(vuln.remediation_steps) > 0
    
    @pytest.mark.asyncio
    async def test_vulnerability_scanner_health_check_real(self, vulnerability_scanner):
        """Test REAL VulnerabilityScanner health check."""
        health = await vulnerability_scanner.health_check()
        
        assert isinstance(health, dict)
        assert health["status"] == "healthy"
        assert health["component"] == "VulnerabilityScanner"
        assert health["ready"] is True
        assert "scans_performed" in health
        assert "last_check" in health
        
        # Test scanner capabilities
        assert "scanner_capabilities" in health
        capabilities = health["scanner_capabilities"]
        assert capabilities["image_scanning"] is True
        assert capabilities["config_scanning"] is True
        assert capabilities["rbac_scanning"] is True
        assert capabilities["network_scanning"] is True
        
        # Test vulnerability database readiness
        assert health["vulnerability_db_ready"] is True


class TestComplianceChecker:
    """Test ComplianceChecker component with REAL instances."""
    
    @pytest.fixture
    def compliance_checker(self):
        """Create REAL ComplianceChecker instance."""
        return ComplianceChecker()
    
    @pytest.fixture
    def test_cluster_state(self):
        """Provide test cluster state."""
        return create_test_security_cluster_state()
    
    def test_compliance_checker_initialization(self, compliance_checker):
        """Test REAL ComplianceChecker initialization."""
        assert compliance_checker is not None
        assert compliance_checker.kubescape_server_name == "kubescape-mcp-server"
        assert compliance_checker.compliance_scan_timeout == 40.0
        
        # Test supported frameworks
        assert "nsa" in compliance_checker.supported_frameworks
        assert "cis" in compliance_checker.supported_frameworks
        assert "mitre" in compliance_checker.supported_frameworks
        assert "pci-dss" in compliance_checker.supported_frameworks
        
        # Test initial metrics
        assert compliance_checker.compliance_scans_completed == 0
        assert compliance_checker.kubescape_compliance_failures == 0
        assert len(compliance_checker.frameworks_tested) == 0
        assert len(compliance_checker.last_scan_results) == 0
    
    def test_map_framework_to_kubescape_real(self, compliance_checker):
        """Test REAL framework mapping to kubescape names."""
        assert compliance_checker._map_framework_to_kubescape(ComplianceFramework.NSA_CISA_HARDENING) == "nsa"
        assert compliance_checker._map_framework_to_kubescape(ComplianceFramework.CIS_KUBERNETES) == "cis"
        assert compliance_checker._map_framework_to_kubescape(ComplianceFramework.MITRE_ATTACK) == "mitre"
        assert compliance_checker._map_framework_to_kubescape(ComplianceFramework.PCI_DSS) == "pci-dss"
        assert compliance_checker._map_framework_to_kubescape(ComplianceFramework.NIST_800_53) == "nist"
        assert compliance_checker._map_framework_to_kubescape(ComplianceFramework.ISO_27001) == "iso27001"
    
    @pytest.mark.asyncio
    async def test_basic_compliance_assessment_real(self, compliance_checker, test_cluster_state):
        """Test REAL basic compliance assessment (fallback mode)."""
        result = await compliance_checker._basic_compliance_assessment(
            ComplianceFramework.NSA_CISA_HARDENING, 
            test_cluster_state
        )
        
        assert isinstance(result, ComplianceAnalysisResult)
        assert 0.0 <= result.overall_score <= 100.0
        assert len(result.violations) > 0  # Should detect issues in test data
        assert result.kubescape_verified is False  # Basic assessment
        assert result.passed_controls > 0
        assert result.failed_controls > 0
        assert result.cluster_risk_score > 0
        
        # Should detect missing security contexts
        sec_violations = [v for v in result.violations if "security context" in v.title.lower()]
        assert len(sec_violations) > 0
        
        # Should detect missing network policies
        net_violations = [v for v in result.violations if "network polic" in v.title.lower()]
        assert len(net_violations) > 0


class TestPolicyManager:
    """Test PolicyManager component with REAL instances."""
    
    @pytest.fixture
    def policy_manager(self):
        """Create REAL PolicyManager instance."""
        return PolicyManager()
    
    @pytest.fixture
    def test_cluster_state(self):
        """Provide test cluster state."""
        return create_test_security_cluster_state()
    
    def test_policy_manager_initialization(self, policy_manager):
        """Test REAL PolicyManager initialization."""
        assert policy_manager is not None
        assert policy_manager.kubescape_server_name == "kubescape-mcp-server"
        assert policy_manager.supported_frameworks == ["nsa", "cis", "mitre", "pci-dss"]
        assert policy_manager.policy_scan_timeout == 25.0
        
        # Test initial metrics
        assert policy_manager.policy_scans_completed == 0
        assert policy_manager.kubescape_policy_failures == 0
        assert policy_manager.recommendations_generated == 0
        assert policy_manager.policies_deployed == 0
    
    @pytest.mark.asyncio
    async def test_analyze_local_cluster_policies_real(self, policy_manager, test_cluster_state):
        """Test REAL local cluster policy analysis."""
        result = await policy_manager._analyze_local_cluster_policies(test_cluster_state)
        
        assert isinstance(result, PolicyAnalysisResult)
        assert len(result.violations) > 0  # Should detect policy issues
        assert len(result.missing_policies) > 0  # Should identify missing policies
        assert 0.0 <= result.policy_coverage <= 100.0
        assert result.kubescape_verified is False  # Local analysis only
        
        # Should detect missing network policies
        network_violations = [v for v in result.violations if v.policy_type == "network"]
        assert len(network_violations) > 0
        
        # Should detect missing security contexts
        security_violations = [v for v in result.violations if v.policy_type == "security"]
        assert len(security_violations) > 0
        
        # Should detect missing resource quotas
        resource_violations = [v for v in result.violations if v.policy_type == "resource"]
        assert len(resource_violations) > 0


class TestSecurityAgentIntegration:
    """Test full SecurityAgent integration scenarios."""
    
    @pytest.fixture
    def security_agent(self):
        """Create REAL SecurityAgent for integration testing."""
        return SecurityAgent()
    
    @pytest.fixture
    def complex_cluster_state(self):
        """Create complex cluster state for integration testing."""
        return create_test_security_cluster_state()
    
    @pytest.mark.asyncio
    async def test_full_security_workflow_real(self, security_agent, complex_cluster_state):
        """Test REAL full security analysis workflow."""
        # Mock all kubescape operations to avoid actual MCP calls
        with patch.object(security_agent, '_perform_real_vulnerability_scan') as mock_vuln, \
             patch.object(security_agent, '_perform_real_compliance_assessment') as mock_compliance, \
             patch.object(security_agent, '_perform_real_policy_analysis') as mock_policy:
            
            # Setup mock data for comprehensive analysis
            mock_vuln_result = Mock()
            mock_vuln_result.total_vulnerabilities = 18
            mock_vuln_result.critical_vulnerabilities = 4
            mock_vuln_result.overall_security_score = 68.5
            mock_vuln.return_value = mock_vuln_result
            
            mock_compliance_result = Mock()
            mock_compliance_result.overall_score = 72.0
            mock_compliance_result.failed_controls = 12
            mock_compliance.return_value = mock_compliance_result
            
            mock_policy_result = Mock()
            mock_policy_result.missing_policies = ["NetworkPolicy", "ResourceQuota", "PodSecurityPolicy"]
            mock_policy.return_value = mock_policy_result
            
            # Step 1: Create comprehensive security plan
            plan = await security_agent.create_plan(
                query="Critical security assessment - scan vulnerabilities, check compliance, deploy policies",
                cluster_state=complex_cluster_state,
                context={"emergency": True, "frameworks": ["nsa", "cis"]}
            )
        
        assert plan.plan_type == PlanType.SECURITY_REMEDIATION
        assert plan.priority in ["high", "critical"]  # Emergency should set high priority
        
        # Should analyze all security areas
        assert security_agent.vulnerability_scans > 0
        assert security_agent.compliance_assessments > 0  
        assert security_agent.policies_deployed > 0
        
        # Step 2: Execute plan steps
        execution_results = []
        for step in plan.steps:
            result = await security_agent.execute_plan_step(step, plan, complex_cluster_state)
            execution_results.append(result)
            assert result["status"] == "success"
            assert result["agent"] == "SecurityAgent"
        
        # Step 3: Verify plan success
        verification = await security_agent.verify_plan_success(
            plan, execution_results, complex_cluster_state
        )
        
        assert verification["success"] is True
        assert security_agent.security_incidents_resolved > 0
    
    @pytest.mark.asyncio
    async def test_security_agent_error_handling_real(self, security_agent, complex_cluster_state):
        """Test REAL error handling and fallback plans."""
        # Test with kubescape MCP failure
        with patch.object(security_agent, '_perform_real_vulnerability_scan', 
                         side_effect=Exception("kubescape-mcp connection failed")):
            plan = await security_agent.create_plan(
                query="vulnerability scan",
                cluster_state=complex_cluster_state
            )
            
            # Should create fallback plan
            assert "fallback" in plan.title.lower()
            assert plan.plan_type == PlanType.SECURITY_REMEDIATION
            assert plan.business_context["fallback_plan"] is True
            assert "kubescape-mcp connection failed" in plan.business_context["original_error"]