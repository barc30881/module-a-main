.PHONY: help install setup test lint format clean docker-up docker-down

help:  ## Show this help
	@echo "Module A Development Commands"
	@echo ""
	@echo "Usage: make [target]"
	@echo ""
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install:  ## Install dependencies
	pip install --upgrade pip
	pip install -e .[dev,notebook]

setup:  ## Full setup (install + env + db)
	chmod +x setup.sh
	./setup.sh

test:  ## Run tests
	pytest tests/ -v --cov=app --cov-report=html

lint:  ## Run linting
	flake8 app/ tests/
	mypy app/
	black app/ tests/ --check

format:  ## Format code
	black app/ tests/
	isort app/ tests/

docker-up:  ## Start Docker services
	docker-compose up --build -d

docker-down:  ## Stop Docker services
	docker-compose down

dev:  ## Start development server
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

clean:  ## Clean up generated files
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +

db-shell:  ## Connect to database shell
	docker-compose exec db psql -U postgres -d module_a

redis-cli:  ## Connect to Redis CLI
	docker-compose exec redis redis-cli

notebook:  ## Start Jupyter notebook
	jupyter notebook notebooks/ --ip=0.0.0.0 --port=8888 --no-browser --allow-root

requirements:  ## Update requirements.txt
	pip freeze > requirements.txt