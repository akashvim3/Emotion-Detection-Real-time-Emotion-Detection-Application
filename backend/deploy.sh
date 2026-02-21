#!/bin/bash

# Emotion Detection System Deployment Script
# This script automates the deployment of the emotion detection system

set -e  # Exit on any error

echo "🚀 Starting Emotion Detection System Deployment..."

# Configuration
ENVIRONMENT=${1:-production}
BUILD_NUMBER=${2:-$(date +%Y%m%d-%H%M%S)}
REGISTRY_URL=${REGISTRY_URL:-localhost:5000}
PROJECT_NAME="emotion-detection"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Helper functions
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

# Check requirements
check_requirements() {
    log_info "Checking deployment requirements..."

    # Check Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed"
        exit 1
    fi

    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose is not installed"
        exit 1
    fi

    # Check if .env file exists
    if [ ! -f ".env" ]; then
        log_warning ".env file not found, using .env.example"
        cp .env.example .env
    fi

    log_success "All requirements satisfied"
}

# Build images
build_images() {
    log_info "Building Docker images..."

    # Build backend
    log_info "Building backend image..."
    docker build -t ${PROJECT_NAME}-backend:${BUILD_NUMBER} ./backend
    docker tag ${PROJECT_NAME}-backend:${BUILD_NUMBER} ${PROJECT_NAME}-backend:latest

    # Build frontend
    log_info "Building frontend image..."
    docker build -t ${PROJECT_NAME}-frontend:${BUILD_NUMBER} ./frontend
    docker tag ${PROJECT_NAME}-frontend:${BUILD_NUMBER} ${PROJECT_NAME}-frontend:latest

    log_success "Docker images built successfully"
}

# Run tests
run_tests() {
    log_info "Running tests..."

    # Backend tests
    log_info "Running backend tests..."
    docker run --rm ${PROJECT_NAME}-backend:latest python -m pytest tests/ -v

    # Frontend tests (if any)
    log_info "Running frontend tests..."
    docker run --rm ${PROJECT_NAME}-frontend:latest npm test -- --coverage --watchAll=false

    log_success "All tests passed"
}

# Deploy to staging
deploy_staging() {
    log_info "Deploying to staging environment..."

    # Use staging compose file
    docker-compose -f docker-compose.yml -f docker-compose.staging.yml up -d

    # Wait for services to be ready
    log_info "Waiting for services to be ready..."
    sleep 30

    # Health check
    if curl -f http://localhost:5000/health > /dev/null 2>&1; then
        log_success "Staging deployment successful"
    else
        log_error "Staging deployment failed - health check failed"
        exit 1
    fi
}

# Deploy to production
deploy_production() {
    log_info "Deploying to production environment..."

    # Backup current database
    backup_database

    # Deploy with production config
    docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

    # Wait for services
    log_info "Waiting for services to be ready..."
    sleep 60

    # Health check
    if curl -f http://localhost/health > /dev/null 2>&1; then
        log_success "Production deployment successful"
    else
        log_error "Production deployment failed - health check failed"
        rollback_deployment
        exit 1
    fi
}

# Backup database
backup_database() {
    log_info "Creating database backup..."

    BACKUP_FILE="backup_$(date +%Y%m%d_%H%M%S).sql"

    docker-compose exec -T postgres pg_dump -U postgres emotion_detection > "backups/${BACKUP_FILE}"

    log_success "Database backup created: ${BACKUP_FILE}"
}

# Rollback deployment
rollback_deployment() {
    log_warning "Rolling back deployment..."

    # Stop current containers
    docker-compose down

    # Start previous version (assuming it was tagged as previous)
    docker-compose up -d

    log_info "Rollback completed"
}

# Run database migrations
run_migrations() {
    log_info "Running database migrations..."

    docker-compose exec backend flask db upgrade

    log_success "Database migrations completed"
}

# Setup monitoring
setup_monitoring() {
    log_info "Setting up monitoring..."

    # Start monitoring stack
    docker-compose -f docker-compose.monitoring.yml up -d

    log_success "Monitoring setup completed"
}

# Cleanup old images
cleanup() {
    log_info "Cleaning up old Docker images..."

    # Remove dangling images
    docker image prune -f

    # Remove old versions (keep last 3)
    docker images ${PROJECT_NAME}-backend --format "table {{.Tag}}" | tail -n +4 | xargs -r docker rmi ${PROJECT_NAME}-backend: 2>/dev/null || true
    docker images ${PROJECT_NAME}-frontend --format "table {{.Tag}}" | tail -n +4 | xargs -r docker rmi ${PROJECT_NAME}-frontend: 2>/dev/null || true

    log_success "Cleanup completed"
}

# Main deployment flow
main() {
    log_info "Environment: ${ENVIRONMENT}"
    log_info "Build Number: ${BUILD_NUMBER}"

    check_requirements
    build_images

    # Skip tests in development
    if [ "${ENVIRONMENT}" != "development" ]; then
        run_tests
    fi

    case ${ENVIRONMENT} in
        "development")
            log_info "Starting development environment..."
            docker-compose up -d
            ;;
        "staging")
            deploy_staging
            ;;
        "production")
            deploy_production
            run_migrations
            setup_monitoring
            ;;
        *)
            log_error "Unknown environment: ${ENVIRONMENT}"
            exit 1
            ;;
    esac

    cleanup

    log_success "🎉 Deployment completed successfully!"
    log_info "Application is running at: http://localhost"
    log_info "API documentation: http://localhost/api/docs"
    log_info "Monitoring dashboard: http://localhost:3001"
}

# Handle script termination
trap 'log_error "Deployment interrupted"; exit 1' INT TERM

# Create necessary directories
mkdir -p backups logs

# Run main deployment
main "$@"
