.PHONY: up down keys seed fixtures test preflight lint clean install-api

PYTHON ?= python3
VENV ?= .venv

install-api:
	test -d $(VENV) || $(PYTHON) -m venv $(VENV)
	$(VENV)/bin/pip install --upgrade pip
	$(VENV)/bin/pip install -r services/api/requirements.txt

up:
	docker compose up -d

down:
	docker compose down

keys:
	@if [ -d "$(VENV)" ]; then \
		$(VENV)/bin/python scripts/gen_keys.py; \
	else \
		$(PYTHON) scripts/gen_keys.py; \
	fi

seed:
	@if [ -d "$(VENV)" ]; then \
		$(VENV)/bin/python scripts/seed.py; \
	else \
		$(PYTHON) scripts/seed.py; \
	fi

fixtures:
	@if [ -d "$(VENV)" ]; then \
		$(VENV)/bin/python scripts/make_fixtures.py; \
	else \
		$(PYTHON) scripts/make_fixtures.py; \
	fi

test:
	@if [ -d "$(VENV)" ]; then \
		$(VENV)/bin/pytest -v services/api/tests; \
	else \
		$(PYTHON) -m pytest -v services/api/tests; \
	fi

preflight:
	@echo "=== Running NyayaGraph Preflight Checks ==="
	@test -f .env || (echo "Missing .env file. Copying from .env.example" && cp .env.example .env)
	@test -f data/statute_map.json || (echo "Error: Missing data/statute_map.json" && exit 1)
	@echo "Checking test vectors and crypto integrity..."
	@if [ -d "$(VENV)" ]; then \
		$(VENV)/bin/pytest -v services/api/tests/unit/test_crypto_vectors.py; \
	else \
		$(PYTHON) -m pytest -v services/api/tests/unit/test_crypto_vectors.py; \
	fi
	@echo "=== Preflight checks completed successfully ==="

lint:
	@if [ -d "$(VENV)" ]; then \
		$(VENV)/bin/ruff check services/api; \
	else \
		ruff check services/api 2>/dev/null || echo "ruff not installed"; \
	fi

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	rm -rf .pytest_cache
