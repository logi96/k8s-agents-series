# Known Issues - K8s Intelligent Operations System

**Last Updated**: 2025-01-08

## 🔴 Critical Issues (Must Fix)

### 1. Test Coverage (14%)
- **Impact**: Cannot deploy to production
- **Current State**: Only 14% of code is tested
- **Required**: Minimum 60% for production consideration
- **Action Required**: Write comprehensive unit and integration tests

### 2. VictoriaMetrics MCP Not Connected
- **Impact**: No time-series metrics collection
- **Error**: MCP server initialization fails
- **Location**: `third-party/mcp-victoriametrics/`
- **Action Required**: Either fix integration or remove from requirements

### 3. Security/Deployment Agents Incomplete
- **Impact**: Core functionality missing
- **Current State**: Only skeleton code exists
- **Files**: `agents/security_agent/`, `agents/deployment_agent/`
- **Action Required**: Implement basic functionality

## 🟠 High Priority Issues

### 4. MCP Server Initialization Failures
```
ERROR: MCP server process not ready. Use 'async with KubernetesMCPClient()' context manager.
```
- **Frequency**: Occurs in test environment
- **Impact**: Tests fail, development slowed
- **Workaround**: Use Mock objects in tests
- **Root Cause**: stdio timeout issues with Context Manager

### 5. Model Field Inconsistencies
```python
TypeError: NodeInfo.__init__() missing 7 required positional arguments
```
- **Files Affected**: 
  - `agents/shared/cluster_state_models.py`
  - `tests/unit/shared/test_pee_cycle_manager.py`
- **Impact**: Many tests fail
- **Required Fields**: version, os_image, container_runtime, storage_capacity, etc.

### 6. Async Fixture Problems
```
PytestRemovedIn9Warning: requested an async fixture with no plugin
```
- **Impact**: Async tests don't run properly
- **Configuration**: `pytest.ini` needs update
- **Solution**: Proper pytest-asyncio configuration

## 🟡 Medium Priority Issues

### 7. Mock Test Limitations
- **Current State**: Most tests use mocks instead of real integration
- **Impact**: False confidence in test results
- **Required**: Real integration test environment

### 8. No API Authentication
- **Impact**: Security vulnerability
- **Current State**: API endpoints have no authentication
- **File**: `interfaces/api/main.py`

### 9. Poor Logging Management
- **Impact**: Difficult to debug issues
- **Current State**: Mixed logging approaches
- **Required**: Consistent structlog configuration

### 10. Documentation Inaccuracy
- **Previous State**: Documentation claimed 85% completion
- **Actual State**: 60-65% completion
- **Action Taken**: Documentation updated for accuracy

## 📊 Test Failure Summary

### Failed Tests (from test runs)
```
FAILED: 9 tests in test_pee_cycle_manager.py
ERROR: 8 tests in test_pee_cycle_manager.py
PASSED: 10 tests in test_critical_functions.py
```

### Coverage by Module
- `pee_cycle_manager.py`: 16%
- `flash_llm_evaluator.py`: 19%
- `mcp_state_collector.py`: 18%
- `k8s_orchestrator.py`: 15%
- **Overall**: 14%

## 🔧 Recommended Fixes Priority

1. **Immediate** (Day 1-3)
   - Fix model field inconsistencies
   - Update pytest-asyncio configuration
   - Create integration test environment

2. **Short Term** (Week 1)
   - Increase test coverage to 30%
   - Implement basic Security/Deployment agents
   - Fix MCP context manager issues

3. **Medium Term** (Week 2-3)
   - Complete VictoriaMetrics integration or remove
   - Add API authentication
   - Standardize logging approach

4. **Long Term** (Month 1)
   - Achieve 60% test coverage
   - Complete all agent implementations
   - Production deployment preparation

## 🐛 Bug Tracking

### Reported Bugs
1. **BUG-001**: MCP server stdio timeout
   - Status: Open
   - Severity: High
   - Workaround: Use mock in tests

2. **BUG-002**: NodeInfo model missing fields
   - Status: Open
   - Severity: Critical
   - Fix: Update model definition

3. **BUG-003**: Async fixtures not recognized
   - Status: Open
   - Severity: High
   - Fix: Update pytest configuration

## 📝 Notes

- All issues discovered during Phase 0 stabilization effort
- Test coverage measured using pytest-cov
- MCP issues may be environment-specific
- Documentation has been updated to reflect actual state

## 🔄 Update History

- **2025-01-08**: Initial documentation of known issues
- **2025-01-08**: Added test coverage details
- **2025-01-08**: Updated after Phase 0 Day 2 testing