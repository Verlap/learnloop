# LearnLoop

LearnLoop turns your own study material (PDF, DOCX, TXT or pasted text) into summaries, quizzes and flashcards, and schedules what to review.

Status: early development.

## Stack

- **Web:** Next.js, TypeScript, Tailwind, TanStack Query, next-intl (es/en), Bun
- **API:** FastAPI, SQLAlchemy 2, Alembic, Pydantic v2, uv
- **Database:** PostgreSQL
- **AI:** Gemini with structured output

Technical decisions are in [docs/DECISIONS.md](docs/DECISIONS.md).

## Running it

You need Docker with Compose, [uv](https://docs.astral.sh/uv/), [Bun](https://bun.sh) and Node 26, on Linux, macOS or WSL2.

```sh
cp .env.example .env   # fill in JWT_SECRET and GEMINI_API_KEY
make up                # PostgreSQL, API on http://localhost:8000, web on http://localhost:3000
```

```sh
make install           # install API and web dependencies
make test              # start the database and run every test
make check             # lint, types, tests and the OpenAPI types check, as in CI
make help              # every command
```
