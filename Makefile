# Roofing Permits – Data Pipeline
# Usage: make [target]

.PHONY: help install docker-build docker-up docker-down docker-logs marimo-edit marimo-run run

# Default target
help:
	@echo "Roofing Permits – Data Pipeline"
	@echo ""
	@echo "Targets:"
	@echo "  make install      Install dependencies (uv sync)"
	@echo "  make docker-build Build Airflow/Marimo images"
	@echo "  make docker-up    Start containers (Airflow, Marimo)"
	@echo "  make docker-down  Stop containers"
	@echo "  make docker-logs  Follow container logs"
	@echo "  make marimo-edit  Run Marimo in edit mode (uv run marimo edit marimo/app.py)"
	@echo "  make marimo-run   Run Marimo app (uv run marimo run marimo/app.py)"
	@echo "  make run          Install deps, build and start Docker (install + docker-build + docker-up)"
	@echo ""

# Install Python dependencies
install:
	uv sync

# Docker Compose – Airflow & Marimo
docker-build:
	docker compose build

docker-up:
	docker compose up -d

docker-down:
	docker compose down

docker-logs:
	docker compose logs -f

# Marimo notebook (requires: make install)
marimo-edit:
	uv run marimo edit marimo/app.py

marimo-run:
	uv run marimo run marimo/app.py --port 9090

# Full run: install, build images, start containers
run: install docker-build docker-up
	@echo ""
	@echo "Done. Airflow UI: http://localhost:8085  |  Marimo: http://localhost:9090"
	@echo "To run Marimo locally (edit mode): make marimo-edit"
