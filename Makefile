API := apps/api
WEB := apps/web

.DEFAULT_GOAL := help
.PHONY: help install up down db migrate test test-api test-web test-llm lint typecheck openapi check-openapi check

help: ## List the commands
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  %-14s %s\n", $$1, $$2}'

install: ## Install API and web dependencies
	cd $(API) && uv sync --locked
	cd $(WEB) && bun install --frozen-lockfile

up: ## Start PostgreSQL, API (:8000) and web (:3000) with Docker
	docker compose up --build

down: ## Stop the containers
	docker compose down

db: ## Start only PostgreSQL and wait until it is ready
	docker compose up -d --wait db

migrate: ## Apply the migrations to DATABASE_URL (Docker does it on start)
	cd $(API) && uv run alembic upgrade head

test: db test-api test-web ## Run every test

test-api: ## Run the API tests (needs the database)
	cd $(API) && uv run pytest

test-web: ## Run the web tests
	cd $(WEB) && bun run test

test-llm: ## Try the prompts with the real Gemini, by hand (uses quota; needs .env)
	cd $(API) && uv run --env-file ../../.env python -m scripts.try_llm "$(SAMPLE)" $(STYLE)

lint: ## Lint and check formatting
	cd $(API) && uv run ruff check . && uv run ruff format --check .
	cd $(WEB) && bun run lint

typecheck: ## Check types
	cd $(API) && uv run mypy app tests scripts
	cd $(WEB) && bun run typecheck

openapi: ## Regenerate openapi.json and the web's API types
	cd $(API) && uv run python -m app.openapi > openapi.json
	cd $(WEB) && bun run openapi

check-openapi: openapi ## Fail if the generated API types are out of date
	@git diff --exit-code -- $(API)/openapi.json $(WEB)/src/lib/api/schema.ts \
		|| (echo "API types are out of date: run 'make openapi' and commit the result." && exit 1)

check: lint typecheck test check-openapi ## Everything CI runs
