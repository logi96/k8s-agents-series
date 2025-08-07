# Kubescape MCP Server

A Model Context Protocol (MCP) server that provides Kubernetes security scanning capabilities through Kubescape.

## Features

- **scan_security**: Comprehensive security scanning with multiple frameworks (NSA, MITRE, CIS, PCI-DSS)
- **check_compliance**: Compliance checking against security standards
- **scan_vulnerabilities**: Container image vulnerability scanning

## Prerequisites

1. **kubescape** CLI tool installed and available in PATH
2. **kubectl** configured with cluster access  
3. **Go 1.21+** for building the server

## Installation

### 1. Install kubescape CLI
```bash
curl -s https://raw.githubusercontent.com/kubescape/kubescape/master/install.sh | /bin/bash
```

### 2. Build the MCP server
```bash
cd kubescape-mcp-server
go mod tidy
go build -o kubescape-mcp-server main.go
```

### 3. Test the installation
```bash
# Test kubescape CLI
kubescape scan --framework nsa --format json

# Test MCP server
echo '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | ./kubescape-mcp-server
```

## Usage

### As MCP Server (stdio mode)
```bash
./kubescape-mcp-server
```

The server accepts MCP JSON-RPC requests via stdin and returns responses via stdout.

### Example MCP Requests

#### 1. Security Scan
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "scan_security",
    "arguments": {
      "target": "cluster",
      "framework": "nsa",
      "output": "summary",
      "severity": "medium"
    }
  }
}
```

#### 2. Compliance Check
```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/call",
  "params": {
    "name": "check_compliance",
    "arguments": {
      "framework": "cis",
      "namespace": "kube-system"
    }
  }
}
```

#### 3. Vulnerability Scan
```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "name": "scan_vulnerabilities",
    "arguments": {
      "namespace": "default",
      "severity": "high",
      "workload_type": "deployment"
    }
  }
}
```

## Integration with k8s-agents-series

### MCP Server Configuration
Add to `config/mcp-servers.json`:
```json
{
  "kubescape-mcp-server": {
    "command": "./third-party/kubescope_mcp/kubescape-mcp-server/kubescape-mcp-server",
    "args": [],
    "env": {
      "KUBECONFIG": "/path/to/.kube/config"
    },
    "mode": "stdio",
    "description": "Kubescape MCP server for K8s security scanning",
    "version": "1.0.0",
    "features": [
      "security_scanning",
      "compliance_checking",
      "vulnerability_assessment"
    ],
    "frameworks": ["nsa", "mitre", "cis", "pci-dss"],
    "tools": ["scan_security", "check_compliance", "scan_vulnerabilities"]
  }
}
```

### Python Client Usage
```python
from mcp_wrappers.kubescape_mcp.client import KubescapeMCPClient

async with KubescapeMCPClient() as client:
    # Security scan
    result = await client.scan_cluster("cluster", "nsa")
    
    # Compliance check
    compliance = await client.check_compliance("cis", "kube-system")
    
    # Vulnerability scan
    vulnerabilities = await client.get_vulnerabilities("default", "high")
```

## Tool Specifications

### scan_security
- **Target types**: `cluster`, `namespace/<name>`, `workload/<type>/<name>`
- **Frameworks**: `nsa`, `mitre`, `cis`, `pci-dss`, `all`
- **Output formats**: `json`, `summary`, `detailed`
- **Severity levels**: `low`, `medium`, `high`, `critical`

### check_compliance
- **Frameworks**: `nsa`, `mitre`, `cis`, `pci-dss`
- **Scope**: All namespaces or specific namespace
- **Controls**: All controls or specific control IDs

### scan_vulnerabilities
- **Scope**: Namespace-based scanning
- **Workload types**: `deployment`, `daemonset`, `statefulset`, `pod`, `all`
- **Severity filtering**: `low`, `medium`, `high`, `critical`
- **Fixed vulnerabilities**: Optional inclusion

## Performance Considerations

- **Scan timeouts**: 300s for security/compliance, 600s for vulnerabilities
- **Large clusters**: Use namespace-specific scans for better performance
- **Concurrent scans**: Server handles one scan at a time to prevent resource conflicts
- **Memory usage**: Large cluster scans may require 2-4GB memory

## Error Handling

The server implements comprehensive error handling for:
- kubescape CLI errors
- Timeout scenarios
- Invalid parameters
- Network connectivity issues
- Permission errors

## Logging

Logs are written to stderr and include:
- Command execution details
- Scan progress
- Error conditions
- Performance metrics

## Security

- Server runs with same permissions as kubescape CLI
- No network ports exposed (stdio mode only)
- Input validation for all parameters
- Secure command execution with timeouts