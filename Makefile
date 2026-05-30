# Quantum Audio Processing System - Makefile
# =========================================

.PHONY: help install install-dev test test-cov lint format clean build run dev docker-build docker-run docker-stop docs

# Variables
PYTHON := python3
PIP := pip3
PYTEST := pytest
BLACK := black
ISORT := isort
FLAKE8 := flake8
MYPY := mypy
UVICORN := uvicorn

# Project info
PROJECT_NAME := quantum-audio-service
VERSION := 2.0.0

# Directories
SRC_DIR := src
TESTS_DIR := tests
DOCS_DIR := docs
BUILD_DIR := build
DIST_DIR := dist

# Files
REQUIREMENTS := requirements.txt
ENV_FILE := .env
PYPROJECT := pyproject.toml

# Default target
help: ## Show this help message
	@echo "🚀 Quantum Audio Processing System"
	@echo "=================================="
	@echo ""
	@echo "Available commands:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# Installation
install: ## Install production dependencies
	@echo "📦 Installing production dependencies..."
	$(PIP) install -r $(REQUIREMENTS)

install-dev: ## Install development dependencies
	@echo "🔧 Installing development dependencies..."
	$(PIP) install -r $(REQUIREMENTS)
	$(PIP) install -e .

# Development
dev: ## Start development server with auto-reload
	@echo "🚀 Starting development server..."
	$(UVICORN) src.api.main:app --host 0.0.0.0 --port 8000 --reload --log-level debug

run: ## Start production server
	@echo "🏭 Starting production server..."
	$(UVICORN) src.api.main:app --host 0.0.0.0 --port 8000 --workers 4

# Testing
test: ## Run all tests
	@echo "🧪 Running tests..."
	$(PYTEST) $(TESTS_DIR) -v

test-cov: ## Run tests with coverage
	@echo "📊 Running tests with coverage..."
	$(PYTEST) $(TESTS_DIR) --cov=$(SRC_DIR) --cov-report=html --cov-report=term-missing -v

test-fast: ## Run tests quickly (no coverage)
	@echo "⚡ Running fast tests..."
	$(PYTEST) $(TESTS_DIR) -x -v

test-unit: ## Run unit tests only
	@echo "🔬 Running unit tests..."
	$(PYTEST) $(TESTS_DIR)/unit -v

test-integration: ## Run integration tests only
	@echo "🔗 Running integration tests..."
	$(PYTEST) $(TESTS_DIR)/integration -v

# Code Quality
lint: ## Run all linting checks
	@echo "🔍 Running linting checks..."
	$(FLAKE8) $(SRC_DIR) $(TESTS_DIR)
	$(MYPY) $(SRC_DIR)

format: ## Format code with black and isort
	@echo "🎨 Formatting code..."
	$(BLACK) $(SRC_DIR) $(TESTS_DIR)
	$(ISORT) $(SRC_DIR) $(TESTS_DIR)

format-check: ## Check if code is formatted correctly
	@echo "✅ Checking code formatting..."
	$(BLACK) --check $(SRC_DIR) $(TESTS_DIR)
	$(ISORT) --check-only $(SRC_DIR) $(TESTS_DIR)

# Project Setup
init: ## Initialize project structure
	@echo "🚀 Initializing project structure..."
	$(PYTHON) scripts/init_project.py --force

init-fastapi: ## Initialize with FastAPI template
	@echo "🎨 Initializing with FastAPI template..."
	$(PYTHON) scripts/init_project.py --template fastapi --force

init-cli: ## Initialize with CLI template
	@echo "💻 Initializing with CLI template..."
	$(PYTHON) scripts/init_project.py --template cli --force

init-worker: ## Initialize with worker template
	@echo "⚙️ Initializing with worker template..."
	$(PYTHON) scripts/init_project.py --template worker --force

# Database
db-migrate: ## Run database migrations
	@echo "🗄️ Running database migrations..."
	alembic upgrade head

db-rollback: ## Rollback database migrations
	@echo "↩️ Rolling back database migrations..."
	alembic downgrade -1

db-reset: ## Reset database (DANGER: destroys data)
	@echo "⚠️ Resetting database..."
	rm -f quantum_audio.db
	alembic upgrade head

# Docker
docker-build: ## Build Docker image
	@echo "🐳 Building Docker image..."
	docker build -t $(PROJECT_NAME):$(VERSION) .

docker-run: ## Run Docker container
	@echo "🚀 Running Docker container..."
	docker run -p 8000:8000 --env-file $(ENV_FILE) $(PROJECT_NAME):$(VERSION)

docker-stop: ## Stop all project containers
	@echo "🛑 Stopping Docker containers..."
	docker-compose down

docker-clean: ## Clean Docker images and containers
	@echo "🧹 Cleaning Docker..."
	docker system prune -f

# Documentation
docs: ## Build documentation
	@echo "📚 Building documentation..."
	mkdocs build

docs-serve: ## Serve documentation locally
	@echo "🌐 Serving documentation..."
	mkdocs serve

# Monitoring
health: ## Check system health
	@echo "❤️ Checking system health..."
	curl -f http://localhost:8000/health || echo "Service not running"

metrics: ## Show system metrics
	@echo "📊 System metrics:"
	@ps aux | grep uvicorn | grep -v grep || echo "No uvicorn processes found"

# Cleanup
clean: ## Clean build artifacts
	@echo "🧹 Cleaning build artifacts..."
	rm -rf $(BUILD_DIR) $(DIST_DIR)
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf .coverage
	find . -type d -name __pycache__ -delete
	find . -type f -name "*.pyc" -delete

clean-all: clean ## Clean everything including Docker
	@echo "🧹 Deep cleaning..."
	$(MAKE) docker-clean
	rm -rf logs/
	rm -rf data/
	rm -f *.db

# Security
security-check: ## Run security checks
	@echo "🔒 Running security checks..."
	bandit -r $(SRC_DIR)
	safety check

# Performance
benchmark: ## Run performance benchmarks
	@echo "⚡ Running benchmarks..."
	$(PYTEST) $(TESTS_DIR) --benchmark-only

profile: ## Run with profiling
	@echo "📈 Running with profiling..."
	$(PYTHON) -m cProfile -o profile.stats -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000

# Development Workflow
setup: install-dev init ## Complete development setup
	@echo "✅ Development environment ready!"

pre-commit: format lint test ## Run pre-commit checks
	@echo "✅ Pre-commit checks passed!"

ci: format-check lint test-cov security-check ## Run CI pipeline
	@echo "✅ CI pipeline passed!"

# Utilities
logs: ## Show application logs
	@echo "📋 Application logs:"
	@tail -f logs/quantum_audio.log || echo "No log file found"

shell: ## Start Python shell with project context
	@echo "🐍 Starting Python shell..."
	$(PYTHON) -i -c "import sys; sys.path.insert(0, '.'); from src.core.config.settings import Settings; print('Settings loaded!')"

# Production
deploy: ## Deploy to production
	@echo "🚀 Deploying to production..."
	$(MAKE) clean
	$(MAKE) install
	$(MAKE) db-migrate
	$(MAKE) run

# Helpers
version: ## Show project version
	@echo "$(PROJECT_NAME) v$(VERSION)"

status: ## Show project status
	@echo "📊 Project Status:"
	@echo "  Python: $(shell $(PYTHON) --version)"
	@echo "  Project: $(PROJECT_NAME) v$(VERSION)"
	@echo "  Environment: $(shell echo $$ENVIRONMENT)"
	@echo "  Debug: $(shell echo $$DEBUG)"

# Default target
.DEFAULT_GOAL := help 