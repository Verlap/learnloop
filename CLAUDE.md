# LearnLoop

Study platform: people upload their own material (PDF, DOCX, TXT or pasted text) and get summaries, quizzes and flashcards generated with Gemini.

- `docs/PLAN.md`: the product plan and its phases. **Private: it is gitignored and must never be committed.** If it is missing, ask for it.
- `docs/DECISIONS.md`: decisions the plan left open. Read it before choosing a library, a behaviour or a format.
- `apps/api`: FastAPI, SQLAlchemy 2, Pydantic v2, managed with uv.
- `apps/web`: Next.js 16 (App Router, Cache Components), next-intl, Tailwind, managed with Bun. Read `apps/web/AGENTS.md`: this Next.js version differs from older docs; check `apps/web/node_modules/next/dist/docs/` before writing web code.

## Work cycle (every task)

1. Write the tests.
2. Run them and see them fail **for the right reason** (missing behaviour, not an import or config error).
3. Review the tests.
4. Implement the minimum to make them pass.
5. Refactor with the tests green.

One branch and one pull request per phase (`phase-N`). Commit the failing tests before the implementation, so the history shows the cycle.

## Rules

- **Never modify a test to make it pass while implementing.** If a test looks wrong, stop and explain why.
- **Automated tests never call Gemini.** Use the fake client with stored responses.
- Errors always use the body `{ code, message, retryAfter? }` (`app/errors.py`).
- Timestamps are `timestamptz` in UTC and ISO 8601 in the API; use an injectable clock in tests.
- UI text lives in `apps/web/messages/{es,en}.json`; never hardcode it in components.
- Code, identifiers and commit messages in English.

## Commands

Run from the repo root (inside WSL Ubuntu, where Docker runs):

| Command | What it does |
| --- | --- |
| `make install` | Install API and web dependencies |
| `make up` | PostgreSQL, API on :8000 and web on :3000 with Docker |
| `make migrate` | Apply the migrations to `DATABASE_URL`; `make up` already does it |
| `make test` | Start the database and run every test |
| `make test-llm` | Try the prompts with the real Gemini. It uses quota: only the user runs it |
| `make lint` / `make typecheck` | Ruff + ESLint / mypy strict + tsc |
| `make openapi` | Regenerate `apps/api/openapi.json` and `apps/web/src/lib/api/schema.ts`; run it after changing an endpoint and commit both |
| `make check` | Everything CI runs |

The API starts with `uvicorn app.main:create_app --factory` and refuses to start without `DATABASE_URL`, `JWT_SECRET` and `GEMINI_API_KEY`.
