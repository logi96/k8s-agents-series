"""Kubescape MCP Client Package.

Kubescape MCP client for K8s security scanning and compliance validation.
Provides comprehensive security analysis and vulnerability assessment.
"""

from .client import (
    KubescapeMCPClient,
    KubescapeScanResult,
    KubescapeComplianceResult,
    KubescapeVulnerabilityResult,
    KubescapeRiskAssessment,
    quick_security_scan,
    quick_compliance_check,
    quick_vulnerability_scan
)

__all__ = [
    "KubescapeMCPClient",
    "KubescapeScanResult", 
    "KubescapeComplianceResult",
    "KubescapeVulnerabilityResult",
    "KubescapeRiskAssessment",
    "quick_security_scan",
    "quick_compliance_check",
    "quick_vulnerability_scan"
]

__version__ = "1.0.0"