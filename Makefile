# Foresight Makefile
.PHONY: help install dev test lint build clean docker-up docker-down run

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install foresight package
	pip install -e .

dev: ## Install with dev dependencies
	pip install -e ".[dev]"

test: ## Run test suite
	python -m pytest tests/ -v --tb=short

test-cov: ## Run tests with coverage
	python -m pytest tests/ -v --cov=foresight --cov-report=html

lint: ## Run linters
	ruff check foresight/ tests/
	black --check foresight/ tests/

format: ## Auto-format code
	black foresight/ tests/
	ruff check --fix foresight/ tests/

build: ## Build the sample C++ pipeline
	cd sample_pipeline && mkdir -p build && cd build && cmake .. && make -j$$(nproc)

clean: ## Clean build artifacts and output
	rm -rf output/ build/ dist/ *.egg-info sample_pipeline/build/
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

docker-up: ## Start Docker services (CARLA + Redis)
	docker-compose up -d carla redis
	@echo "Waiting for CARLA to initialize..."
	sleep 30
	docker-compose up testdriver

docker-down: ## Stop Docker services
	docker-compose down

run: ## Run Foresight with default config
	python -m foresight.run --config config/default.yaml

scenarios: ## List available scenarios
	python -m foresight.run --list-scenarios
