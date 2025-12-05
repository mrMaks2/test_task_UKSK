.PHONY: help build up down logs test migrate clean superuser worker beat shell

help: ## Show this help message
	@echo "Usage: make [target]"
	@echo ""
	@echo "Available targets:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

build: ## Build Docker images
	docker-compose build

up: ## Start all services in detached mode
	docker-compose up -d

down: ## Stop all services
	docker-compose down

logs: ## View logs from all services
	docker-compose logs -f

logs-web: ## View web service logs
	docker-compose logs -f web

logs-worker: ## View worker service logs
	docker-compose logs -f worker

logs-redis: ## View redis service logs
	docker-compose logs -f redis

logs-db: ## View database service logs
	docker-compose logs -f db

test: ## Run tests
	docker-compose exec web python manage.py test --noinput

test-coverage: ## Run tests with coverage
	docker-compose exec web python -m pytest --cov=payouts --cov-report=html

migrate: ## Run database migrations
	docker-compose exec web python manage.py migrate

makemigrations: ## Create new migrations
	docker-compose exec web python manage.py makemigrations

shell: ## Open Django shell
	docker-compose exec web python manage.py shell

dbshell: ## Open database shell
	docker-compose exec web python manage.py dbshell

superuser: ## Create superuser
	docker-compose exec web python manage.py createsuperuser

clean: ## Remove containers, volumes and temporary files
	docker-compose down -v
	rm -rf __pycache__ */__pycache__
	find . -name "*.pyc" -delete

clean-pyc: ## Clean Python cache files
	find . -name "*.pyc" -delete
	find . -name "__pycache__" -delete

worker: ## Start Celery worker
	docker-compose exec worker celery -A payout_service.celery worker -l info

beat: ## Start Celery beat (scheduler)
	docker-compose exec beat celery -A payout_service.celery beat -l info

flower: ## Start Flower (Celery monitoring)
	docker-compose exec worker celery -A payout_service.celery flower --port=5555

health: ## Check service health
	curl http://localhost:8000/

status: ## Show service status
	docker-compose ps

restart: ## Restart all services
	docker-compose restart

requirements: ## Update requirements.txt
	docker-compose exec web pip freeze > requirements.txt

format: ## Format code with black
	docker-compose exec web black .

lint: ## Run code linting
	docker-compose exec web flake8 .

collectstatic: ## Collect static files
	docker-compose exec web python manage.py collectstatic --noinput

backup-db: ## Backup database
	docker-compose exec db pg_dump -U postgres payouts > backup_$(shell date +%Y%m%d_%H%M%S).sql

load-fixtures: ## Load fixtures
	docker-compose exec web python manage.py loaddata fixtures/*.json

check: ## Run all checks (lint, test, migrate)
	@echo "Running lint..."
	@make lint
	@echo "Running tests..."
	@make test
	@echo "Checking migrations..."
	@docker-compose exec web python manage.py makemigrations --check --dry-run