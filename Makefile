.PHONY: dev down db test test-api test-web lint typecheck format e2e types

## Levanta postgres, api y web con recarga en caliente
dev:
	docker compose up --build

down:
	docker compose down

## Solo PostgreSQL (lo necesitan las pruebas de la API)
db:
	docker compose up -d --wait postgres

test: test-api test-web

test-api: db
	cd apps/api && uv run pytest

test-web:
	npm test -w @learnloop/web

lint:
	cd apps/api && uv run ruff check . && uv run ruff format --check .
	npm run lint -w @learnloop/web
	npm run format:check -w @learnloop/web

typecheck:
	cd apps/api && uv run mypy .
	npm run typecheck --workspaces --if-present

format:
	cd apps/api && uv run ruff check --fix . && uv run ruff format .
	npm run format -w @learnloop/web

## Recorridos Playwright; requiere el stack arriba (make dev)
e2e:
	npm test -w @learnloop/e2e

## Regenera packages/api-types desde el esquema OpenAPI de la API
types:
	cd apps/api && uv run python -m scripts.export_openapi
	npm run generate -w @learnloop/api-types
