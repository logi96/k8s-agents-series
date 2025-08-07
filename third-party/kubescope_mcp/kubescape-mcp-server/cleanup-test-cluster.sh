#!/bin/bash

# Cleanup Test Cluster Script
# Phase 2 Week 2 Day 6-7: Test Environment Cleanup

set -e

# Configuration
CLUSTER_NAME=${CLUSTER_NAME:-"kubescape-test"}
FORCE_CLEANUP=${FORCE_CLEANUP:-false}

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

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

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --cluster-name)
            CLUSTER_NAME="$2"
            shift 2
            ;;
        --force)
            FORCE_CLEANUP=true
            shift
            ;;
        --help)
            echo "Usage: $0 [--cluster-name NAME] [--force] [--help]"
            echo "  --cluster-name NAME    Cluster name to cleanup (default: kubescape-test)"
            echo "  --force               Force cleanup without confirmation"
            echo "  --help                Show this help message"
            exit 0
            ;;
        *)
            log_error "Unknown option: $1"
            exit 1
            ;;
    esac
done

main() {
    log_info "🧹 Starting cleanup for cluster: $CLUSTER_NAME"
    
    # Confirmation unless force mode
    if [ "$FORCE_CLEANUP" != "true" ]; then
        echo -n "Are you sure you want to cleanup cluster '$CLUSTER_NAME'? (y/N): "
        read -r response
        if [[ ! "$response" =~ ^[Yy]$ ]]; then
            log_info "Cleanup cancelled"
            exit 0
        fi
    fi
    
    # Cleanup kind cluster
    if command -v kind >/dev/null 2>&1; then
        if kind get clusters | grep -q "^$CLUSTER_NAME$"; then
            log_info "Deleting kind cluster: $CLUSTER_NAME"
            kind delete cluster --name "$CLUSTER_NAME"
            log_success "Kind cluster deleted"
        fi
    fi
    
    # Cleanup minikube cluster  
    if command -v minikube >/dev/null 2>&1; then
        if minikube profile list 2>/dev/null | grep -q "$CLUSTER_NAME"; then
            log_info "Deleting minikube cluster: $CLUSTER_NAME"
            minikube delete -p "$CLUSTER_NAME"
            log_success "Minikube cluster deleted"
        fi
    fi
    
    # Cleanup Docker containers
    if command -v docker >/dev/null 2>&1; then
        log_info "Cleaning up Docker containers..."
        docker-compose -f docker-compose.test.yml down -v --remove-orphans 2>/dev/null || true
        
        # Remove test containers
        docker ps -a --filter "name=mcp-" --format "{{.ID}}" | xargs -r docker rm -f 2>/dev/null || true
        
        # Remove test images if force cleanup
        if [ "$FORCE_CLEANUP" = "true" ]; then
            docker images --filter "reference=*mcp*test*" --format "{{.ID}}" | xargs -r docker rmi -f 2>/dev/null || true
        fi
        
        log_success "Docker cleanup completed"
    fi
    
    # Cleanup test files
    log_info "Cleaning up test artifacts..."
    rm -rf reports/* logs/* test-results/* 2>/dev/null || true
    rm -f *.log kind-config.yaml 2>/dev/null || true
    
    log_success "🎉 Cleanup completed successfully"
}

main "$@"