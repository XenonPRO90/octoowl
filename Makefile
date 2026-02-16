.PHONY: help setup install run docker-up docker-down clean test

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-30s\033[0m %s\n", $$1, $$2}'

setup: ## Complete setup (venv, deps, docker)
	@echo "🦉🐙 Setting up OctoOwl Bot..."
	python3 -m venv venv || python -m venv venv
	. venv/bin/activate && pip install --upgrade pip
	. venv/bin/activate && pip install -r requirements.txt
	make docker-up
	@echo "✅ Setup complete! Run 'make run' to start the bot"

install: ## Install Python dependencies
	. venv/bin/activate && pip install -r requirements.txt

run: ## Run the bot
	@echo "🚀 Starting OctoOwl Bot..."
	. venv/bin/activate && python bot/main.py

docker-up: ## Start Docker containers
	docker-compose up -d
	@echo "⏳ Waiting for containers..."
	@sleep 5
	docker-compose ps

docker-down: ## Stop Docker containers
	docker-compose down

docker-logs: ## Show Docker logs
	docker-compose logs -f

clean: ## Clean up cache and temp files
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name "*.log" -delete

test: ## Run tests
	. venv/bin/activate && pytest tests/

format: ## Format code with black
	. venv/bin/activate && black bot/

lint: ## Lint code with flake8
	. venv/bin/activate && flake8 bot/

dev: docker-up ## Start in development mode
	make run