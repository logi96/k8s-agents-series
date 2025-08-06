# K8s Intelligent Operations System - Project Commands Reference

## 🚀 Quick Start Commands

### Environment Setup
```bash
# Create virtual environment
python -m venv .venv && source .venv/bin/activate

# Install uv package manager
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv add strands-agents-sdk>=1.0.0 fastapi>=0.104.0 rich>=13.0.0
```

### Development Commands
```bash
# Start API server
uv run uvicorn interfaces.api.main:app --reload --port 8080

# Start CLI interface
uv run k8s-ops chat

# Run tests
uv run pytest --cov=agents --cov-fail-under=80

# Run linting
uv run ruff check .
uv run ruff format .
```

### Deployment Commands
```bash
# Build Docker image
docker build -t k8s-ops:latest .

# Deploy to Kubernetes
kubectl apply -f k8s/

# Check deployment status
kubectl get pods -l app=k8s-ops
```

## 🔧 Team-Specific Commands

### TeamA (Operations)
```bash
# Test MasterOrchestrator
uv run python -m agents.master_orchestrator.test

# Performance benchmarks
uv run python -m tests.performance.benchmark
```

### TeamB (Security)
```bash
# Run security scans
uv run python -m agents.security_agent.scan

# Vulnerability assessment
uv run kubescape scan k8s-ops:latest
```

### TeamC (Deployment)
```bash
# Deploy with GitOps
uv run python -m agents.deployment_agent.deploy

# Monitor logs
uv run python -m interfaces.monitoring.logs
```

## 🎯 Validation Commands
```bash
# Full system test
uv run python -m tests.integration.full_system

# Performance validation
uv run python -m tests.performance.validate

# Security compliance check
uv run python -m tests.security.compliance
```

## 🔗 MCP Server Commands

### Kubescape MCP Server
```bash
# Start Kubescape MCP server
uv run python -m mcp_wrappers.kubescape_mcp.server

# Test Kubescape connection
uv run python -m tests.mcp.test_kubescape
```

### OPA MCP Server
```bash
# Start OPA MCP server
uv run python -m mcp_wrappers.opa_mcp.server

# Test OPA connection
uv run python -m tests.mcp.test_opa
```

### Kubernetes MCP Server
```bash
# Start Kubernetes MCP server
uv run python -m mcp_wrappers.kubernetes_mcp.server

# Test Kubernetes MCP connection
uv run python -m tests.mcp.test_kubernetes_mcp
```

### Prometheus MCP Server (Phase 2 계획)
```bash
# Start Prometheus MCP server (Phase 2 계획)
uv run python -m mcp_wrappers.prometheus_mcp.server

# Test Prometheus connection (Phase 2 계획)
uv run python -m tests.mcp.test_prometheus
```

### FluentBit MCP Server (Phase 3 계획)
```bash
# Start FluentBit MCP server (Phase 3 계획)
uv run python -m mcp_wrappers.fluentbit_mcp.server

# Test FluentBit connection (Phase 3 계획)
uv run python -m tests.mcp.test_fluentbit
```

## 🧪 Agent-Specific Testing

### MasterOrchestrator Testing
```bash
# Test query processing
uv run python -c "from agents.master.orchestrator import MasterOrchestrator; print('Testing query processor')"

# Test agent routing
uv run pytest tests/agents/test_master_orchestrator.py -v
```

### SecurityAgent Testing
```bash
# Test vulnerability scanning
uv run python -c "from agents.security_agent.agent import SecurityAgent; print('Testing security scans')"

# Test compliance checks
uv run pytest tests/agents/test_security_agent.py -v
```

### DeploymentAgent Testing
```bash
# Test deployment operations
uv run python -c "from agents.deployment_agent.agent import DeploymentAgent; print('Testing deployments')"

# Test GitOps integration
uv run pytest tests/agents/test_deployment_agent.py -v
```

## 🔍 Health Check Commands
```bash
# Check all MCP server connections
uv run python -m scripts.check_mcp_health

# Validate K8s cluster connectivity
uv run python -m scripts.check_k8s_connection

# Test agent registration
uv run python -m scripts.test_agent_registration

# Full system health check
uv run python -m scripts.full_health_check
```

## 📊 Monitoring & Metrics
```bash
# View Prometheus metrics
curl http://localhost:9090/metrics

# Check agent performance
uv run python -m scripts.agent_metrics

# View system logs
uv run python -m scripts.view_logs --agent=all
```

---

**Note**: This document contains all K8s project-specific commands. For execution methodology and quality standards, refer to the main `/run` command documentation.