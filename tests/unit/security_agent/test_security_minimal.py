"""Minimal SecurityAgent Tests - Essential functionality only."""

import pytest
from datetime import datetime
from unittest.mock import Mock, patch

# Test if basic imports work
def test_imports():
    """Test if SecurityAgent imports work."""
    try:
        from agents.security_agent import SecurityAgent
        from agents.security_agent.compliance_checker import ComplianceFramework
        from agents.shared.evaluation_models import K8sPlan, PlanType
        from agents.shared.k8s_models import K8sTaskType
        assert True
    except ImportError as e:
        pytest.fail(f"Import failed: {e}")


def test_security_agent_creation():
    """Test SecurityAgent can be created."""
    try:
        from agents.security_agent import SecurityAgent
        
        agent = SecurityAgent()
        assert agent is not None
        assert agent.name == "SecurityAgent"
        
    except Exception as e:
        pytest.fail(f"SecurityAgent creation failed: {e}")


def test_security_agent_capabilities():
    """Test SecurityAgent capabilities."""
    try:
        from agents.security_agent import SecurityAgent
        from agents.shared.k8s_models import K8sTaskType
        
        agent = SecurityAgent()
        
        # Should handle security tasks
        assert K8sTaskType.SECURITY in agent.capabilities
        assert K8sTaskType.COMPLIANCE in agent.capabilities
        assert K8sTaskType.VULNERABILITY_MANAGEMENT in agent.capabilities
        assert K8sTaskType.POLICY_MANAGEMENT in agent.capabilities
        
        # Should not handle operations tasks
        assert not agent.can_handle_task(K8sTaskType.OPERATIONS)
        
    except Exception as e:
        pytest.fail(f"Capabilities test failed: {e}")


def test_security_query_classification():
    """Test basic security query classification."""
    try:
        from agents.security_agent import SecurityAgent
        
        agent = SecurityAgent()
        
        # Test vulnerability classification
        assert agent._classify_security_query("scan vulnerabilities") == "vulnerabilities"
        assert agent._classify_security_query("check CVE") == "vulnerabilities"
        
        # Test compliance classification
        assert agent._classify_security_query("NSA compliance") == "compliance"
        assert agent._classify_security_query("CIS benchmark") == "compliance"
        
        # Test policy classification
        assert agent._classify_security_query("network policies") == "policies"
        assert agent._classify_security_query("RBAC configuration") == "policies"
        
        # Test general classification
        assert agent._classify_security_query("security status") == "general"
        
    except Exception as e:
        pytest.fail(f"Query classification test failed: {e}")


def test_framework_mapping():
    """Test compliance framework mapping."""
    try:
        from agents.security_agent import SecurityAgent
        from agents.security_agent.compliance_checker import ComplianceFramework
        
        agent = SecurityAgent()
        
        # Test NSA mapping
        assert agent._map_to_kubescape_framework(ComplianceFramework.NSA_CISA_HARDENING) == "nsa"
        
        # Test CIS mapping
        assert agent._map_to_kubescape_framework(ComplianceFramework.CIS_KUBERNETES) == "cis"
        
        # Test PCI-DSS mapping
        assert agent._map_to_kubescape_framework(ComplianceFramework.PCI_DSS) == "pci-dss"
        
    except Exception as e:
        pytest.fail(f"Framework mapping test failed: {e}")


def test_success_rate_calculation():
    """Test kubescape success rate calculation."""
    try:
        from agents.security_agent import SecurityAgent
        
        agent = SecurityAgent()
        
        # Initial state - should be 100%
        assert agent._calculate_kubescape_success_rate() == 100.0
        
        # Add some successful scans
        agent.kubescape_scans_completed = 8
        agent.kubescape_failures = 2
        assert agent._calculate_kubescape_success_rate() == 80.0
        
        # Perfect success rate
        agent.kubescape_failures = 0
        assert agent._calculate_kubescape_success_rate() == 100.0
        
    except Exception as e:
        pytest.fail(f"Success rate calculation test failed: {e}")


@pytest.mark.asyncio
async def test_fallback_plan_creation():
    """Test fallback plan creation."""
    try:
        from agents.security_agent import SecurityAgent
        from agents.shared.cluster_state_models import ClusterState
        from agents.shared.evaluation_models import PlanType
        
        agent = SecurityAgent()
        
        # Create minimal cluster state
        cluster_state = ClusterState(
            cluster_id="test",
            timestamp=datetime.now(),
            nodes=[],
            pods=[],
            namespaces=[]
        )
        
        # Create fallback plan
        fallback = agent._create_fallback_security_plan(
            query="security scan",
            cluster_state=cluster_state,
            error="Connection failed"
        )
        
        assert fallback is not None
        assert fallback.plan_type == PlanType.SECURITY_REMEDIATION
        assert "fallback" in fallback.title.lower()
        assert len(fallback.steps) == 2  # Basic security checks
        assert fallback.business_context["fallback_plan"] is True
        
    except Exception as e:
        pytest.fail(f"Fallback plan creation test failed: {e}")


def test_component_initialization():
    """Test that SecurityAgent components are properly initialized."""
    try:
        from agents.security_agent import SecurityAgent
        
        agent = SecurityAgent()
        
        # Test that core components exist
        assert hasattr(agent, 'vulnerability_scanner')
        assert hasattr(agent, 'compliance_checker')
        assert hasattr(agent, 'policy_manager')
        
        # Test component types
        from agents.security_agent.vulnerability_scanner import VulnerabilityScanner
        from agents.security_agent.compliance_checker import ComplianceChecker
        from agents.security_agent.policy_manager import PolicyManager
        
        assert isinstance(agent.vulnerability_scanner, VulnerabilityScanner)
        assert isinstance(agent.compliance_checker, ComplianceChecker)
        assert isinstance(agent.policy_manager, PolicyManager)
        
    except Exception as e:
        pytest.fail(f"Component initialization test failed: {e}")


def test_vulnerability_scanner_basics():
    """Test basic VulnerabilityScanner functionality."""
    try:
        from agents.security_agent.vulnerability_scanner import VulnerabilityScanner
        
        scanner = VulnerabilityScanner()
        
        # Test configuration
        assert scanner.enable_image_scanning is True
        assert scanner.enable_config_scanning is True
        assert scanner.critical_cvss_threshold == 9.0
        assert scanner.high_cvss_threshold == 7.0
        
        # Test initial metrics
        assert scanner.scans_performed == 0
        assert scanner.vulnerabilities_found == 0
        
        # Test version check
        assert scanner._is_kubernetes_version_vulnerable("v1.20.0") is True
        assert scanner._is_kubernetes_version_vulnerable("v1.28.0") is False
        
    except Exception as e:
        pytest.fail(f"VulnerabilityScanner basics test failed: {e}")


def test_compliance_checker_basics():
    """Test basic ComplianceChecker functionality."""
    try:
        from agents.security_agent.compliance_checker import ComplianceChecker, ComplianceFramework
        
        checker = ComplianceChecker()
        
        # Test configuration
        assert checker.kubescape_server_name == "kubescape-mcp-server"
        assert checker.compliance_scan_timeout == 40.0
        assert "nsa" in checker.supported_frameworks
        assert "cis" in checker.supported_frameworks
        
        # Test initial metrics
        assert checker.compliance_scans_completed == 0
        assert checker.kubescape_compliance_failures == 0
        
        # Test framework mapping
        assert checker._map_framework_to_kubescape(ComplianceFramework.NSA_CISA_HARDENING) == "nsa"
        assert checker._map_framework_to_kubescape(ComplianceFramework.CIS_KUBERNETES) == "cis"
        
    except Exception as e:
        pytest.fail(f"ComplianceChecker basics test failed: {e}")


def test_policy_manager_basics():
    """Test basic PolicyManager functionality."""
    try:
        from agents.security_agent.policy_manager import PolicyManager
        
        manager = PolicyManager()
        
        # Test configuration
        assert manager.kubescape_server_name == "kubescape-mcp-server"
        assert manager.supported_frameworks == ["nsa", "cis", "mitre", "pci-dss"]
        assert manager.policy_scan_timeout == 25.0
        
        # Test initial metrics
        assert manager.policy_scans_completed == 0
        assert manager.kubescape_policy_failures == 0
        
    except Exception as e:
        pytest.fail(f"PolicyManager basics test failed: {e}")