#!/usr/bin/env python3
"""Quick test to verify imports work."""

try:
    print("🧪 Checking SecurityAgent imports...")
    
    from agents.security_agent import SecurityAgent
    print("✅ SecurityAgent import successful")
    
    from agents.security_agent.vulnerability_scanner import VulnerabilityScanner
    print("✅ VulnerabilityScanner import successful")
    
    from agents.security_agent.compliance_checker import ComplianceChecker, ComplianceFramework
    print("✅ ComplianceChecker import successful")
    
    from agents.security_agent.policy_manager import PolicyManager
    print("✅ PolicyManager import successful")
    
    # Try creating a SecurityAgent instance
    agent = SecurityAgent()
    print(f"✅ SecurityAgent instance created: {agent.name}")
    print(f"✅ Capabilities: {len(agent.capabilities)} task types")
    print(f"✅ Components: VulnerabilityScanner, ComplianceChecker, PolicyManager")
    
    print("\n🎯 Ready for testing!")
    
except ImportError as e:
    print(f"❌ Import error: {e}")
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()