#!/bin/bash

# K8s Test Cluster Setup Script
# Phase 2 Week 2 Day 6-7: Comprehensive Integration Test Suite
# Supports both kind and minikube for testing environment

set -e

# Configuration
CLUSTER_NAME="kubescape-test"
K8S_VERSION="v1.28.0"
KUBESCAPE_VERSION="latest"
TEST_NAMESPACE="kubescape-test"
TIMEOUT=300

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🚀 K8s Test Cluster Setup for Kubescape MCP Integration Tests${NC}"
echo "=================================================================="

# Function to print colored output
print_status() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_info() {
    echo -e "${BLUE}ℹ${NC} $1"
}

# Check if running on macOS or Linux
detect_os() {
    if [[ "$OSTYPE" == "darwin"* ]]; then
        OS="macos"
    elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
        OS="linux"
    else
        print_error "Unsupported OS: $OSTYPE"
        exit 1
    fi
    print_info "Detected OS: $OS"
}

# Check dependencies
check_dependencies() {
    print_info "Checking dependencies..."
    
    local missing_deps=()
    
    # Check for docker
    if ! command -v docker &> /dev/null; then
        missing_deps+=("docker")
    fi
    
    # Check for kubectl
    if ! command -v kubectl &> /dev/null; then
        missing_deps+=("kubectl")
    fi
    
    # Check for kind or minikube
    if ! command -v kind &> /dev/null && ! command -v minikube &> /dev/null; then
        missing_deps+=("kind or minikube")
    fi
    
    if [ ${#missing_deps[@]} -gt 0 ]; then
        print_error "Missing dependencies: ${missing_deps[*]}"
        print_info "Please install missing dependencies and run again"
        exit 1
    fi
    
    print_status "All dependencies satisfied"
}

# Install kubescape CLI
install_kubescape() {
    print_info "Installing/updating kubescape CLI..."
    
    if command -v kubescape &> /dev/null; then
        print_warning "kubescape already installed, checking version..."
        kubescape version || true
    fi
    
    # Install kubescape
    curl -s https://raw.githubusercontent.com/kubescape/kubescape/master/install.sh | /bin/bash
    
    # Add to PATH if not already there
    if [[ ":$PATH:" != *":$HOME/.kubescape/bin:"* ]]; then
        export PATH="$PATH:$HOME/.kubescape/bin"
        echo 'export PATH="$PATH:$HOME/.kubescape/bin"' >> ~/.bashrc
        echo 'export PATH="$PATH:$HOME/.kubescape/bin"' >> ~/.zshrc 2>/dev/null || true
    fi
    
    print_status "kubescape CLI installed successfully"
}

# Setup test cluster with kind
setup_kind_cluster() {
    print_info "Setting up kind cluster: $CLUSTER_NAME"
    
    # Check if cluster already exists
    if kind get clusters | grep -q "^$CLUSTER_NAME$"; then
        print_warning "Cluster $CLUSTER_NAME already exists, deleting..."
        kind delete cluster --name "$CLUSTER_NAME" || true
    fi
    
    # Create kind config
    cat > /tmp/kind-config.yaml <<EOF
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
name: $CLUSTER_NAME
nodes:
- role: control-plane
  kubeadmConfigPatches:
  - |
    kind: InitConfiguration
    nodeRegistration:
      kubeletExtraArgs:
        node-labels: "ingress-ready=true"
  extraPortMappings:
  - containerPort: 80
    hostPort: 8080
    protocol: TCP
  - containerPort: 443
    hostPort: 8443
    protocol: TCP
- role: worker
- role: worker
EOF
    
    # Create cluster
    print_info "Creating kind cluster with 3 nodes..."
    kind create cluster --name "$CLUSTER_NAME" --config /tmp/kind-config.yaml --image "kindest/node:$K8S_VERSION"
    
    # Set kubeconfig
    kind export kubeconfig --name "$CLUSTER_NAME"
    
    print_status "Kind cluster created successfully"
}

# Setup test cluster with minikube  
setup_minikube_cluster() {
    print_info "Setting up minikube cluster: $CLUSTER_NAME"
    
    # Check if cluster already exists
    if minikube profile list | grep -q "$CLUSTER_NAME"; then
        print_warning "Cluster $CLUSTER_NAME already exists, deleting..."
        minikube delete -p "$CLUSTER_NAME" || true
    fi
    
    # Create cluster
    print_info "Creating minikube cluster..."
    minikube start --profile="$CLUSTER_NAME" \
        --kubernetes-version="$K8S_VERSION" \
        --nodes=3 \
        --driver=docker \
        --cpus=4 \
        --memory=8192 \
        --disk-size=20g
    
    # Set context
    kubectl config use-context "$CLUSTER_NAME"
    
    print_status "Minikube cluster created successfully"
}

# Create test workloads and vulnerabilities
create_test_workloads() {
    print_info "Creating test workloads and scenarios..."
    
    # Create test namespace
    kubectl create namespace "$TEST_NAMESPACE" --dry-run=client -o yaml | kubectl apply -f -
    
    # Create vulnerable workloads for testing
    cat <<EOF | kubectl apply -f -
apiVersion: apps/v1
kind: Deployment
metadata:
  name: vulnerable-app
  namespace: $TEST_NAMESPACE
  labels:
    app: vulnerable-test
spec:
  replicas: 2
  selector:
    matchLabels:
      app: vulnerable-test
  template:
    metadata:
      labels:
        app: vulnerable-test
    spec:
      containers:
      - name: vulnerable-container
        image: nginx:1.19  # Older version with known vulnerabilities
        ports:
        - containerPort: 80
        securityContext:
          runAsUser: 0  # Running as root - security issue
          allowPrivilegeEscalation: true
        resources:
          requests:
            memory: "64Mi"
            cpu: "250m"
          limits:
            memory: "128Mi"
            cpu: "500m"
---
apiVersion: v1
kind: Service
metadata:
  name: vulnerable-service
  namespace: $TEST_NAMESPACE
spec:
  selector:
    app: vulnerable-test
  ports:
  - port: 80
    targetPort: 80
  type: ClusterIP
---
# Privileged pod for security testing
apiVersion: v1
kind: Pod
metadata:
  name: privileged-pod
  namespace: $TEST_NAMESPACE
spec:
  containers:
  - name: privileged-container
    image: alpine:3.15
    command: ["sleep", "3600"]
    securityContext:
      privileged: true
      runAsUser: 0
      capabilities:
        add: ["SYS_ADMIN", "NET_ADMIN"]
---
# Pod without security context
apiVersion: v1
kind: Pod
metadata:
  name: insecure-pod
  namespace: $TEST_NAMESPACE
spec:
  containers:
  - name: insecure-container
    image: busybox:1.35
    command: ["sleep", "3600"]
    env:
    - name: SECRET_PASSWORD
      value: "hardcoded-password"  # Hardcoded secret - security issue
EOF
    
    # Wait for deployments to be ready
    print_info "Waiting for deployments to be ready..."
    kubectl rollout status deployment/vulnerable-app -n "$TEST_NAMESPACE" --timeout=60s
    
    print_status "Test workloads created successfully"
}

# Install additional testing tools in cluster
install_cluster_tools() {
    print_info "Installing additional tools for comprehensive testing..."
    
    # Install metrics-server for resource monitoring
    kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
    
    # Patch metrics-server for kind/minikube
    kubectl patch -n kube-system deployment metrics-server --type='json' \
        -p='[{"op": "add", "path": "/spec/template/spec/containers/0/args/-", "value": "--kubelet-insecure-tls"}]'
    
    # Create RBAC for testing
    cat <<EOF | kubectl apply -f -
apiVersion: v1
kind: ServiceAccount
metadata:
  name: kubescape-test-sa
  namespace: $TEST_NAMESPACE
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: kubescape-test-role
rules:
- apiGroups: [""]
  resources: ["*"]
  verbs: ["*"]
- apiGroups: ["apps", "extensions"]
  resources: ["*"]
  verbs: ["*"]
- apiGroups: ["rbac.authorization.k8s.io"]
  resources: ["*"]
  verbs: ["*"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: kubescape-test-binding
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: kubescape-test-role
subjects:
- kind: ServiceAccount
  name: kubescape-test-sa
  namespace: $TEST_NAMESPACE
EOF
    
    print_status "Cluster tools installed successfully"
}

# Validate cluster setup
validate_cluster() {
    print_info "Validating cluster setup..."
    
    # Check cluster info
    kubectl cluster-info
    
    # Check nodes
    kubectl get nodes -o wide
    
    # Check system pods
    kubectl get pods -n kube-system
    
    # Check test namespace
    kubectl get all -n "$TEST_NAMESPACE"
    
    # Test kubescape installation
    if command -v kubescape &> /dev/null; then
        print_info "Testing kubescape functionality..."
        kubescape scan --framework nsa --format json | jq '.summaryDetails.score' || \
            print_warning "Kubescape test failed - this may be expected in some environments"
    fi
    
    print_status "Cluster validation completed"
}

# Main execution
main() {
    detect_os
    check_dependencies
    install_kubescape
    
    # Choose cluster type
    if command -v kind &> /dev/null; then
        print_info "Using kind for cluster setup"
        setup_kind_cluster
    elif command -v minikube &> /dev/null; then
        print_info "Using minikube for cluster setup"
        setup_minikube_cluster
    else
        print_error "Neither kind nor minikube available"
        exit 1
    fi
    
    create_test_workloads
    install_cluster_tools
    validate_cluster
    
    echo ""
    echo -e "${GREEN}🎉 Test cluster setup completed successfully!${NC}"
    echo "=================================================================="
    print_info "Cluster name: $CLUSTER_NAME"
    print_info "Test namespace: $TEST_NAMESPACE"
    print_info "Kubeconfig context: $(kubectl config current-context)"
    print_info "Test workloads: vulnerable-app, privileged-pod, insecure-pod"
    echo ""
    print_info "Next steps:"
    echo "  1. Run comprehensive integration tests: ./run-integration-tests.sh"
    echo "  2. Test individual MCP servers: ./test-mcp-integration.py"
    echo "  3. Clean up when done: ./cleanup-test-cluster.sh"
}

# Cleanup function
cleanup() {
    print_warning "Cleaning up on exit..."
    if [ -n "$CLUSTER_NAME" ]; then
        if command -v kind &> /dev/null && kind get clusters | grep -q "^$CLUSTER_NAME$"; then
            kind delete cluster --name "$CLUSTER_NAME" || true
        fi
        if command -v minikube &> /dev/null && minikube profile list | grep -q "$CLUSTER_NAME"; then
            minikube delete -p "$CLUSTER_NAME" || true
        fi
    fi
}

# Set trap for cleanup on script exit
trap cleanup EXIT

# Run main function
main "$@"