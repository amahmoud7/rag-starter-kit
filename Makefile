# RAG Starter Kit — Common Commands
# Usage: make <target>

.PHONY: setup dev test docker-up docker-down lint clean

# ─── Setup ───────────────────────────────────────────────────

setup: ## Initial project setup
	@echo "Setting up backend..."
	cd backend && pip install -r requirements.txt
	@echo "Setting up frontend..."
	cd frontend && npm install
	@echo "Creating .env from example..."
	@test -f backend/.env || cp backend/.env.example backend/.env
	@echo ""
	@echo "Done! Edit backend/.env with your API keys, then run: make dev"

# ─── Development ─────────────────────────────────────────────

dev: ## Start both backend and frontend for development
	@echo "Starting backend on :8000 and frontend on :5173..."
	@$(MAKE) -j2 dev-backend dev-frontend

dev-backend: ## Start backend only
	cd backend && uvicorn app.main:app --reload --port 8000

dev-frontend: ## Start frontend only
	cd frontend && npm run dev

# ─── Testing ─────────────────────────────────────────────────

test: ## Run all tests
	cd backend && pytest -v

test-unit: ## Run unit tests only
	cd backend && pytest tests/unit/ -v

test-cov: ## Run tests with coverage report
	cd backend && pytest --cov=app --cov-report=term-missing

# ─── Docker ──────────────────────────────────────────────────

docker-up: ## Start all services with Docker Compose
	docker-compose up -d

docker-down: ## Stop all services
	docker-compose down

docker-logs: ## Follow container logs
	docker-compose logs -f

docker-build: ## Rebuild Docker images
	docker-compose build --no-cache

# ─── Code Quality ────────────────────────────────────────────

lint: ## Run linters
	cd backend && python -m flake8 app/ --max-line-length=120 --ignore=E501
	cd backend && python -m isort app/ --check-only

format: ## Auto-format code
	cd backend && python -m black app/ --line-length=120
	cd backend && python -m isort app/

# ─── Utilities ───────────────────────────────────────────────

clean: ## Remove temporary files and caches
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true

help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

.DEFAULT_GOAL := help
