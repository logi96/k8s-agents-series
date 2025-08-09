"""Basic Tests for SecurityAgent - Simplified Real Implementation.

Focused test suite for SecurityAgent covering essential functionality.
Target: 15-20 test cases to contribute to overall coverage.
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, Mock, patch
from typing import Any, Dict, List, Optional

from agents.security_agent import SecurityAgent
from agents.security_agent.vulnerability_scanner import VulnerabilityScanner
from agents.security_agent.compliance_checker import ComplianceChecker, ComplianceFramework  
from agents.security_agent.policy_manager import PolicyManager
from agents.shared.cluster_state_models import (
    ClusterState, NodeInfo, PodInfo, NamespaceInfo, NodeStatus, PodPhase,
    ResourceUsage, SecurityScanResult, SecurityVulnerability, SecuritySeverity
)
from agents.shared.evaluation_models import K8sPlan, PlanType
from agents.shared.k8s_models import K8sTaskType


def create_simple_security_cluster_state() -> ClusterState:
    """Create a simple test cluster state with basic security data."""
    
    # Create test pods with security issues
    test_pods = [
        PodInfo(
            name="insecure-pod",
            namespace="default",
            phase=PodPhase.RUNNING,
            restart_count=0,
            resource_usage=ResourceUsage(
                cpu_usage_percent=50.0,
                memory_usage_percent=60.0,
                cpu_cores=1,
                memory_gb=2,
                cpu_limit="1",
                memory_limit="2Gi"
            ),
            containers=[
                {
                    "name": "nginx",
                    "image": "nginx:1.20",  # Potentially vulnerable
                    "securityContext": {}  # Missing security context
                }
            ],
            owner_kind="Deployment",
            owner_name="insecure-deployment",
            node_name="worker-1",
            conditions=[{"type": "Ready", "status": "True"}],
            labels={"app": "insecure-app"},
            annotations={}
        ),
        PodInfo(
            name="secure-pod",
            namespace="production",
            phase=PodPhase.RUNNING,
            restart_count=0,
            resource_usage=ResourceUsage(
                cpu_usage_percent=30.0,
                memory_usage_percent=40.0,
                cpu_cores=1,
                memory_gb=2,
                cpu_limit="1",
                memory_limit="2Gi"
            ),
            containers=[
                {
                    "name": "nginx",
                    "image": "nginx:1.25.3",  # Latest secure version
                    "securityContext": {
                        "runAsNonRoot": True,
                        "runAsUser": 1000
                    }
                }
            ],
            owner_kind="Deployment",
            owner_name="secure-deployment",
            node_name="worker-2",
            conditions=[{"type": "Ready", "status": "True"}],
            labels={"app": "secure-app"},
            annotations={}
        )
    ]
    
    # Create test namespaces
    test_namespaces = [
        NamespaceInfo(name="default", labels={}),
        NamespaceInfo(name="production", labels={"env": "prod"}),
        NamespaceInfo(name="kube-system", labels={"name": "kube-system"})
    ]
    
    # Create test nodes
    test_nodes = [
        NodeInfo(
            name="worker-1",
            status=NodeStatus.READY,
            version="v1.28.0",
            resource_usage=ResourceUsage(
                cpu_usage_percent=70.0,
                memory_usage_percent=65.0,
                cpu_cores=4,
                memory_gb=8
            ),
            labels={"node-type": "worker"},
            conditions=[{"type": "Ready", "status": "True"}]
        )
    ]
    
    return ClusterState(
        cluster_id="test-cluster",
        timestamp=datetime.now(),
        nodes=test_nodes,
        pods=test_pods,
        namespaces=test_namespaces,
        metrics=[],
        security_scans=[],
        overall_security_score=75.0,
        critical_security_issues=["Missing security contexts in default namespace"],
        error_patterns=[],
        alerts=[],
        events=[]
    )


class TestSecurityAgentBasic:
    """Basic SecurityAgent functionality tests."""
    
    @pytest.fixture
    def security_agent(self):
        """Create REAL SecurityAgent instance."""
        return SecurityAgent()
    
    @pytest.fixture
    def test_cluster_state(self):
        """Provide simple test cluster state."""
        return create_simple_security_cluster_state()
    
    def test_security_agent_initialization(self, security_agent):
        """Test SecurityAgent initialization."""
        assert security_agent is not None
        assert security_agent.name == "SecurityAgent"
        
        # Test capabilities
        assert K8sTaskType.SECURITY in security_agent.capabilities
        assert K8sTaskType.COMPLIANCE in security_agent.capabilities
        assert K8sTaskType.VULNERABILITY_MANAGEMENT in security_agent.capabilities
        assert K8sTaskType.POLICY_MANAGEMENT in security_agent.capabilities
        
        # Test components
        assert isinstance(security_agent.vulnerability_scanner, VulnerabilityScanner)
        assert isinstance(security_agent.compliance_checker, ComplianceChecker)
        assert isinstance(security_agent.policy_manager, PolicyManager)
        
        # Test configuration
        assert security_agent.default_resource_type == "security"
        assert security_agent.kubescape_server_name == "kubescape-mcp-server"
        
        # Test initial metrics
        assert security_agent.vulnerability_scans == 0
        assert security_agent.compliance_assessments == 0
        assert security_agent.policies_deployed == 0
    
    def test_classify_security_query_basic(self, security_agent):
        """Test basic security query classification."""
        # Vulnerability queries
        assert security_agent._classify_security_query("scan for vulnerabilities") == "vulnerabilities"
        assert security_agent._classify_security_query("check CVE issues") == "vulnerabilities"
        assert security_agent._classify_security_query("security holes") == "vulnerabilities"
        
        # Compliance queries
        assert security_agent._classify_security_query("NSA compliance") == "compliance"
        assert security_agent._classify_security_query("CIS benchmark") == "compliance" 
        assert security_agent._classify_security_query("compliance check") == "compliance"
        
        # Policy queries
        assert security_agent._classify_security_query("network policies") == "policies"
        assert security_agent._classify_security_query("RBAC review") == "policies"
        assert security_agent._classify_security_query("pod security policies") == "policies"
        
        # General queries
        assert security_agent._classify_security_query("security status") == "general"
        assert security_agent._classify_security_query("cluster health") == "general"
    
    def test_determine_compliance_framework(self, security_agent):
        """Test compliance framework determination."""
        # NSA framework
        assert security_agent._determine_compliance_framework("NSA hardening", None) == ComplianceFramework.NSA_CISA_HARDENING
        
        # CIS framework
        assert security_agent._determine_compliance_framework("CIS benchmark", None) == ComplianceFramework.CIS_KUBERNETES
        
        # PCI-DSS framework  
        assert security_agent._determine_compliance_framework("PCI-DSS compliance", None) == ComplianceFramework.PCI_DSS
        
        # Context-based
        context_result = security_agent._determine_compliance_framework("compliance", {"framework": "CIS"})
        assert context_result == ComplianceFramework.CIS_KUBERNETES
        
        # Default
        assert security_agent._determine_compliance_framework("general", None) == ComplianceFramework.NSA_CISA_HARDENING
    
    def test_extract_priority_methods(self, security_agent):
        """Test priority extraction methods."""
        # Vulnerability priorities
        assert security_agent._extract_vulnerability_priority("critical vulnerabilities") == "critical"
        assert security_agent._extract_vulnerability_priority("high priority scan") == "high"
        assert security_agent._extract_vulnerability_priority("medium severity") == "medium"
        assert security_agent._extract_vulnerability_priority("low impact") == "low"
        assert security_agent._extract_vulnerability_priority("scan cluster") is None
        
        # Compliance priorities
        assert security_agent._extract_compliance_priority("critical compliance") == "critical"
        assert security_agent._extract_compliance_priority("urgent fix") == "critical"
        assert security_agent._extract_compliance_priority("high priority") == "high"
        assert security_agent._extract_compliance_priority("compliance check") is None
        
        # Policy priorities
        assert security_agent._extract_policy_priority("urgent policy") == "high"
        assert security_agent._extract_policy_priority("immediate fix") == "high"
        assert security_agent._extract_policy_priority("medium priority") == "medium"
        assert security_agent._extract_policy_priority("policy review") is None
    
    def test_map_to_kubescape_framework(self, security_agent):
        """Test framework mapping to kubescape."""
        assert security_agent._map_to_kubescape_framework(ComplianceFramework.NSA_CISA_HARDENING) == "nsa"
        assert security_agent._map_to_kubescape_framework(ComplianceFramework.CIS_KUBERNETES) == "cis"
        assert security_agent._map_to_kubescape_framework(ComplianceFramework.PCI_DSS) == "pci-dss"
        assert security_agent._map_to_kubescape_framework(ComplianceFramework.NIST_800_53) == "nist"
    
    def test_calculate_kubescape_success_rate(self, security_agent):
        """Test success rate calculation."""
        # Initial state
        assert security_agent._calculate_kubescape_success_rate() == 100.0
        
        # With some failures
        security_agent.kubescape_scans_completed = 8
        security_agent.kubescape_failures = 2
        assert security_agent._calculate_kubescape_success_rate() == 80.0
        
        # Perfect success
        security_agent.kubescape_failures = 0
        assert security_agent._calculate_kubescape_success_rate() == 100.0
    
    @pytest.mark.asyncio
    async def test_create_plan_basic(self, security_agent, test_cluster_state):
        """Test basic plan creation without MCP calls."""
        # Mock MCP integration to avoid real calls
        with patch.object(security_agent, '_perform_real_vulnerability_scan') as mock_scan:
            mock_result = Mock()
            mock_result.total_vulnerabilities = 10
            mock_result.critical_vulnerabilities = 2
            mock_result.overall_security_score = 75.0
            mock_scan.return_value = mock_result
            
            plan = await security_agent.create_plan(
                query="scan for vulnerabilities",
                cluster_state=test_cluster_state
            )
        
        assert isinstance(plan, K8sPlan)
        assert plan.plan_type == PlanType.SECURITY_REMEDIATION
        assert "vulnerability" in plan.title.lower()
        assert len(plan.steps) > 0
        assert security_agent.vulnerability_scans == 1
    
    @pytest.mark.asyncio
    async def test_create_fallback_plan(self, security_agent, test_cluster_state):
        """Test fallback plan creation."""
        fallback = security_agent._create_fallback_security_plan(
            query="security scan",
            cluster_state=test_cluster_state,
            error="Connection failed"
        )
        
        assert isinstance(fallback, K8sPlan)
        assert fallback.plan_type == PlanType.SECURITY_REMEDIATION
        assert "fallback" in fallback.title.lower()
        assert len(fallback.steps) == 2
        assert fallback.business_context["fallback_plan"] is True
        assert fallback.business_context["kubescape_integration"] is False
    
    @pytest.mark.asyncio
    async def test_execute_plan_step_basic(self, security_agent, test_cluster_state):
        """Test basic plan step execution."""
        # Create a test plan first
        plan = await security_agent.create_plan("vulnerability scan", test_cluster_state)
        
        # Test vulnerability step
        vuln_step = {
            "description": "Scan for vulnerabilities",
            "command": "kubectl get pods --all-namespaces",
            "risk_level": "medium"
        }
        
        with patch.object(security_agent, '_perform_real_vulnerability_scan') as mock_scan:
            mock_result = Mock()
            mock_result.total_vulnerabilities = 5
            mock_result.critical_vulnerabilities = 1
            mock_result.overall_security_score = 80.0
            mock_result.scan_id = "test_scan"
            mock_scan.return_value = mock_result
            
            result = await security_agent.execute_plan_step(vuln_step, plan, test_cluster_state)
        
        assert result["status"] == "success"
        assert result["agent"] == "SecurityAgent"
        assert result["kubescape_integration"] is True
        assert result["vulnerabilities_found"] == 5
        assert result["critical_vulnerabilities"] == 1
    
    def test_enhance_plan_with_security_context(self, security_agent, test_cluster_state):
        """Test plan enhancement with security context."""
        # Create basic plan
        plan = K8sPlan(
            plan_id="test_plan",
            title="Test Security Plan",
            description="Test",
            plan_type=PlanType.SECURITY_REMEDIATION,
            steps=[],
            target_resources=["cluster"],
            estimated_execution_time=60,
            kubectl_commands=[]
        )
        
        enhanced_plan = security_agent._enhance_plan_with_security_context(
            plan, test_cluster_state, "vulnerabilities"
        )
        
        assert enhanced_plan.business_context is not None
        context = enhanced_plan.business_context
        assert context["focus_area"] == "vulnerabilities"
        assert context["agent"] == "SecurityAgent"
        assert context["kubescape_integration"] is True
        assert context["cluster_security_state"] == "kubescape-verified"
    
    def test_security_agent_inheritance(self, security_agent):
        """Test SecurityAgent inheritance from K8sBaseAgent."""
        # Test inherited attributes
        assert hasattr(security_agent, 'name')
        assert hasattr(security_agent, 'capabilities') 
        assert hasattr(security_agent, 'is_healthy')
        
        # Test inherited methods
        assert callable(getattr(security_agent, 'process', None))
        assert callable(getattr(security_agent, 'health_check', None))
        assert callable(getattr(security_agent, 'create_plan', None))
        
        # Test task type handling
        assert security_agent.can_handle_task(K8sTaskType.SECURITY)
        assert security_agent.can_handle_task(K8sTaskType.COMPLIANCE)
        assert not security_agent.can_handle_task(K8sTaskType.OPERATIONS)


class TestVulnerabilityScanner:
    """Basic VulnerabilityScanner tests."""
    
    @pytest.fixture
    def vulnerability_scanner(self):
        """Create VulnerabilityScanner instance."""
        return VulnerabilityScanner()
    
    def test_vulnerability_scanner_initialization(self, vulnerability_scanner):
        """Test VulnerabilityScanner initialization."""
        assert vulnerability_scanner is not None
        assert vulnerability_scanner.enable_image_scanning is True
        assert vulnerability_scanner.enable_config_scanning is True
        assert vulnerability_scanner.critical_cvss_threshold == 9.0
        assert vulnerability_scanner.high_cvss_threshold == 7.0
        assert vulnerability_scanner.scans_performed == 0
    
    def test_is_kubernetes_version_vulnerable(self, vulnerability_scanner):
        """Test Kubernetes version vulnerability check."""
        # Vulnerable versions
        assert vulnerability_scanner._is_kubernetes_version_vulnerable("v1.20.0") is True
        assert vulnerability_scanner._is_kubernetes_version_vulnerable("v1.22.0") is True
        
        # Secure versions
        assert vulnerability_scanner._is_kubernetes_version_vulnerable("v1.28.0") is False
        assert vulnerability_scanner._is_kubernetes_version_vulnerable("v1.29.0") is False


class TestComplianceChecker:
    """Basic ComplianceChecker tests."""
    
    @pytest.fixture
    def compliance_checker(self):
        """Create ComplianceChecker instance."""
        return ComplianceChecker()
    
    def test_compliance_checker_initialization(self, compliance_checker):
        """Test ComplianceChecker initialization."""
        assert compliance_checker is not None
        assert compliance_checker.kubescape_server_name == "kubescape-mcp-server"
        assert compliance_checker.compliance_scan_timeout == 40.0
        assert "nsa" in compliance_checker.supported_frameworks
        assert "cis" in compliance_checker.supported_frameworks
        assert compliance_checker.compliance_scans_completed == 0
    
    def test_map_framework_to_kubescape(self, compliance_checker):
        """Test framework mapping."""
        assert compliance_checker._map_framework_to_kubescape(ComplianceFramework.NSA_CISA_HARDENING) == "nsa"
        assert compliance_checker._map_framework_to_kubescape(ComplianceFramework.CIS_KUBERNETES) == "cis"
        assert compliance_checker._map_framework_to_kubescape(ComplianceFramework.PCI_DSS) == "pci-dss"


class TestPolicyManager:
    """Basic PolicyManager tests."""
    
    @pytest.fixture
    def policy_manager(self):
        """Create PolicyManager instance."""
        return PolicyManager()
    
    def test_policy_manager_initialization(self, policy_manager):
        """Test PolicyManager initialization."""
        assert policy_manager is not None
        assert policy_manager.kubescape_server_name == "kubescape-mcp-server"
        assert policy_manager.supported_frameworks == ["nsa", "cis", "mitre", "pci-dss"]
        assert policy_manager.policy_scan_timeout == 25.0
        assert policy_manager.policy_scans_completed == 0


class TestSecurityAgentIntegration:
    """Basic SecurityAgent integration tests."""
    
    @pytest.fixture
    def security_agent(self):
        """Create SecurityAgent for integration testing."""
        return SecurityAgent()
    
    @pytest.fixture
    def test_cluster_state(self):
        """Create test cluster state."""
        return create_simple_security_cluster_state()
    
    @pytest.mark.asyncio
    async def test_error_handling(self, security_agent, test_cluster_state):
        """Test error handling and fallback."""
        # Mock a failure in vulnerability scanning
        with patch.object(security_agent, '_perform_real_vulnerability_scan',
                         side_effect=Exception("MCP connection failed")):
            plan = await security_agent.create_plan(
                query="vulnerability scan",
                cluster_state=test_cluster_state
            )
            
            # Should create fallback plan
            assert "fallback" in plan.title.lower()
            assert plan.plan_type == PlanType.SECURITY_REMEDIATION
            assert plan.business_context["fallback_plan"] is True
    
    @pytest.mark.asyncio
    async def test_metrics_tracking(self, security_agent, test_cluster_state):
        """Test metrics tracking."""
        initial_scans = security_agent.vulnerability_scans
        
        # Mock successful vulnerability scan
        with patch.object(security_agent, '_perform_real_vulnerability_scan') as mock_scan:
            mock_scan.return_value = Mock(
                total_vulnerabilities=5,
                critical_vulnerabilities=1,
                overall_security_score=80.0
            )
            
            await security_agent.create_plan("vulnerability scan", test_cluster_state)
        
        # Metrics should be updated
        assert security_agent.vulnerability_scans > initial_scans
    
    @pytest.mark.asyncio 
    async def test_health_checks(self, security_agent):
        """Test health check functionality."""
        # Mock kubescape connectivity
        with patch.object(security_agent, '_test_kubescape_connectivity') as mock_test:
            mock_test.return_value = {
                "status": "connected",
                "available_tools": 3,
                "server_responsive": True
            }
            
            health_data = await security_agent._perform_additional_health_checks()
        
        assert health_data is not None
        assert "kubescape_mcp_integration" in health_data
        assert "security_metrics" in health_data
        assert "vulnerability_scanner" in health_data
        assert "compliance_checker" in health_data
        assert "policy_manager" in health_data