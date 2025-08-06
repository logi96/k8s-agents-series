# MCP Real Integration Plan

## 🎯 Project Goals
**PLAN**: Mock MCP 서버를 실제 서버로 전환하여 실시간 데이터 수집 구현  
**GOAL**: 3개 핵심 MCP 서버 실제 연결, 데이터 수집 성공률 95% 달성  
**METRIC**: Mock 의존성 제거, 실시간 클러스터 상태 수집, Graceful degradation 구현

## 📊 Current MCP Integration Status

### 🔌 MCP Servers Current State
```yaml
kubernetes-mcp-server (Node.js v2.7.0):
  Status: Basic connection implemented
  Data Collection: 50% Mock data
  Real Integration: Partial (node/pod listing works)
  Issues: Timeout handling, Error recovery
  Path: /Users/tw.kim/Documents/AGA/test/mcp-server-kubernetes/

kubescape-mcp-server (v1.0.0):
  Status: Mock implementation only
  Data Collection: 100% Mock data  
  Real Integration: Not implemented
  Issues: No actual security scanning
  Features: NSA, MITRE, CIS frameworks needed

kom-mcp-server (Go v0.0.1):
  Status: Mock implementation only
  Data Collection: 100% Mock data
  Real Integration: Not implemented
  Issues: 50 DevOps tools not connected
  Modes: stdio, HTTP port 9096
```

### 📈 Current Integration Metrics
```yaml
Data Collection Success Rate: 65% (Mock + Partial Real)
Real-time Update Frequency: Limited
Connection Stability: Variable
Error Recovery: Basic
Fallback to Mock: Manual only
```

## 🔧 Phase 1: kubernetes-mcp-server Real Integration

### 🎯 Target: Full Real-time Kubernetes API Integration

#### Task 1.1: Enhanced Kubernetes Client Connection (Week 1)
**File**: `agents/shared/mcp_client.py`
**Current Issues**:
- Basic kubectl commands only  
- No connection pool management
- Limited error handling for API failures

**Implementation**:
```python
class EnhancedKubernetesMCPClient:
    def __init__(self):
        self.connection_pool = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30, connect=10),
            connector=aiohttp.TCPConnector(
                limit=100,
                limit_per_host=30,
                keepalive_timeout=300
            )
        )
        self.k8s_config = self.load_kubernetes_config()
        self.api_client = self.create_api_client()
        self.retry_config = {
            'max_attempts': 3,
            'backoff_factor': 1.5,
            'retry_codes': [408, 429, 500, 502, 503, 504]
        }
    
    async def list_nodes_real(self) -> Dict[str, Any]:
        """Get real node information from Kubernetes API"""
        try:
            async with self.connection_pool.get(
                f"{self.k8s_config.api_url}/api/v1/nodes",
                headers=self.get_auth_headers(),
                timeout=15
            ) as response:
                if response.status == 200:
                    nodes_data = await response.json()
                    return self.parse_nodes_response(nodes_data)
                else:
                    return await self.handle_api_error(response, 'list_nodes')
        
        except asyncio.TimeoutError:
            return await self.fallback_to_cached_data('nodes')
        except Exception as e:
            return await self.handle_connection_error(e, 'list_nodes')
    
    async def list_pods_real(self, namespace: str = "default") -> Dict[str, Any]:
        """Get real pod information from Kubernetes API"""
        endpoint = f"/api/v1/namespaces/{namespace}/pods"
        return await self.make_authenticated_request(endpoint, 'list_pods')
    
    async def get_cluster_metrics_real(self) -> Dict[str, Any]:
        """Get real cluster metrics from metrics-server"""
        try:
            # Use metrics-server API for real resource utilization
            metrics_endpoint = "/apis/metrics.k8s.io/v1beta1/nodes"
            return await self.make_authenticated_request(metrics_endpoint, 'cluster_metrics')
        except Exception:
            # Fallback to basic resource information
            return await self.get_basic_resource_info()
```

**Acceptance Criteria**:
- [ ] Real-time connection to Kubernetes API established
- [ ] Connection pooling reduces latency by 40%
- [ ] Retry mechanism handles 95% of transient failures

#### Task 1.2: Advanced Data Collection Capabilities (Week 1-2)
**File**: `agents/shared/mcp_client.py`
**Enhanced Capabilities**:
```python
class KubernetesAdvancedCollector:
    def __init__(self, k8s_client):
        self.k8s_client = k8s_client
        self.collection_strategies = {
            'comprehensive': self.collect_comprehensive_data,
            'fast': self.collect_essential_data,
            'emergency': self.collect_critical_data
        }
    
    async def collect_comprehensive_data(self) -> ClusterState:
        """Collect comprehensive cluster state (3-5 seconds)"""
        tasks = [
            self.k8s_client.list_nodes_real(),
            self.k8s_client.list_pods_real("default"),
            self.k8s_client.list_pods_real("kube-system"), 
            self.k8s_client.list_namespaces_real(),
            self.k8s_client.get_cluster_metrics_real(),
            self.k8s_client.get_cluster_events_real(),
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        return self.merge_collection_results(results)
    
    async def collect_essential_data(self) -> ClusterState:
        """Collect essential data only (1-2 seconds)"""
        tasks = [
            self.k8s_client.list_nodes_real(),
            self.k8s_client.list_pods_real("default"),
            self.k8s_client.get_basic_metrics_real()
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True) 
        return self.merge_collection_results(results)
```

**Acceptance Criteria**:
- [ ] Comprehensive data collection within 5 seconds
- [ ] Fast collection mode within 2 seconds
- [ ] Collection success rate >95%

## 🛡️ Phase 2: kubescape-mcp-server Real Security Integration

### 🎯 Target: Real Security Scanning and Compliance Validation

#### Task 2.1: Kubescape CLI Integration (Week 2)
**File**: `agents/shared/kubescape_mcp_client.py`
**New Implementation**:
```python
class KubescapeMCPClient:
    def __init__(self):
        self.kubescape_binary = self.find_kubescape_binary()
        self.scan_cache = {}
        self.scan_timeout = 120  # 2 minutes for security scans
        self.frameworks = {
            'nsa': 'NSA-CISA Kubernetes Hardening Guidance',
            'mitre': 'MITRE ATT&CK framework',
            'cis': 'CIS Kubernetes Benchmark',
            'pci-dss': 'PCI Data Security Standard'
        }
    
    async def run_security_scan_real(
        self, 
        framework: str = 'nsa',
        namespace: str = 'default'
    ) -> Dict[str, Any]:
        """Run real kubescape security scan"""
        cache_key = f"{framework}_{namespace}_{int(time.time() // 3600)}"  # Cache for 1 hour
        
        if cache_key in self.scan_cache:
            return self.scan_cache[cache_key]
        
        try:
            scan_command = [
                self.kubescape_binary,
                'scan',
                f'framework/{framework}',
                f'--namespace={namespace}',
                '--format=json',
                '--output=/tmp/kubescape_scan.json'
            ]
            
            process = await asyncio.create_subprocess_exec(
                *scan_command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=self.scan_timeout
            )
            
            if process.returncode == 0:
                scan_results = await self.parse_kubescape_output('/tmp/kubescape_scan.json')
                self.scan_cache[cache_key] = scan_results
                return scan_results
            else:
                return await self.handle_scan_error(stderr.decode())
                
        except asyncio.TimeoutError:
            return await self.fallback_to_basic_security_check()
        except FileNotFoundError:
            return await self.install_kubescape_and_retry()
    
    async def get_compliance_report_real(self) -> Dict[str, Any]:
        """Generate real compliance report from multiple frameworks"""
        frameworks_to_scan = ['nsa', 'cis']
        scan_tasks = [
            self.run_security_scan_real(framework)
            for framework in frameworks_to_scan
        ]
        
        scan_results = await asyncio.gather(*scan_tasks, return_exceptions=True)
        return self.aggregate_compliance_results(scan_results)
    
    async def install_kubescape_and_retry(self) -> Dict[str, Any]:
        """Auto-install kubescape if not found"""
        install_script = """
        curl -s https://raw.githubusercontent.com/armosec/kubescape/master/install.sh | /bin/bash
        """
        
        try:
            process = await asyncio.create_subprocess_shell(
                install_script,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await process.communicate()
            
            if process.returncode == 0:
                self.kubescape_binary = self.find_kubescape_binary()
                return await self.run_security_scan_real()
            else:
                return self.create_mock_security_data("kubescape_install_failed")
                
        except Exception as e:
            return self.create_mock_security_data(f"install_error: {str(e)}")
```

**Acceptance Criteria**:
- [ ] Real security scanning with NSA and CIS frameworks
- [ ] Scan completion within 2 minutes
- [ ] Auto-installation of kubescape if missing

#### Task 2.2: Real Vulnerability Detection (Week 2-3)
**File**: `agents/shared/kubescape_mcp_client.py`
**Enhanced Vulnerability Detection**:
```python
class VulnerabilityScanner:
    def __init__(self, kubescape_client):
        self.kubescape_client = kubescape_client
        self.vulnerability_db = VulnerabilityDatabase()
        self.severity_weights = {
            'critical': 10,
            'high': 7,
            'medium': 4,
            'low': 1
        }
    
    async def scan_workload_vulnerabilities(self, namespace: str) -> List[SecurityVulnerability]:
        """Scan workloads for real vulnerabilities"""
        vulnerabilities = []
        
        # Get pod specifications for vulnerability analysis
        pods = await self.kubescape_client.get_pods_in_namespace(namespace)
        
        for pod in pods:
            pod_vulns = await self.analyze_pod_security(pod)
            vulnerabilities.extend(pod_vulns)
        
        # Sort by severity and impact
        return sorted(
            vulnerabilities,
            key=lambda v: self.severity_weights.get(v.severity.value, 0),
            reverse=True
        )
    
    async def analyze_pod_security(self, pod_data: Dict[str, Any]) -> List[SecurityVulnerability]:
        """Analyze individual pod for security issues"""
        vulnerabilities = []
        
        # Check container configurations
        for container in pod_data.get('containers', []):
            container_vulns = await self.check_container_security(container, pod_data)
            vulnerabilities.extend(container_vulns)
        
        # Check pod-level security contexts
        pod_vulns = await self.check_pod_security_context(pod_data)
        vulnerabilities.extend(pod_vulns)
        
        return vulnerabilities
```

**Acceptance Criteria**:
- [ ] Real vulnerability detection for running workloads
- [ ] Integration with security databases
- [ ] Prioritized vulnerability reporting

## 🔧 Phase 3: kom-mcp-server DevOps Tools Integration

### 🎯 Target: 50 Real DevOps Tools Connection

#### Task 3.1: KOM MCP Server Connection (Week 3)
**File**: `agents/shared/kom_mcp_client.py`
**Real Implementation**:
```python
class KomMCPClient:
    def __init__(self):
        self.kom_server_url = "http://localhost:9096"  # Default KOM server
        self.stdio_mode = False
        self.available_tools = {}
        self.connection_health = {}
    
    async def connect_to_kom_server(self) -> bool:
        """Establish real connection to KOM MCP server"""
        try:
            # Try HTTP mode first
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.kom_server_url}/health",
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    if response.status == 200:
                        health_data = await response.json()
                        self.available_tools = health_data.get('tools', {})
                        return True
            
            # Fallback to stdio mode
            return await self.connect_stdio_mode()
            
        except Exception as e:
            return await self.handle_kom_connection_error(e)
    
    async def get_cluster_health_real(self) -> Dict[str, Any]:
        """Get real cluster health from KOM tools"""
        if not self.available_tools:
            await self.connect_to_kom_server()
        
        health_checks = [
            self.check_node_health(),
            self.check_pod_health(), 
            self.check_resource_utilization(),
            self.check_network_connectivity(),
            self.check_storage_health()
        ]
        
        health_results = await asyncio.gather(*health_checks, return_exceptions=True)
        return self.aggregate_health_results(health_results)
    
    async def execute_devops_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute specific DevOps tool through KOM server"""
        if tool_name not in self.available_tools:
            return await self.fallback_tool_execution(tool_name, parameters)
        
        try:
            tool_request = {
                'tool': tool_name,
                'parameters': parameters,
                'timeout': 30
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.kom_server_url}/execute",
                    json=tool_request,
                    timeout=aiohttp.ClientTimeout(total=35)
                ) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        return await self.handle_tool_error(response, tool_name)
                        
        except Exception as e:
            return await self.fallback_tool_execution(tool_name, parameters, error=str(e))
```

**Acceptance Criteria**:
- [ ] Real connection to KOM server established
- [ ] Access to 50 DevOps tools verified
- [ ] Tool execution success rate >90%

## 🔄 Phase 4: Graceful Degradation and Fallback System

### 🎯 Target: Zero Service Disruption During MCP Failures

#### Task 4.1: Intelligent Fallback System (Week 4)
**File**: `agents/shared/mcp_fallback_manager.py`
**New Component**:
```python
class MCPFallbackManager:
    def __init__(self):
        self.fallback_strategies = {
            'kubernetes': self.kubernetes_fallback,
            'kubescape': self.security_fallback,
            'kom': self.devops_fallback
        }
        self.cached_data = {}
        self.cache_ttl = {
            'kubernetes': 300,  # 5 minutes
            'kubescape': 3600,  # 1 hour
            'kom': 600  # 10 minutes
        }
        self.health_checker = MCPHealthChecker()
    
    async def get_data_with_fallback(
        self,
        mcp_client: str,
        data_type: str,
        real_method: Callable,
        *args, **kwargs
    ) -> Dict[str, Any]:
        """Get data with automatic fallback to cached/mock data"""
        
        try:
            # Try real data collection first
            real_data = await asyncio.wait_for(
                real_method(*args, **kwargs),
                timeout=30
            )
            
            # Cache successful result
            cache_key = f"{mcp_client}_{data_type}"
            self.cached_data[cache_key] = {
                'data': real_data,
                'timestamp': datetime.now(),
                'source': 'real'
            }
            
            return real_data
            
        except Exception as e:
            # Apply fallback strategy
            return await self.apply_fallback_strategy(mcp_client, data_type, str(e))
    
    async def apply_fallback_strategy(
        self,
        mcp_client: str,
        data_type: str,
        error_reason: str
    ) -> Dict[str, Any]:
        """Apply appropriate fallback strategy based on MCP client and error"""
        
        # Try cached data first
        cached_result = await self.try_cached_data(mcp_client, data_type)
        if cached_result:
            cached_result['fallback_reason'] = f"real_failed: {error_reason}"
            return cached_result
        
        # Use fallback strategy
        fallback_method = self.fallback_strategies.get(mcp_client)
        if fallback_method:
            fallback_data = await fallback_method(data_type, error_reason)
            fallback_data['fallback_reason'] = f"no_cache: {error_reason}"
            return fallback_data
        
        # Last resort: minimal mock data
        return self.create_minimal_mock_data(mcp_client, data_type, error_reason)
```

#### Task 4.2: Health Monitoring and Auto-Recovery (Week 4)
**File**: `agents/shared/mcp_health_checker.py`
**Health Monitoring System**:
```python
class MCPHealthChecker:
    def __init__(self):
        self.health_status = {}
        self.recovery_attempts = {}
        self.max_recovery_attempts = 3
        self.health_check_interval = 60  # seconds
        
    async def start_health_monitoring(self):
        """Start continuous health monitoring for all MCP servers"""
        while True:
            await self.check_all_mcp_health()
            await asyncio.sleep(self.health_check_interval)
    
    async def check_all_mcp_health(self):
        """Check health of all MCP servers"""
        mcp_clients = ['kubernetes', 'kubescape', 'kom']
        
        for client in mcp_clients:
            try:
                health_result = await self.check_individual_health(client)
                self.health_status[client] = health_result
                
                if not health_result['healthy']:
                    await self.attempt_recovery(client)
                    
            except Exception as e:
                self.health_status[client] = {
                    'healthy': False,
                    'error': str(e),
                    'last_check': datetime.now()
                }
    
    async def attempt_recovery(self, mcp_client: str):
        """Attempt to recover failed MCP client"""
        if self.recovery_attempts.get(mcp_client, 0) >= self.max_recovery_attempts:
            return False
        
        self.recovery_attempts[mcp_client] = self.recovery_attempts.get(mcp_client, 0) + 1
        
        recovery_strategies = {
            'kubernetes': self.recover_kubernetes_client,
            'kubescape': self.recover_kubescape_client,
            'kom': self.recover_kom_client
        }
        
        recovery_method = recovery_strategies.get(mcp_client)
        if recovery_method:
            success = await recovery_method()
            if success:
                self.recovery_attempts[mcp_client] = 0
            return success
        
        return False
```

**Acceptance Criteria**:
- [ ] Zero service disruption during MCP failures
- [ ] Automatic recovery within 5 minutes for 80% of failures
- [ ] Clear fallback status reporting

## 📈 Integration Success Metrics

### Real Data Collection Targets
```yaml
kubernetes-mcp-server:
  Real Connection Rate: ≥95%
  Data Freshness: ≤30 seconds
  API Response Time: ≤2 seconds
  Coverage: Nodes, Pods, Metrics, Events

kubescape-mcp-server:
  Security Scan Success: ≥90%
  Scan Completion Time: ≤2 minutes
  Framework Coverage: NSA, CIS, MITRE
  Vulnerability Detection: Real CVEs

kom-mcp-server:
  Tool Availability: ≥40/50 tools
  Tool Execution Success: ≥90%
  Health Check Accuracy: ≥95%
  Response Time: ≤5 seconds
```

### System Integration Targets
```yaml
Overall MCP Health:
  Service Uptime: ≥99%
  Fallback Success Rate: ≥98%
  Cache Hit Rate: ≥60%
  Data Staleness: ≤5 minutes average
```

## 📅 Implementation Timeline

### Week 1: Kubernetes Real Integration
- [ ] Enhanced Kubernetes API client with connection pooling
- [ ] Real-time node and pod data collection
- [ ] Metrics-server integration for resource utilization
- [ ] **Target**: 95% real data from kubernetes-mcp

### Week 2: Kubescape Security Integration  
- [ ] Kubescape CLI integration and auto-installation
- [ ] Real security scanning with NSA/CIS frameworks
- [ ] Vulnerability detection for running workloads
- [ ] **Target**: Real security scans operational

### Week 3: KOM DevOps Tools Integration
- [ ] KOM server connection (HTTP and stdio modes)
- [ ] Real DevOps tools execution (40+ tools)  
- [ ] Cluster health analysis through KOM tools
- [ ] **Target**: Real DevOps tool integration

### Week 4: Fallback System Implementation
- [ ] Intelligent fallback manager with caching
- [ ] Health monitoring and auto-recovery
- [ ] Graceful degradation testing
- [ ] **Target**: Zero service disruption capability

## 🚀 Expected Outcomes

### Quantitative Results
```yaml
Before (Mock-dependent):
  Real Data: ~30%
  Mock Data: ~70%
  Fallback Capability: Manual
  Service Reliability: 85%

After (Real Integration):
  Real Data: ~90%
  Mock Data: ~10% (fallback only)
  Fallback Capability: Automatic
  Service Reliability: 99%
```

### Operational Benefits
- **Real-time Insights**: Actual cluster state instead of synthetic data
- **Accurate Decision Making**: Plans based on real cluster conditions
- **Improved Security**: Actual vulnerability and compliance scanning
- **Better Operations**: Real DevOps tool integration for cluster management

### Risk Mitigation
- **Graceful Degradation**: System continues working even if MCP servers fail
- **Data Freshness**: Cached data prevents stale information issues
- **Connection Resilience**: Multiple connection strategies and retry logic
- **Monitoring**: Real-time health monitoring with automatic recovery

This plan transforms the system from a mock-data demonstration into a production-ready real-time cluster intelligence platform.