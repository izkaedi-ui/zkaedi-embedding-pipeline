#!/bin/bash

# Universal Testnet Faucet Deployment Script
# =========================================

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="universal-faucet"
VERSION="1.0.0"
DOCKER_IMAGE="${PROJECT_NAME}:${VERSION}"
K8S_NAMESPACE="faucet"

# Functions
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_dependencies() {
    print_info "Checking dependencies..."
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed"
        exit 1
    fi
    
    # Check kubectl (optional)
    if ! command -v kubectl &> /dev/null; then
        print_warning "kubectl not found - Kubernetes deployment disabled"
        K8S_AVAILABLE=false
    else
        K8S_AVAILABLE=true
    fi
    
    # Check Python
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is not installed"
        exit 1
    fi
    
    print_success "Dependencies checked"
}

build_docker_image() {
    print_info "Building Docker image..."
    
    docker build -t ${DOCKER_IMAGE} .
    
    if [ $? -eq 0 ]; then
        print_success "Docker image built successfully"
    else
        print_error "Failed to build Docker image"
        exit 1
    fi
}

deploy_docker() {
    print_info "Deploying with Docker..."
    
    # Stop existing container
    docker stop ${PROJECT_NAME} 2>/dev/null || true
    docker rm ${PROJECT_NAME} 2>/dev/null || true
    
    # Run new container
    docker run -d \
        --name ${PROJECT_NAME} \
        -p 8000:8000 \
        -p 8080:8080 \
        --restart unless-stopped \
        -e RPC_URL_SEPOLIA=${RPC_URL_SEPOLIA} \
        -e PRIVATE_KEY=${PRIVATE_KEY} \
        -e FAUCET_CONTRACT_ADDRESS=${FAUCET_CONTRACT_ADDRESS} \
        ${DOCKER_IMAGE}
    
    if [ $? -eq 0 ]; then
        print_success "Docker deployment completed"
        print_info "API available at http://localhost:8000"
        print_info "Dashboard available at http://localhost:8080"
    else
        print_error "Docker deployment failed"
        exit 1
    fi
}

deploy_kubernetes() {
    if [ "$K8S_AVAILABLE" = false ]; then
        print_warning "Skipping Kubernetes deployment (kubectl not available)"
        return
    fi
    
    print_info "Deploying to Kubernetes..."
    
    # Create namespace
    kubectl create namespace ${K8S_NAMESPACE} 2>/dev/null || true
    
    # Create ConfigMap
    kubectl create configmap faucet-config \
        --from-literal=rpc_url_sepolia=${RPC_URL_SEPOLIA} \
        --from-literal=faucet_contract_address=${FAUCET_CONTRACT_ADDRESS} \
        -n ${K8S_NAMESPACE} \
        --dry-run=client -o yaml | kubectl apply -f -
    
    # Create Secret
    kubectl create secret generic faucet-secrets \
        --from-literal=private_key=${PRIVATE_KEY} \
        -n ${K8S_NAMESPACE} \
        --dry-run=client -o yaml | kubectl apply -f -
    
    # Deploy application
    kubectl apply -f k8s/deployment.yaml -n ${K8S_NAMESPACE}
    kubectl apply -f k8s/service.yaml -n ${K8S_NAMESPACE}
    
    # Wait for deployment
    kubectl rollout status deployment/${PROJECT_NAME} -n ${K8S_NAMESPACE}
    
    if [ $? -eq 0 ]; then
        print_success "Kubernetes deployment completed"
        
        # Get service URL
        SERVICE_URL=$(kubectl get service ${PROJECT_NAME} -n ${K8S_NAMESPACE} -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
        if [ -n "$SERVICE_URL" ]; then
            print_info "Service available at http://${SERVICE_URL}:8000"
        else
            print_info "Service deployed - check with: kubectl get svc -n ${K8S_NAMESPACE}"
        fi
    else
        print_error "Kubernetes deployment failed"
        exit 1
    fi
}

deploy_local() {
    print_info "Deploying locally..."
    
    # Install dependencies
    pip install -r requirements.txt
    
    # Set environment variables
    export RPC_URL_SEPOLIA=${RPC_URL_SEPOLIA}
    export PRIVATE_KEY=${PRIVATE_KEY}
    export FAUCET_CONTRACT_ADDRESS=${FAUCET_CONTRACT_ADDRESS}
    
    # Start API server
    python src/api.py &
    API_PID=$!
    
    # Start dashboard (if available)
    if command -v streamlit &> /dev/null; then
        streamlit run src/dashboard.py --server.port 8080 &
        DASHBOARD_PID=$!
        print_info "Dashboard started at http://localhost:8080"
    fi
    
    print_success "Local deployment completed"
    print_info "API available at http://localhost:8000"
    print_info "Press Ctrl+C to stop"
    
    # Wait for interrupt
    trap "kill $API_PID $DASHBOARD_PID 2>/dev/null; exit" INT
    wait
}

test_deployment() {
    print_info "Testing deployment..."
    
    # Wait for service to be ready
    sleep 10
    
    # Test health endpoint
    if curl -f http://localhost:8000/health > /dev/null 2>&1; then
        print_success "Health check passed"
    else
        print_error "Health check failed"
        return 1
    fi
    
    # Test API documentation
    if curl -f http://localhost:8000/docs > /dev/null 2>&1; then
        print_success "API documentation accessible"
    else
        print_warning "API documentation not accessible"
    fi
    
    print_success "Deployment test completed"
}

show_usage() {
    echo "Usage: $0 [OPTIONS] COMMAND"
    echo ""
    echo "Commands:"
    echo "  docker      Deploy using Docker"
    echo "  kubernetes  Deploy to Kubernetes"
    echo "  local       Deploy locally"
    echo "  test        Test deployment"
    echo "  build       Build Docker image only"
    echo "  clean       Clean up deployment"
    echo ""
    echo "Options:"
    echo "  -h, --help  Show this help message"
    echo ""
    echo "Environment Variables:"
    echo "  RPC_URL_SEPOLIA           Sepolia RPC URL"
    echo "  PRIVATE_KEY               Private key for transactions"
    echo "  FAUCET_CONTRACT_ADDRESS   Deployed contract address"
    echo ""
    echo "Examples:"
    echo "  $0 docker"
    echo "  $0 kubernetes"
    echo "  $0 local"
    echo "  RPC_URL_SEPOLIA=https://... $0 docker"
}

cleanup() {
    print_info "Cleaning up..."
    
    # Stop Docker container
    docker stop ${PROJECT_NAME} 2>/dev/null || true
    docker rm ${PROJECT_NAME} 2>/dev/null || true
    
    # Remove Docker image
    docker rmi ${DOCKER_IMAGE} 2>/dev/null || true
    
    # Clean Kubernetes deployment
    if [ "$K8S_AVAILABLE" = true ]; then
        kubectl delete -f k8s/deployment.yaml -n ${K8S_NAMESPACE} 2>/dev/null || true
        kubectl delete -f k8s/service.yaml -n ${K8S_NAMESPACE} 2>/dev/null || true
        kubectl delete configmap faucet-config -n ${K8S_NAMESPACE} 2>/dev/null || true
        kubectl delete secret faucet-secrets -n ${K8S_NAMESPACE} 2>/dev/null || true
    fi
    
    print_success "Cleanup completed"
}

# Main script
main() {
    # Parse command line arguments
    case "${1:-}" in
        docker)
            check_dependencies
            build_docker_image
            deploy_docker
            test_deployment
            ;;
        kubernetes)
            check_dependencies
            build_docker_image
            deploy_kubernetes
            test_deployment
            ;;
        local)
            check_dependencies
            deploy_local
            ;;
        test)
            test_deployment
            ;;
        build)
            check_dependencies
            build_docker_image
            ;;
        clean)
            cleanup
            ;;
        -h|--help|"")
            show_usage
            ;;
        *)
            print_error "Unknown command: $1"
            show_usage
            exit 1
            ;;
    esac
}

# Check environment variables
if [ -z "$RPC_URL_SEPOLIA" ]; then
    print_warning "RPC_URL_SEPOLIA not set - using default"
    export RPC_URL_SEPOLIA="https://sepolia.infura.io/v3/YOUR_KEY"
fi

if [ -z "$PRIVATE_KEY" ]; then
    print_warning "PRIVATE_KEY not set - using demo key"
    export PRIVATE_KEY="0x0000000000000000000000000000000000000000000000000000000000000001"
fi

if [ -z "$FAUCET_CONTRACT_ADDRESS" ]; then
    print_warning "FAUCET_CONTRACT_ADDRESS not set"
    export FAUCET_CONTRACT_ADDRESS=""
fi

# Run main function
main "$@" 