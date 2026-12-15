# LearnLoop

Mini plataforma EdTech (cursos, lecciones y progreso) con un módulo de chat sobre documentos (Gemini vía n8n). El plan completo, por fases, está en [docs/PLAN.md](docs/PLAN.md): léelo antes de empezar cualquier fase o tarea.

- Parte 1, plataforma base: fases A0 a A6 (FastAPI + PostgreSQL + Next.js).
- Parte 2, módulo de IA: fases B0 a B5 (route handlers de Next.js + n8n + Upstash + Gemini).

## Estructura

```
apps/web/              Next.js (App Router), TypeScript, Tailwind
apps/api/              FastAPI, SQLAlchemy 2, Alembic, Pydantic v2
packages/api-types/    tipos TypeScript generados desde OpenAPI (make types)
n8n/workflows/         flujos del módulo de IA exportados en JSON
e2e/                   pruebas Playwright
docs/PLAN.md           plan de implementación
```

## Reglas TDD

Cada tarea se hace en dos pasos separados: primero solo las pruebas (rojo), después solo la implementación (verde).

1. **Rojo.** Escribir las pruebas de la tarea y correrlas. Deben fallar por la razón correcta (la función no existe o devuelve otra cosa), nunca por un error de configuración.
2. **Revisión.** El usuario lee los casos antes de seguir. Ahí se decide el comportamiento.
3. **Commit de pruebas:** `test(<ámbito>): <qué cubre>`.
4. **Verde.** Implementar el mínimo para que pasen.
5. **Refactor** con las pruebas en verde y commit `feat(<ámbito>): ...`.

Reglas obligatorias:

- **Nunca modificar un archivo de pruebas en un paso de implementación** (`*.test.ts`, `*.test.tsx`, `apps/api/tests/**`, `e2e/**/*.spec.ts`). Si una prueba parece incorrecta, detenerse y explicar por qué.
- **Ninguna prueba llama servicios reales** (Gemini, Upstash, n8n): se usan MSW y `vi.mock`. La única excepción es `npm run test:n8n`, que se corre a mano.
- **Antes de dar una tarea por terminada**, correr lint, typecheck y la suite completa:
  - Web: `npm run lint && npm run typecheck && npm test`
  - API: `ruff check . && ruff format --check . && mypy . && pytest` (dentro de `apps/api`)
  - Ambas: `make test`
- **Plan mode al iniciar cada fase**: mostrar la lista de casos de prueba y esperar aprobación antes de escribirlos.

## Git

- Una rama por fase o tarea, creada desde `origin/main` (nunca desde `main` local), con solo los commits de esa fase. Ejemplo: `feat/a0-monorepo`.
- Nunca commitear directo en `main`.
- Si una fase depende de otra que aún no está fusionada, preguntar antes de apilar la rama.
- Antes de hacer push, revisar que `git log origin/main..HEAD` solo tenga commits de la fase.
- La actualización del README con el estado de la fase va en la misma rama de la fase.
- Nunca subir secretos: los valores reales van en `.env` (ignorado); `.env.example` solo lleva los nombres.

## Entorno

- Node 24.15 o superior (`.nvmrc`); lo exigen Vitest 5 y jsdom 31. npm workspaces: `@learnloop/web`, `@learnloop/e2e`.
- `apps/web` usa Next.js 16.5, con APIs distintas a versiones anteriores: leer [apps/web/AGENTS.md](apps/web/AGENTS.md) y la documentación en `node_modules/next/dist/docs/` antes de escribir código de Next.
- API con uv y Python 3.12: `cd apps/api && uv run <comando>`. Las pruebas necesitan PostgreSQL (`make db`).
- MSW 3: la opción para fallar ante peticiones sin handler es `onUnhandledFrame: "error"`.

## Convenciones

- Errores de la API con el formato común `{ code, message, details? }`; en el módulo de IA, `{ ok: false, code, message, retryAfter? }`.
- La interfaz y los mensajes al usuario van en español.
- Las pruebas de componentes buscan por rol y texto visible (Testing Library), y cada página o componente nuevo pasa `vitest-axe`.
