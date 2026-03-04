.PHONY: setup run test demo lint clean

# Setup the development environment
setup:
	uv venv
	uv pip install -e ".[dev]"
	cp -n .env.example .env || true
	@echo "✓ Setup complete. Edit .env with your API keys or use MOCK_MODE=true"

# Run all services locally (requires Docker for PostgreSQL)
run:
	docker compose up -d postgres
	@sleep 3
	MOCK_MODE=true python -m servers.calendar_server & \
	MOCK_MODE=true python -m servers.email_server & \
	MOCK_MODE=true python -m servers.slack_server & \
	MOCK_MODE=true python -m servers.database_server & \
	sleep 2 && uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload

# Run everything with Docker Compose
run-docker:
	docker compose up --build

# Run tests
test:
	pytest -v --cov=servers --cov=orchestrator --cov=api --cov-report=term-missing

# Run evaluation benchmark
eval:
	python scripts/eval.py

# Run demo workflows
demo:
	MOCK_MODE=true python scripts/demo.py

# Lint and format
lint:
	ruff check .
	ruff format --check .

# Format code
format:
	ruff check --fix .
	ruff format .

# Clean up
clean:
	docker compose down -v
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache .ruff_cache
