#!/usr/bin/env python3
"""Check current test coverage and run SecurityAgent tests."""

import subprocess
import sys
import os

def run_coverage_check():
    """Run coverage check for the entire project."""
    print("📊 Checking Current Test Coverage")
    print("=" * 50)
    
    os.chdir("/Users/tw.kim/Documents/AGA/test/k8s-agents-series")
    
    try:
        # Run coverage for all tests
        cmd = [
            "python", "-m", "pytest", 
            "--cov=agents",
            "--cov-report=term-missing",
            "--cov-report=json:coverage.json",
            "-v",
            "--tb=short"
        ]
        
        print("Running full coverage check...")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        
        print("COVERAGE OUTPUT:")
        print(result.stdout)
        
        if result.stderr:
            print("\nERRORS:")
            print(result.stderr)
        
        return result.returncode == 0
        
    except subprocess.TimeoutExpired:
        print("⏰ Coverage check timed out")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def run_security_tests_only():
    """Run only SecurityAgent tests."""
    print("\n🔒 Running SecurityAgent Tests Only")
    print("=" * 50)
    
    try:
        # Run minimal security tests
        cmd = [
            "python", "-m", "pytest", 
            "tests/unit/security_agent/test_security_minimal.py",
            "-v",
            "--tb=short"
        ]
        
        print("Running SecurityAgent minimal tests...")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        
        print("TEST OUTPUT:")
        print(result.stdout)
        
        if result.stderr:
            print("\nERRORS:")  
            print(result.stderr)
        
        if result.returncode == 0:
            print("✅ SecurityAgent tests PASSED!")
            # Count number of tests
            lines = result.stdout.split('\n')
            test_lines = [line for line in lines if 'PASSED' in line or 'FAILED' in line]
            print(f"📈 Executed {len(test_lines)} SecurityAgent tests")
        else:
            print("❌ SecurityAgent tests FAILED!")
            
        return result.returncode == 0
        
    except subprocess.TimeoutExpired:
        print("⏰ SecurityAgent tests timed out")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    print("🚀 K8s SecurityAgent Test Suite")
    print("Testing SecurityAgent Real Implementation")
    print("Target: Contribute to 20% overall coverage\n")
    
    # First run SecurityAgent tests only
    security_success = run_security_tests_only()
    
    if security_success:
        print("\n🎯 SecurityAgent tests completed successfully!")
        print("Next step: Run full coverage to see contribution")
        
        # Optionally run full coverage if security tests pass
        full_success = run_coverage_check()
        
        if full_success:
            print("\n✅ Full test suite completed!")
        else:
            print("\n⚠️  Full coverage had issues, but SecurityAgent tests passed")
    else:
        print("\n❌ SecurityAgent tests failed - need to fix issues first")
    
    sys.exit(0 if security_success else 1)