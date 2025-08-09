#!/usr/bin/env python3
"""Quick script to run SecurityAgent tests and check coverage."""

import subprocess
import sys
import os

def run_security_tests():
    """Run SecurityAgent tests and report coverage."""
    print("🔒 Running SecurityAgent Real Implementation Tests")
    print("=" * 60)
    
    # Change to project directory
    os.chdir("/Users/tw.kim/Documents/AGA/test/k8s-agents-series")
    
    try:
        # Run only SecurityAgent tests
        cmd = [
            "python", "-m", "pytest", 
            "tests/unit/security_agent/test_security_agent_basic.py",
            "-v",
            "--tb=short",
            "--no-header"
        ]
        
        print(f"Running: {' '.join(cmd)}")
        print("-" * 60)
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        
        print("STDOUT:")
        print(result.stdout)
        
        if result.stderr:
            print("\nSTDERR:")
            print(result.stderr)
        
        print(f"\nReturn code: {result.returncode}")
        
        if result.returncode == 0:
            print("✅ SecurityAgent tests PASSED!")
        else:
            print("❌ SecurityAgent tests FAILED!")
            
        return result.returncode == 0
        
    except subprocess.TimeoutExpired:
        print("⏰ Tests timed out after 60 seconds")
        return False
    except Exception as e:
        print(f"❌ Error running tests: {e}")
        return False

if __name__ == "__main__":
    success = run_security_tests()
    sys.exit(0 if success else 1)