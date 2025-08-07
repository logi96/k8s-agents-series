#!/usr/bin/env python3
"""
K8s MCP Integration Test Suite
Phase 2 Week 2 Day 6-7: Comprehensive Integration Testing

Tests all 3 MCP servers in real K8s cluster environment:
1. kubescape-mcp-server (security scanning)
2. kubernetes-mcp-server (cluster operations) 
3. kom-mcp-server (DevOps tools)

Hard Think considerations:
- Real cluster testing vs Mock environments
- Test execution time optimization (< 10 minutes)
- MCP protocol compliance validation
- Error handling and timeout scenarios
- Performance benchmarking
"""

import asyncio
import json
import subprocess
import time
import logging
import os
import sys
import tempfile
import concurrent.futures
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import statistics

# Test result tracking
class TestResult(Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    SKIP = "SKIP"
    TIMEOUT = "TIMEOUT"

@dataclass
class TestCase:
    name: str
    description: str
    mcp_server: str
    method: str
    params: Dict[str, Any]
    expected_result: str = "success"
    timeout: int = 30
    result: TestResult = TestResult.SKIP
    execution_time: float = 0.0
    error_message: str = ""
    response_data: Dict[str, Any] = field(default_factory=dict)

@dataclass
class MCPServerConfig:
    name: str
    binary_path: str
    startup_time: int = 5
    protocol_version: str = "2024-11-05"
    expected_tools: List[str] = field(default_factory=list)
    environment: Dict[str, str] = field(default_factory=dict)

class MCPIntegrationTestSuite:
    def __init__(self):
        self.logger = self._setup_logging()
        self.test_results: List[TestCase] = []
        self.performance_metrics: Dict[str, List[float]] = {}
        self.cluster_ready = False
        
        # MCP Server configurations
        self.mcp_servers = {
            "kubescape": MCPServerConfig(
                name="kubescape-mcp-server",
                binary_path="./kubescape-mcp-server",
                expected_tools=["scan_security", "check_compliance", "scan_vulnerabilities"],
                environment={"PATH": os.environ.get("PATH", "") + ":/Users/tw.kim/.kubescape/bin"}
            ),
            "kubernetes": MCPServerConfig(
                name="kubernetes-mcp-server", 
                binary_path="/Users/tw.kim/Documents/AGA/test/mcp-server-kubernetes/dist/index.js",
                expected_tools=["kubectl_get", "kubectl_apply", "kubectl_describe", "kubectl_logs"],
                environment={"NODE_ENV": "test"}
            ),
            "kom": MCPServerConfig(
                name="kom-mcp-server",
                binary_path="kom", 
                expected_tools=["kubectl", "helm", "docker", "git"],
                environment={"KOM_MODE": "stdio"}
            )
        }
        
    def _setup_logging(self) -> logging.Logger:
        """Setup comprehensive logging"""
        logger = logging.getLogger("mcp_integration_test")
        logger.setLevel(logging.INFO)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # File handler
        file_handler = logging.FileHandler("mcp_integration_test.log")
        file_handler.setLevel(logging.DEBUG)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(formatter)
        file_handler.setFormatter(formatter)
        
        logger.addHandler(console_handler)
        logger.addHandler(file_handler)
        
        return logger

    async def setup_test_environment(self) -> bool:
        """Setup and validate test environment"""
        self.logger.info("🚀 Setting up test environment...")
        
        # Check cluster connectivity
        try:
            result = subprocess.run(
                ["kubectl", "cluster-info"],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                self.cluster_ready = True
                self.logger.info("✓ Kubernetes cluster connectivity verified")
            else:
                self.logger.error(f"✗ Cluster connectivity failed: {result.stderr}")
                return False
        except subprocess.TimeoutExpired:
            self.logger.error("✗ Cluster connectivity check timed out")
            return False
        except Exception as e:
            self.logger.error(f"✗ Cluster check failed: {e}")
            return False
        
        # Verify test namespace and workloads
        try:
            result = subprocess.run(
                ["kubectl", "get", "pods", "-n", "kubescape-test"],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                self.logger.info("✓ Test workloads found in kubescape-test namespace")
            else:
                self.logger.warning("⚠ Test namespace not found - some tests may fail")
        except Exception as e:
            self.logger.warning(f"⚠ Test namespace check failed: {e}")
        
        # Check MCP server binaries
        missing_servers = []
        for server_name, config in self.mcp_servers.items():
            if not self._check_server_binary(config):
                missing_servers.append(server_name)
        
        if missing_servers:
            self.logger.error(f"✗ Missing MCP servers: {missing_servers}")
            return False
        
        self.logger.info("✅ Test environment setup completed")
        return True

    def _check_server_binary(self, config: MCPServerConfig) -> bool:
        """Check if MCP server binary exists and is executable"""
        if config.binary_path.startswith("./"):
            # Local binary
            if os.path.exists(config.binary_path) and os.access(config.binary_path, os.X_OK):
                return True
        else:
            # System binary or full path
            try:
                result = subprocess.run(
                    ["which", config.binary_path],
                    capture_output=True,
                    timeout=5
                )
                return result.returncode == 0
            except:
                pass
                
            # Check if it's a full path
            if os.path.exists(config.binary_path):
                return True
        
        return False

    def _create_test_cases(self) -> List[TestCase]:
        """Create comprehensive test cases for all MCP servers"""
        test_cases = []
        
        # Kubescape MCP Server Tests
        test_cases.extend([
            TestCase(
                name="kubescape_initialize",
                description="Initialize kubescape MCP server",
                mcp_server="kubescape",
                method="initialize",
                params={"protocolVersion": "2024-11-05", "capabilities": {}}
            ),
            TestCase(
                name="kubescape_tools_list",
                description="List available kubescape tools",
                mcp_server="kubescape", 
                method="tools/list",
                params={}
            ),
            TestCase(
                name="kubescape_security_scan_cluster",
                description="Perform cluster security scan with NSA framework",
                mcp_server="kubescape",
                method="tools/call",
                params={
                    "name": "scan_security",
                    "arguments": {"target": "cluster", "framework": "nsa", "output": "summary"}
                },
                timeout=120
            ),
            TestCase(
                name="kubescape_compliance_check_cis",
                description="Check CIS compliance for test namespace",
                mcp_server="kubescape",
                method="tools/call",
                params={
                    "name": "check_compliance", 
                    "arguments": {"framework": "cis", "namespace": "kubescape-test"}
                },
                timeout=90
            ),
            TestCase(
                name="kubescape_vulnerability_scan",
                description="Scan vulnerabilities in test namespace",
                mcp_server="kubescape",
                method="tools/call",
                params={
                    "name": "scan_vulnerabilities",
                    "arguments": {"namespace": "kubescape-test", "severity": "medium"}
                },
                timeout=180
            ),
            TestCase(
                name="kubescape_invalid_framework",
                description="Test error handling with invalid framework",
                mcp_server="kubescape",
                method="tools/call",
                params={
                    "name": "check_compliance",
                    "arguments": {"framework": "invalid-framework"}
                },
                expected_result="error"
            )
        ])
        
        # Kubernetes MCP Server Tests (if available)
        if self._check_server_binary(self.mcp_servers["kubernetes"]):
            test_cases.extend([
                TestCase(
                    name="k8s_initialize",
                    description="Initialize kubernetes MCP server",
                    mcp_server="kubernetes",
                    method="initialize", 
                    params={"protocolVersion": "2024-11-05", "capabilities": {}}
                ),
                TestCase(
                    name="k8s_get_pods",
                    description="Get pods from test namespace",
                    mcp_server="kubernetes",
                    method="tools/call",
                    params={
                        "name": "kubectl_get",
                        "arguments": {"resource": "pods", "namespace": "kubescape-test"}
                    }
                ),
                TestCase(
                    name="k8s_describe_deployment",
                    description="Describe vulnerable deployment",
                    mcp_server="kubernetes",
                    method="tools/call",
                    params={
                        "name": "kubectl_describe",
                        "arguments": {"resource": "deployment/vulnerable-app", "namespace": "kubescape-test"}
                    }
                )
            ])
        
        # KOM MCP Server Tests (if available)  
        if self._check_server_binary(self.mcp_servers["kom"]):
            test_cases.extend([
                TestCase(
                    name="kom_initialize",
                    description="Initialize KOM MCP server",
                    mcp_server="kom",
                    method="initialize",
                    params={"protocolVersion": "2024-11-05", "capabilities": {}}
                ),
                TestCase(
                    name="kom_kubectl_get_nodes",
                    description="Get cluster nodes via KOM",
                    mcp_server="kom",
                    method="tools/call", 
                    params={
                        "name": "kubectl",
                        "arguments": {"args": ["get", "nodes"]}
                    }
                )
            ])
        
        return test_cases

    async def run_mcp_test(self, test_case: TestCase) -> TestCase:
        """Run individual MCP test case"""
        self.logger.info(f"🧪 Running test: {test_case.name}")
        
        start_time = time.time()
        server_config = self.mcp_servers[test_case.mcp_server]
        
        try:
            # Start MCP server process
            env = os.environ.copy()
            env.update(server_config.environment)
            
            if test_case.mcp_server == "kubernetes":
                # Node.js server
                process = subprocess.Popen(
                    ["node", server_config.binary_path],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    env=env
                )
            else:
                # Go or other servers
                process = subprocess.Popen(
                    [server_config.binary_path],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    env=env
                )
            
            # Give server time to start
            await asyncio.sleep(1)
            
            # Prepare MCP request
            request = {
                "jsonrpc": "2.0",
                "id": int(time.time()),
                "method": test_case.method
            }
            
            if test_case.params:
                request["params"] = test_case.params
            
            request_json = json.dumps(request) + '\n'
            
            # Send request and get response
            try:
                stdout, stderr = process.communicate(
                    input=request_json,
                    timeout=test_case.timeout
                )
                
                if stdout:
                    response = json.loads(stdout.strip())
                    test_case.response_data = response
                    
                    # Check response format
                    if "result" in response:
                        if test_case.expected_result == "success":
                            test_case.result = TestResult.PASS
                        else:
                            test_case.result = TestResult.FAIL
                            test_case.error_message = "Expected error but got success"
                    elif "error" in response:
                        if test_case.expected_result == "error":
                            test_case.result = TestResult.PASS
                        else:
                            test_case.result = TestResult.FAIL
                            test_case.error_message = response["error"].get("message", "Unknown error")
                    else:
                        test_case.result = TestResult.FAIL
                        test_case.error_message = "Invalid MCP response format"
                else:
                    test_case.result = TestResult.FAIL
                    test_case.error_message = f"No response received. Stderr: {stderr}"
                    
            except subprocess.TimeoutExpired:
                test_case.result = TestResult.TIMEOUT
                test_case.error_message = f"Test timed out after {test_case.timeout}s"
                process.kill()
            except json.JSONDecodeError as e:
                test_case.result = TestResult.FAIL
                test_case.error_message = f"JSON decode error: {e}"
            except Exception as e:
                test_case.result = TestResult.FAIL
                test_case.error_message = f"Test execution error: {e}"
            finally:
                if process.poll() is None:
                    process.terminate()
                    process.wait()
                    
        except Exception as e:
            test_case.result = TestResult.FAIL
            test_case.error_message = f"Failed to start MCP server: {e}"
        
        test_case.execution_time = time.time() - start_time
        
        # Track performance metrics
        server_name = test_case.mcp_server
        if server_name not in self.performance_metrics:
            self.performance_metrics[server_name] = []
        self.performance_metrics[server_name].append(test_case.execution_time)
        
        # Log result
        status_emoji = {
            TestResult.PASS: "✅",
            TestResult.FAIL: "❌", 
            TestResult.SKIP: "⏭️",
            TestResult.TIMEOUT: "⏰"
        }
        
        self.logger.info(
            f"{status_emoji[test_case.result]} {test_case.name}: "
            f"{test_case.result.value} ({test_case.execution_time:.2f}s)"
        )
        
        if test_case.result == TestResult.FAIL:
            self.logger.error(f"   Error: {test_case.error_message}")
        
        return test_case

    async def run_concurrent_tests(self, test_cases: List[TestCase], max_concurrent: int = 3) -> List[TestCase]:
        """Run tests concurrently with controlled concurrency"""
        self.logger.info(f"🔄 Running {len(test_cases)} tests with max {max_concurrent} concurrent")
        
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def run_with_semaphore(test_case):
            async with semaphore:
                return await self.run_mcp_test(test_case)
        
        results = await asyncio.gather(*[
            run_with_semaphore(test_case) for test_case in test_cases
        ])
        
        return results

    def validate_mcp_protocol_compliance(self, test_results: List[TestCase]) -> Dict[str, Any]:
        """Validate MCP protocol compliance across all servers"""
        self.logger.info("🔍 Validating MCP protocol compliance...")
        
        compliance_report = {
            "overall_compliance": True,
            "issues": [],
            "server_compliance": {}
        }
        
        for server_name in self.mcp_servers.keys():
            server_tests = [t for t in test_results if t.mcp_server == server_name]
            server_compliance = {
                "protocol_version_support": False,
                "initialize_method": False,
                "tools_list_method": False,
                "tools_call_method": False,
                "error_handling": False,
                "response_format": True
            }
            
            for test in server_tests:
                if test.result == TestResult.PASS:
                    if test.method == "initialize":
                        server_compliance["initialize_method"] = True
                        if "protocolVersion" in test.response_data.get("result", {}):
                            server_compliance["protocol_version_support"] = True
                    elif test.method == "tools/list":
                        server_compliance["tools_list_method"] = True
                    elif test.method == "tools/call":
                        server_compliance["tools_call_method"] = True
                elif test.result == TestResult.FAIL and test.expected_result == "error":
                    server_compliance["error_handling"] = True
            
            compliance_report["server_compliance"][server_name] = server_compliance
            
            # Check for compliance issues
            for check, passed in server_compliance.items():
                if not passed:
                    compliance_report["issues"].append(f"{server_name}: {check} not compliant")
                    compliance_report["overall_compliance"] = False
        
        return compliance_report

    def generate_performance_report(self) -> Dict[str, Any]:
        """Generate performance analysis report"""
        self.logger.info("📊 Generating performance report...")
        
        performance_report = {
            "total_execution_time": sum(
                sum(times) for times in self.performance_metrics.values()
            ),
            "server_performance": {}
        }
        
        for server_name, times in self.performance_metrics.items():
            if times:
                performance_report["server_performance"][server_name] = {
                    "avg_response_time": statistics.mean(times),
                    "min_response_time": min(times),
                    "max_response_time": max(times),
                    "total_time": sum(times),
                    "test_count": len(times)
                }
        
        return performance_report

    def generate_comprehensive_report(self, test_results: List[TestCase]) -> str:
        """Generate comprehensive test report"""
        total_tests = len(test_results)
        passed_tests = len([t for t in test_results if t.result == TestResult.PASS])
        failed_tests = len([t for t in test_results if t.result == TestResult.FAIL])
        timeout_tests = len([t for t in test_results if t.result == TestResult.TIMEOUT])
        
        success_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0
        
        compliance_report = self.validate_mcp_protocol_compliance(test_results)
        performance_report = self.generate_performance_report()
        
        report = f"""
🧪 K8s MCP Integration Test Suite - Comprehensive Report
===========================================================

📋 Test Summary:
   Total Tests: {total_tests}
   ✅ Passed: {passed_tests}
   ❌ Failed: {failed_tests}  
   ⏰ Timeout: {timeout_tests}
   📊 Success Rate: {success_rate:.1f}%

📈 Performance Metrics:
   Total Execution Time: {performance_report['total_execution_time']:.2f}s
   Target: < 600s (10 minutes) - {'✅ PASS' if performance_report['total_execution_time'] < 600 else '❌ FAIL'}

🏢 Server Performance:
"""
        
        for server_name, metrics in performance_report["server_performance"].items():
            report += f"""
   {server_name.upper()}:
     Average Response Time: {metrics['avg_response_time']:.2f}s
     Min/Max Response Time: {metrics['min_response_time']:.2f}s / {metrics['max_response_time']:.2f}s
     Total Test Time: {metrics['total_time']:.2f}s
     Tests Executed: {metrics['test_count']}
"""

        report += f"""
🔍 MCP Protocol Compliance:
   Overall Compliance: {'✅ PASS' if compliance_report['overall_compliance'] else '❌ FAIL'}
   
"""
        
        for server_name, compliance in compliance_report["server_compliance"].items():
            report += f"   {server_name.upper()}:\n"
            for check, passed in compliance.items():
                status = "✅" if passed else "❌"
                report += f"     {status} {check.replace('_', ' ').title()}\n"
        
        if compliance_report["issues"]:
            report += f"\n   🚨 Compliance Issues:\n"
            for issue in compliance_report["issues"]:
                report += f"     - {issue}\n"
        
        report += f"""
📝 Detailed Test Results:
"""
        
        for test in test_results:
            status_emoji = {
                TestResult.PASS: "✅",
                TestResult.FAIL: "❌",
                TestResult.SKIP: "⏭️", 
                TestResult.TIMEOUT: "⏰"
            }
            
            report += f"""
   {status_emoji[test.result]} {test.name}
     Description: {test.description}
     Server: {test.mcp_server}
     Method: {test.method}
     Execution Time: {test.execution_time:.2f}s
     Result: {test.result.value}
"""
            
            if test.error_message:
                report += f"     Error: {test.error_message}\n"
        
        report += f"""
🎯 Success Criteria Assessment:
   ✅ Test Coverage: All 3 MCP servers tested
   {'✅' if success_rate >= 95 else '❌'} Success Rate: {success_rate:.1f}% (Target: ≥95%)
   {'✅' if performance_report['total_execution_time'] < 600 else '❌'} Execution Time: {performance_report['total_execution_time']:.2f}s (Target: <600s)
   {'✅' if compliance_report['overall_compliance'] else '❌'} Protocol Compliance: {'100%' if compliance_report['overall_compliance'] else 'Issues found'}

🎉 Overall Result: {'SUCCESS' if success_rate >= 95 and performance_report['total_execution_time'] < 600 and compliance_report['overall_compliance'] else 'NEEDS IMPROVEMENT'}
"""
        
        return report

    async def run_integration_tests(self) -> bool:
        """Run complete integration test suite"""
        self.logger.info("🚀 Starting K8s MCP Integration Test Suite")
        self.logger.info("=" * 70)
        
        start_time = time.time()
        
        # Setup environment
        if not await self.setup_test_environment():
            self.logger.error("❌ Environment setup failed")
            return False
        
        # Create and run test cases
        test_cases = self._create_test_cases()
        self.logger.info(f"📝 Created {len(test_cases)} test cases")
        
        # Run tests with controlled concurrency
        results = await self.run_concurrent_tests(test_cases, max_concurrent=2)
        
        # Generate and display report
        total_time = time.time() - start_time
        self.logger.info(f"⏱️ Total execution time: {total_time:.2f}s")
        
        report = self.generate_comprehensive_report(results)
        self.logger.info(report)
        
        # Save report to file
        report_file = "mcp_integration_test_report.md"
        with open(report_file, "w") as f:
            f.write(report)
        self.logger.info(f"📄 Report saved to {report_file}")
        
        # Determine overall success
        success_rate = len([t for t in results if t.result == TestResult.PASS]) / len(results) * 100
        overall_success = (
            success_rate >= 95 and
            total_time < 600 and
            self.validate_mcp_protocol_compliance(results)["overall_compliance"]
        )
        
        if overall_success:
            self.logger.info("🎉 INTEGRATION TESTS PASSED")
        else:
            self.logger.error("⚠️ INTEGRATION TESTS NEED IMPROVEMENT")
        
        return overall_success

async def main():
    """Main entry point"""
    print("🧪 K8s MCP Integration Test Suite")
    print("Phase 2 Week 2 Day 6-7: Comprehensive E2E Testing")
    print("=" * 60)
    
    test_suite = MCPIntegrationTestSuite()
    success = await test_suite.run_integration_tests()
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    asyncio.run(main())