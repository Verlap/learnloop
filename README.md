# LearnLoop

Mini plataforma EdTech de cursos cortos, con lecciones y progreso, y un tutor que responde preguntas sobre los documentos que sube el estudiante. Se construye con TDD: en cada fase las pruebas se escriben primero y el código después.

El plan completo, por fases, está en [docs/PLAN.md](docs/PLAN.md).

## Estado

| Fase | Contenido | Estado |
| --- | --- | --- |
| A0 | Monorepo, Docker y entorno de pruebas | Completada |
| A1 a A6 | Plataforma base: cursos, autenticación, progreso, frontend, panel docente, despliegue | Pendiente |
| B0 a B5 | Módulo de chat con documentos (n8n, Upstash, Gemini) | Pendiente |

**Fase A0:** el esqueleto corre con un solo comando. La API expone `GET /health` (estado de la API y de PostgreSQL) y no arranca si falta su configuración. La web muestra la página de inicio. La CI corre lint, typecheck y pruebas de ambos lados en cada PR, y `main` solo acepta PRs con la CI en verde.

## Stack

| Parte | Tecnología |
| --- | --- |
| Web | Next.js 16 (App Router), TypeScript, Tailwind CSS 4 |
| API | FastAPI, SQLAlchemy 2 (async), Alembic, Pydantic v2, PostgreSQL 17 |
| Pruebas | pytest, Vitest, Testing Library, MSW, vitest-axe, Playwright, Storybook |
| Calidad | ruff, mypy (strict), ESLint, Prettier |

## Requisitos

- Docker con Docker Compose
- Node 24.15 o superior (`nvm use` toma la versión de `.nvmrc`)
- [uv](https://docs.astral.sh/uv/) para la API

## Cómo levantarlo

```bash
npm install
make dev
```

| Servicio | URL |
| --- | --- |
| Web | http://localhost:3000 |
| API | http://localhost:8000 (documentación en `/docs`) |
| PostgreSQL | `localhost:5433` (usuario y clave `learnloop`) |

La API y la web se recargan solas al editar el código. Si el puerto 5433 está ocupado, define otro con `POSTGRES_PORT` en `.env` (ver `.env.example`).

## Pruebas

```bash
make test        # pytest (API) y Vitest (web); levanta PostgreSQL si hace falta
make lint        # ruff, ESLint y Prettier
make typecheck   # mypy y TypeScript
make e2e         # Playwright; necesita el stack arriba (make dev)
```

La primera vez que corras los E2E, instala el navegador con `npm run install-browsers -w @learnloop/e2e`.

Las pruebas de la API corren contra la base `learnloop_test` de PostgreSQL, y cada prueba se revierte al terminar. Las de la web no hacen peticiones reales: MSW falla ante cualquier petición sin simular.

## Estructura

```
apps/web/          Next.js
apps/api/          FastAPI
e2e/               pruebas Playwright
docker/            inicialización de PostgreSQL
docs/PLAN.md       plan de implementación
```
