# K8s Intelligent Operations System

**⚠️ Status: In Development (60-65% Complete)**

AI-powered Kubernetes cluster automation system with natural language interface, based on multi-agent architecture with PEE (Plan-Evaluate-Execute) cycle.

## 🚨 Current State

- **Development Phase**: Phase 1.0 - Core features working, not production-ready
- **Test Coverage**: 14% (Target: 80%)
- **MCP Integration**: 3/4 servers connected (VictoriaMetrics not connected)
- **Agent Implementation**: Basic functionality only

## ⚠️ Known Issues

### Critical Issues
1. **Test Coverage 14%**: Production deployment impossible
2. **VictoriaMetrics MCP Not Connected**: Time-series metrics collection unavailable
3. **Security/Deployment Agents Incomplete**: Only basic functionality implemented

### High Priority Issues
1. **MCP Server Initialization Failures**: Context Manager timeouts in test environment
2. **Model Field Mismatches**: NodeInfo, ClusterState models need updates
3. **Async Fixture Problems**: pytest-asyncio configuration needs improvement

## 🛠️ Tech Stack

- **Language**: Python 3.11+
- **Package Manager**: uv
- **Framework**: Custom BaseAgent + PEE Cycle
- **API**: FastAPI
- **CLI**: Typer + Rich
- **Testing**: pytest (14% coverage)

## 📦 Installation

```bash
# Clone repository
git clone https://github.com/yourusername/k8s-agents-series.git
cd k8s-agents-series

# Install dependencies
uv sync

# Run tests (currently 14% coverage)
pytest tests/unit/test_critical_functions.py
```

## 🚀 Quick Start

```bash
# CLI Interactive Mode
k8s-ops chat

# API Server
k8s-ops-api
# or
uv run uvicorn interfaces.api.main:app --port 8080

# Note: Full functionality requires MCP servers which may not initialize properly
```

## 📂 Project Structure

```
agents/
├── shared/                 # Core shared components
│   ├── pee_cycle_manager.py    # PEE cycle implementation (16% tested)
│   ├── flash_llm_evaluator.py  # LLM evaluation (19% tested)
│   └── mcp_state_collector.py  # MCP state collection (18% tested)
├── master/                 # Master orchestrator
├── ops_agent/             # Operations agent (basic)
├── security_agent/        # Security agent (incomplete)
└── deployment_agent/      # Deployment agent (incomplete)

tests/
├── unit/                  # Unit tests (14% coverage)
│   └── test_critical_functions.py  # 10 basic tests
└── integration/          # Integration tests (not implemented)
```

## 🏗️ Architecture

### Multi-Agent System
- **K8sMasterOrchestrator**: Central coordination
- **OpsAgent**: Performance analysis (basic)
- **SecurityAgent**: Security scanning (incomplete)
- **DeploymentAgent**: Deployment automation (incomplete)

### PEE Cycle
1. **Plan**: Analyze and create action plan
2. **Evaluate**: Assess plan safety (Flash LLM)
3. **Execute**: Implement with monitoring

### MCP Integration (3/4 Connected)
- ✅ **kubescape-mcp**: Security scanning (connected in test)
- ✅ **kubernetes-mcp**: kubectl wrapper (connected in test)
- ✅ **kom-mcp**: DevOps workflow (connected in test)
- ❌ **victoriametrics-mcp**: Metrics collection (not connected)

## 📊 Actual Metrics

- **Test Coverage**: 14% (Critical modules: 16-19%)
- **Tests Written**: 10 (All passing)
- **Code Completion**: ~60-65%
- **Production Ready**: No

## 🔄 Development Roadmap

### Phase 0 (Current) - Emergency Stabilization
- [x] Code backup
- [x] Test environment verification
- [x] Basic tests (10 tests)
- [x] Documentation reality check
- [x] Known issues documentation

### Phase 1 (Next) - Quality Foundation
- [ ] Increase test coverage to 30%
- [ ] Fix critical bugs
- [ ] Complete Security/Deployment agents
- [ ] Decide on VictoriaMetrics integration

### Phase 2 (Future) - Production Preparation
- [ ] Test coverage to 60%
- [ ] Integration tests
- [ ] Performance optimization
- [ ] Security hardening
- [ ] Production deployment guide

## ⚠️ Important Notes

1. **Not Production Ready**: This system is under active development
2. **Low Test Coverage**: 14% coverage makes the system unreliable
3. **Incomplete Features**: Many advertised features are not fully implemented
4. **MCP Issues**: MCP server initialization often fails in test environments

## 📄 Documentation

- [CLAUDE.md](CLAUDE.md) - Detailed project documentation (recently updated for accuracy)
- [Architecture Docs](docs/k8s-agents-series/architecture/) - System architecture
- [Team PRDs](docs/prd/teams/) - Product requirement documents

## 🤝 Contributing

This project is in early development. Contributions to improve test coverage and complete missing features are welcome.

## 📝 License

[License information to be added]

---

**Note**: This README reflects the actual state of the project as of 2025-01-08. Previous documentation may have contained optimistic projections that have been corrected for accuracy.