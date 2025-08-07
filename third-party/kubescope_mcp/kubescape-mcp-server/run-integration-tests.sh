#!/bin/bash

# K8s MCP Integration Test Runner
# Phase 2 Week 2 Day 6-7: Automated Test Execution
# Supports Docker, local, and CI/CD environments

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TEST_TIMEOUT=${TEST_TIMEOUT:-600}
MAX_CONCURRENT_TESTS=${MAX_CONCURRENT_TESTS:-3}
CLUSTER_NAME=${CLUSTER_NAME:-"mcp-integration-test"}
TEST_NAMESPACE=${TEST_NAMESPACE:-"kubescape-test"}
LOG_LEVEL=${LOG_LEVEL:-"INFO"}

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_header() {
    echo -e "${PURPLE}$1${NC}"
}

# Print usage information
usage() {
    cat << EOF
Usage: $0 [OPTIONS]

Options:
    --full-suite        Run complete integration test suite
    --quick-test        Run quick smoke tests only
    --cluster-setup     Setup test cluster only
    --cluster-cleanup   Cleanup test cluster only
    --docker            Run tests in Docker environment
    --ci-mode           Run in CI/CD mode (non-interactive)
    --mock-servers      Use mock MCP servers for testing
    --performance-only  Run performance tests only
    --compliance-only   Run compliance tests only
    --help             Show this help message

Environment Variables:
    TEST_TIMEOUT        Test timeout in seconds (default: 600)
    MAX_CONCURRENT_TESTS Maximum concurrent tests (default: 3)
    CLUSTER_NAME        Test cluster name (default: mcp-integration-test)
    TEST_NAMESPACE      Test namespace (default: kubescape-test)
    LOG_LEVEL           Log level (default: INFO)

Examples:
    $0 --full-suite                    # Run all tests
    $0 --quick-test --docker           # Quick test in Docker
    $0 --ci-mode --performance-only    # CI performance tests
    $0 --cluster-setup                 # Setup cluster only
EOF
}

# Parse command line arguments
parse_args() {
    FULL_SUITE=false
    QUICK_TEST=false
    CLUSTER_SETUP_ONLY=false
    CLUSTER_CLEANUP_ONLY=false
    DOCKER_MODE=false
    CI_MODE=false
    MOCK_SERVERS=false
    PERFORMANCE_ONLY=false
    COMPLIANCE_ONLY=false
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            --full-suite)
                FULL_SUITE=true
                shift
                ;;
            --quick-test)
                QUICK_TEST=true
                shift
                ;;
            --cluster-setup)
                CLUSTER_SETUP_ONLY=true
                shift
                ;;
            --cluster-cleanup)
                CLUSTER_CLEANUP_ONLY=true
                shift
                ;;
            --docker)
                DOCKER_MODE=true
                shift
                ;;
            --ci-mode)
                CI_MODE=true
                shift
                ;;
            --mock-servers)
                MOCK_SERVERS=true
                shift
                ;;
            --performance-only)
                PERFORMANCE_ONLY=true
                shift
                ;;
            --compliance-only)
                COMPLIANCE_ONLY=true
                shift
                ;;
            --help)
                usage
                exit 0
                ;;
            *)
                log_error "Unknown option: $1"
                usage
                exit 1
                ;;
        esac
    done
}

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    local missing_tools=()
    
    # Required tools
    command -v python3 >/dev/null 2>&1 || missing_tools+=("python3")
    command -v kubectl >/dev/null 2>&1 || missing_tools+=("kubectl")
    
    if [ "$DOCKER_MODE" = true ]; then
        command -v docker >/dev/null 2>&1 || missing_tools+=("docker")
        command -v docker-compose >/dev/null 2>&1 || missing_tools+=("docker-compose")
    else
        # For local testing
        if ! command -v kind >/dev/null 2>&1 && ! command -v minikube >/dev/null 2>&1; then
            missing_tools+=("kind or minikube")
        fi
    fi
    
    if [ ${#missing_tools[@]} -gt 0 ]; then
        log_error "Missing required tools: ${missing_tools[*]}"
        return 1
    fi
    
    log_success "All prerequisites satisfied"
    return 0
}

# Setup test environment
setup_test_environment() {
    log_header "🚀 Setting up test environment..."
    
    # Create directories
    mkdir -p reports logs test-results cluster-config
    
    if [ "$DOCKER_MODE" = true ]; then
        setup_docker_environment
    else
        setup_local_environment
    fi
}

# Setup Docker test environment
setup_docker_environment() {
    log_info "Setting up Docker test environment..."
    
    # Build test images
    log_info "Building test Docker images..."
    docker-compose -f docker-compose.test.yml build
    
    # Start test cluster setup service
    log_info "Starting test cluster setup..."
    docker-compose -f docker-compose.test.yml up -d test-cluster-setup
    
    # Wait for cluster to be ready
    log_info "Waiting for cluster to be ready..."
    timeout 300 bash -c "
        until docker-compose -f docker-compose.test.yml logs test-cluster-setup | grep -q 'Test cluster setup completed'; do
            sleep 5
            echo 'Waiting for cluster...'
        done
    "
    
    log_success "Docker test environment ready"
}

# Setup local test environment
setup_local_environment() {
    log_info "Setting up local test environment..."
    
    # Run cluster setup script
    if [ -x "./setup-test-cluster.sh" ]; then
        ./setup-test-cluster.sh
    else
        log_error "setup-test-cluster.sh not found or not executable"
        return 1
    fi
    
    log_success "Local test environment ready"
}

# Run integration tests
run_integration_tests() {
    log_header "🧪 Running K8s MCP Integration Tests..."
    
    local test_args=""
    
    # Configure test parameters
    if [ "$QUICK_TEST" = true ]; then
        test_args="--quick"
    elif [ "$PERFORMANCE_ONLY" = true ]; then
        test_args="--performance-only"
    elif [ "$COMPLIANCE_ONLY" = true ]; then
        test_args="--compliance-only"
    fi
    
    if [ "$MOCK_SERVERS" = true ]; then
        test_args="$test_args --mock-servers"
    fi
    
    if [ "$CI_MODE" = true ]; then
        test_args="$test_args --ci-mode"
    fi
    
    # Set environment variables
    export TEST_TIMEOUT
    export MAX_CONCURRENT_TESTS
    export CLUSTER_NAME
    export TEST_NAMESPACE
    export LOG_LEVEL
    
    local start_time=$(date +%s)
    
    if [ "$DOCKER_MODE" = true ]; then
        # Run tests in Docker
        log_info "Running tests in Docker environment..."
        docker-compose -f docker-compose.test.yml up --exit-code-from mcp-integration-tests mcp-integration-tests
        test_exit_code=$?
    else
        # Run tests locally
        log_info "Running tests locally..."
        python3 test-mcp-integration.py $test_args
        test_exit_code=$?
    fi
    
    local end_time=$(date +%s)
    local duration=$((end_time - start_time))
    
    log_info "Test execution completed in ${duration}s"
    
    return $test_exit_code
}

# Generate test reports
generate_reports() {
    log_header "📊 Generating test reports..."
    
    # Create report directory with timestamp
    local report_dir="reports/$(date +%Y%m%d_%H%M%S)"
    mkdir -p "$report_dir"
    
    # Copy test results
    if [ -f "mcp_integration_test_report.md" ]; then
        cp mcp_integration_test_report.md "$report_dir/"
    fi
    
    if [ -f "mcp_integration_test.log" ]; then
        cp mcp_integration_test.log "$report_dir/"
    fi
    
    # Generate additional reports if test database is available
    if [ "$DOCKER_MODE" = true ]; then
        docker-compose -f docker-compose.test.yml run --rm test-reporter
    fi
    
    # Create summary report
    cat > "$report_dir/test_summary.json" << EOF
{
    "test_run_id": "$(date +%Y%m%d_%H%M%S)",
    "timestamp": "$(date -Iseconds)",
    "cluster_name": "$CLUSTER_NAME",
    "test_namespace": "$TEST_NAMESPACE",
    "configuration": {
        "test_timeout": $TEST_TIMEOUT,
        "max_concurrent_tests": $MAX_CONCURRENT_TESTS,
        "docker_mode": $DOCKER_MODE,
        "ci_mode": $CI_MODE,
        "mock_servers": $MOCK_SERVERS
    }
}
EOF
    
    log_success "Reports generated in $report_dir"
    
    # Display quick summary
    if [ -f "mcp_integration_test_report.md" ]; then
        echo ""
        log_header "📋 Test Summary:"
        grep -E "Success Rate|Total Execution Time|Overall Result" mcp_integration_test_report.md || true
    fi
}

# Cleanup test environment
cleanup_test_environment() {
    log_header "🧹 Cleaning up test environment..."
    
    if [ "$DOCKER_MODE" = true ]; then
        # Stop and remove Docker containers
        docker-compose -f docker-compose.test.yml down -v --remove-orphans
        
        # Remove test images (optional)
        if [ "$CI_MODE" = true ]; then
            docker-compose -f docker-compose.test.yml down --rmi all -v --remove-orphans
        fi
    else
        # Cleanup local cluster
        if command -v kind >/dev/null 2>&1; then
            kind delete cluster --name "$CLUSTER_NAME" 2>/dev/null || true
        fi
        
        if command -v minikube >/dev/null 2>&1; then
            minikube delete -p "$CLUSTER_NAME" 2>/dev/null || true
        fi
    fi
    
    log_success "Cleanup completed"
}

# Signal handlers
trap cleanup_test_environment EXIT INT TERM

# Main execution function
main() {
    local start_time=$(date +%s)
    
    log_header "🚀 K8s MCP Integration Test Suite"
    log_header "Phase 2 Week 2 Day 6-7: Comprehensive Testing"
    echo "=================================================================="
    
    # Parse command line arguments
    parse_args "$@"
    
    # Check prerequisites
    if ! check_prerequisites; then
        log_error "Prerequisites check failed"
        exit 1
    fi
    
    local exit_code=0
    
    # Handle specific modes
    if [ "$CLUSTER_SETUP_ONLY" = true ]; then
        setup_test_environment
        exit $?
    elif [ "$CLUSTER_CLEANUP_ONLY" = true ]; then
        cleanup_test_environment
        exit $?
    fi
    
    # Run full test suite
    if ! setup_test_environment; then
        log_error "Environment setup failed"
        exit 1
    fi
    
    if ! run_integration_tests; then
        log_error "Integration tests failed"
        exit_code=1
    fi
    
    # Generate reports regardless of test result
    generate_reports
    
    local end_time=$(date +%s)
    local total_duration=$((end_time - start_time))
    
    echo ""
    log_header "🏁 Test Suite Execution Summary"
    echo "=================================================================="
    log_info "Total execution time: ${total_duration}s"
    log_info "Target execution time: <600s (10 minutes)"
    
    if [ $total_duration -lt 600 ]; then
        log_success "✅ Execution time target met"
    else
        log_warning "⚠️ Execution time target exceeded"
    fi
    
    if [ $exit_code -eq 0 ]; then
        log_success "🎉 Integration test suite PASSED"
    else
        log_error "❌ Integration test suite FAILED"
    fi
    
    exit $exit_code
}

# Ensure script is executable when called directly
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi