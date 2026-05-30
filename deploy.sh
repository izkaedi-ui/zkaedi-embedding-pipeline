#!/bin/bash

# Quantum Audio Processing System - Deployment Script
# Complete deployment automation for production and development environments

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
ENVIRONMENT="${1:-development}"
COMPOSE_FILE="docker-compose.yml"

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

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    # Check if Docker daemon is running
    if ! docker info &> /dev/null; then
        log_error "Docker daemon is not running. Please start Docker first."
        exit 1
    fi
    
    log_success "Prerequisites check passed"
}

# Create necessary directories
create_directories() {
    log_info "Creating necessary directories..."
    
    mkdir -p "$PROJECT_ROOT/data"
    mkdir -p "$PROJECT_ROOT/models"
    mkdir -p "$PROJECT_ROOT/config"
    mkdir -p "$PROJECT_ROOT/logs"
    mkdir -p "$PROJECT_ROOT/nginx/ssl"
    mkdir -p "$PROJECT_ROOT/monitoring/grafana/dashboards"
    mkdir -p "$PROJECT_ROOT/monitoring/grafana/datasources"
    
    log_success "Directories created"
}

# Generate SSL certificates for development
generate_ssl_certificates() {
    log_info "Generating SSL certificates for development..."
    
    if [[ "$ENVIRONMENT" == "development" ]]; then
        # Generate self-signed certificate for development
        openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
            -keyout "$PROJECT_ROOT/nginx/ssl/key.pem" \
            -out "$PROJECT_ROOT/nginx/ssl/cert.pem" \
            -subj "/C=US/ST=State/L=City/O=Organization/CN=localhost"
        
        log_success "SSL certificates generated for development"
    else
        log_warning "For production, please provide valid SSL certificates in nginx/ssl/"
    fi
}

# Create configuration files
create_configurations() {
    log_info "Creating configuration files..."
    
    # Redis configuration
    cat > "$PROJECT_ROOT/config/redis.conf" << 'EOF'
# Redis configuration for Quantum Audio Processing System
bind 0.0.0.0
port 6379
timeout 0
tcp-keepalive 300
daemonize no
supervised no
pidfile /var/run/redis_6379.pid
loglevel notice
logfile ""
databases 16
save 900 1
save 300 10
save 60 10000
stop-writes-on-bgsave-error yes
rdbcompression yes
rdbchecksum yes
dbfilename dump.rdb
dir /data
maxmemory 1gb
maxmemory-policy allkeys-lru
appendonly yes
appendfilename "appendonly.aof"
appendfsync everysec
no-appendfsync-on-rewrite no
auto-aof-rewrite-percentage 100
auto-aof-rewrite-min-size 64mb
EOF

    # Prometheus configuration
    cat > "$PROJECT_ROOT/monitoring/prometheus.yml" << 'EOF'
global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  # - "first_rules.yml"
  # - "second_rules.yml"

scrape_configs:
  - job_name: 'prometheus'
    static_configs:
      - targets: ['localhost:9090']

  - job_name: 'quantum-audio-api'
    static_configs:
      - targets: ['quantum-audio-api:8000']
    metrics_path: '/metrics'
    scrape_interval: 30s

  - job_name: 'nginx'
    static_configs:
      - targets: ['nginx:80']
    metrics_path: '/nginx_status'
    scrape_interval: 30s
EOF

    # Grafana datasource configuration
    cat > "$PROJECT_ROOT/monitoring/grafana/datasources/prometheus.yml" << 'EOF'
apiVersion: 1

datasources:
  - name: Prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
    isDefault: true
EOF

    # Filebeat configuration
    cat > "$PROJECT_ROOT/monitoring/filebeat.yml" << 'EOF'
filebeat.inputs:
- type: container
  paths:
    - '/var/lib/docker/containers/*/*.log'

processors:
- add_docker_metadata:
    host: "unix:///var/run/docker.sock"

output.elasticsearch:
  hosts: ["elasticsearch:9200"]
  indices:
    - index: "filebeat-%{[agent.version]}-%{+yyyy.MM.dd}"

setup.kibana:
  host: "kibana:5601"
EOF

    log_success "Configuration files created"
}

# Build and start services
deploy_services() {
    log_info "Deploying Quantum Audio Processing System..."
    
    # Stop existing services
    log_info "Stopping existing services..."
    docker-compose -f "$COMPOSE_FILE" down --remove-orphans || true
    
    # Build images
    log_info "Building Docker images..."
    docker-compose -f "$COMPOSE_FILE" build --no-cache
    
    # Start services
    log_info "Starting services..."
    docker-compose -f "$COMPOSE_FILE" up -d
    
    # Wait for services to be ready
    log_info "Waiting for services to be ready..."
    sleep 30
    
    # Check service health
    check_service_health
    
    log_success "Deployment completed successfully"
}

# Check service health
check_service_health() {
    log_info "Checking service health..."
    
    # Check API health
    if curl -f http://localhost:8000/health &> /dev/null; then
        log_success "API service is healthy"
    else
        log_error "API service is not responding"
        return 1
    fi
    
    # Check frontend health
    if curl -f http://localhost:3000/ &> /dev/null; then
        log_success "Frontend service is healthy"
    else
        log_error "Frontend service is not responding"
        return 1
    fi
    
    # Check nginx health
    if curl -f http://localhost/health &> /dev/null; then
        log_success "Nginx reverse proxy is healthy"
    else
        log_error "Nginx reverse proxy is not responding"
        return 1
    fi
}

# Display deployment information
show_deployment_info() {
    log_info "Deployment Information:"
    echo
    echo "🌐 Services:"
    echo "  • Frontend: http://localhost:3000"
    echo "  • API: http://localhost:8000"
    echo "  • API Docs: http://localhost:8000/docs"
    echo "  • Nginx: http://localhost (reverse proxy)"
    echo "  • Grafana: http://localhost:3001 (admin/admin)"
    echo "  • Prometheus: http://localhost:9090"
    echo "  • Kibana: http://localhost:5601"
    echo
    echo "🔧 Management:"
    echo "  • View logs: docker-compose logs -f"
    echo "  • Stop services: docker-compose down"
    echo "  • Restart services: docker-compose restart"
    echo "  • Update services: ./deploy.sh"
    echo
    echo "📊 Monitoring:"
    echo "  • Health check: curl http://localhost/health"
    echo "  • API health: curl http://localhost:8000/health"
    echo
}

# Development setup
setup_development() {
    log_info "Setting up development environment..."
    
    # Create frontend directory if it doesn't exist
    if [[ ! -d "$PROJECT_ROOT/frontend" ]]; then
        log_info "Creating frontend directory..."
        mkdir -p "$PROJECT_ROOT/frontend"
        
        # Create basic frontend structure
        cat > "$PROJECT_ROOT/frontend/Dockerfile" << 'EOF'
FROM node:18-alpine as build

WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm ci

# Copy source code
COPY . .

# Build application
RUN npm run build

# Production image
FROM nginx:alpine

# Copy build files
COPY --from=build /app/dist /usr/share/nginx/html

# Copy nginx configuration
COPY nginx.conf /etc/nginx/nginx.conf

# Expose port
EXPOSE 3000

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:3000/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
EOF

        cat > "$PROJECT_ROOT/frontend/package.json" << 'EOF'
{
  "name": "quantum-audio-frontend",
  "version": "2.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "preview": "vite preview",
    "test": "vitest",
    "lint": "eslint . --ext ts,tsx --report-unused-disable-directives --max-warnings 0"
  },
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.8.0",
    "lucide-react": "^0.263.1",
    "recharts": "^2.7.0",
    "axios": "^1.4.0",
    "react-query": "^3.39.0",
    "zustand": "^4.3.0",
    "react-hook-form": "^7.44.0",
    "react-hot-toast": "^2.4.0",
    "framer-motion": "^10.12.0",
    "tailwindcss": "^3.3.0",
    "clsx": "^2.0.0",
    "date-fns": "^2.30.0",
    "react-dropzone": "^14.2.0",
    "wavesurfer.js": "^7.0.0",
    "plotly.js": "^2.24.0",
    "react-plotly.js": "^2.6.0",
    "socket.io-client": "^4.7.0"
  },
  "devDependencies": {
    "@types/react": "^18.2.0",
    "@types/react-dom": "^18.2.0",
    "@types/node": "^20.0.0",
    "@types/plotly.js": "^2.12.0",
    "typescript": "^5.0.0",
    "vite": "^4.4.0",
    "@vitejs/plugin-react": "^4.0.0",
    "eslint": "^8.45.0",
    "@typescript-eslint/eslint-plugin": "^6.0.0",
    "@typescript-eslint/parser": "^6.0.0",
    "vitest": "^0.34.0",
    "@testing-library/react": "^14.0.0",
    "@testing-library/jest-dom": "^6.0.0",
    "autoprefixer": "^10.4.0",
    "postcss": "^8.4.0"
  }
}
EOF

        log_success "Frontend structure created"
    fi
}

# Production setup
setup_production() {
    log_info "Setting up production environment..."
    
    # Check for SSL certificates
    if [[ ! -f "$PROJECT_ROOT/nginx/ssl/cert.pem" ]] || [[ ! -f "$PROJECT_ROOT/nginx/ssl/key.pem" ]]; then
        log_error "SSL certificates not found. Please provide valid certificates in nginx/ssl/"
        log_info "For development, run: ./deploy.sh development"
        exit 1
    fi
    
    # Set production environment variables
    export QUANTUM_AUDIO_ENV=production
    export LOG_LEVEL=WARNING
    
    log_success "Production environment configured"
}

# Main deployment function
main() {
    log_info "Starting Quantum Audio Processing System deployment..."
    log_info "Environment: $ENVIRONMENT"
    
    # Check prerequisites
    check_prerequisites
    
    # Create directories
    create_directories
    
    # Generate SSL certificates
    generate_ssl_certificates
    
    # Create configurations
    create_configurations
    
    # Environment-specific setup
    if [[ "$ENVIRONMENT" == "development" ]]; then
        setup_development
    else
        setup_production
    fi
    
    # Deploy services
    deploy_services
    
    # Show deployment information
    show_deployment_info
    
    log_success "Deployment completed successfully!"
}

# Handle script arguments
case "${1:-development}" in
    "development"|"dev")
        ENVIRONMENT="development"
        main
        ;;
    "production"|"prod")
        ENVIRONMENT="production"
        main
        ;;
    "stop")
        log_info "Stopping all services..."
        docker-compose -f "$COMPOSE_FILE" down --remove-orphans
        log_success "Services stopped"
        ;;
    "restart")
        log_info "Restarting services..."
        docker-compose -f "$COMPOSE_FILE" restart
        log_success "Services restarted"
        ;;
    "logs")
        log_info "Showing service logs..."
        docker-compose -f "$COMPOSE_FILE" logs -f
        ;;
    "status")
        log_info "Service status:"
        docker-compose -f "$COMPOSE_FILE" ps
        ;;
    "clean")
        log_warning "This will remove all containers, volumes, and images. Are you sure? (y/N)"
        read -r response
        if [[ "$response" =~ ^([yY][eE][sS]|[yY])$ ]]; then
            log_info "Cleaning up..."
            docker-compose -f "$COMPOSE_FILE" down -v --rmi all
            docker system prune -f
            log_success "Cleanup completed"
        else
            log_info "Cleanup cancelled"
        fi
        ;;
    "help"|"-h"|"--help")
        echo "Quantum Audio Processing System - Deployment Script"
        echo
        echo "Usage: $0 [COMMAND]"
        echo
        echo "Commands:"
        echo "  development, dev  Deploy development environment (default)"
        echo "  production, prod  Deploy production environment"
        echo "  stop              Stop all services"
        echo "  restart           Restart all services"
        echo "  logs              Show service logs"
        echo "  status            Show service status"
        echo "  clean             Remove all containers, volumes, and images"
        echo "  help              Show this help message"
        echo
        echo "Examples:"
        echo "  $0                    # Deploy development environment"
        echo "  $0 production         # Deploy production environment"
        echo "  $0 stop               # Stop all services"
        echo "  $0 logs               # Show logs"
        ;;
    *)
        log_error "Unknown command: $1"
        echo "Run '$0 help' for usage information"
        exit 1
        ;;
esac 