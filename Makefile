.PHONY: help infra-up infra-down backend-setup backend-dev backend-test frontend-setup frontend-dev clean bench-data bench bench-test bench-sweep

# Default shell
SHELL := /bin/bash

help:
	@echo "RAGForge Development Automation Commands (macOS):"
	@echo "  make infra-up        - Start PostgreSQL & Redis via Docker Compose"
	@echo "  make infra-down      - Stop PostgreSQL & Redis containers"
	@echo "  make backend-setup   - Create virtual environment and install backend dependencies"
	@echo "  make backend-dev     - Run FastAPI development server with hot reload"
	@echo "  make backend-test    - Run backend Pytest test suite"
	@echo "  make frontend-setup  - Install frontend Node.js packages"
	@echo "  make frontend-dev    - Run Next.js development server"
	@echo "  make bench-data      - Download a BEIR dataset (DATASET=scifact by default)"
	@echo "  make bench           - Run the real retrieval benchmark on that dataset"
	@echo "  make bench-test      - Unit + smoke tests for the benchmark harness"
	@echo "  make bench-sweep     - Tune hybrid retrieval on the train split, report on test"
	@echo "  make clean           - Remove temporary build files, caches, and logs"

infra-up:
	docker compose -f infrastructure/docker/docker-compose.yml up -d

infra-down:
	docker compose -f infrastructure/docker/docker-compose.yml down

backend-setup:
	python3 -m venv backend/.venv && \
	source backend/.venv/bin/activate && \
	pip install --upgrade pip && \
	pip install -r backend/requirements.txt

backend-dev:
	source backend/.venv/bin/activate && \
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

backend-test:
	source backend/.venv/bin/activate && \
	cd backend && pytest tests/ -v

frontend-setup:
	cd frontend && npm install

frontend-dev:
	cd frontend && npm run dev

DATASET ?= scifact

bench-data:
	PYTHONPATH=backend:. backend/.venv/bin/python -m bench.datasets $(DATASET)

bench:
	PYTHONPATH=backend:. backend/.venv/bin/python -m bench.run_benchmark --dataset-dir bench/data/$(DATASET)

bench-sweep:
	PYTHONPATH=backend:. backend/.venv/bin/python -m bench.sweep --dataset-dir bench/data/$(DATASET)

bench-test:
	PYTHONPATH=backend:. backend/.venv/bin/python -m pytest bench/tests -q

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".next" -exec rm -rf {} +
	rm -rf backend/.venv
