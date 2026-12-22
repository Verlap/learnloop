# Technical decisions

Decisions that the plan left open.

## Environment and tooling

- **Development:** locally in WSL2 Ubuntu with Docker Engine (no Docker Desktop), so `make` and `docker compose` behave as in CI.
- **Runtimes:** Python 3.13, Node 26 (`.nvmrc`), PostgreSQL 18.
- **Packages:** uv for the API, Bun for the web.
- **Web tests:** Vitest, Testing Library and axe-core. Vitest cannot render async Server Components, so pages read translations synchronously and the locale comes from `next/root-params`.
- **Lint and types:** Ruff and mypy (strict) for the API; ESLint (Next.js and jsx-a11y rules) and tsc for the web.
- **Repository:** a single monorepo with `apps/api`, `apps/web` and `docs/`.
- **Git:** one branch and one pull request per phase. The failing tests are committed before the implementation.

## API

- `GET /health` answers `200 { status: "ok" }`, or `503` with the error code `DATABASE_UNAVAILABLE` when the database does not respond. This code is not in the plan's error table.
- The API types the web uses are generated from `openapi.json` (`make openapi`); CI fails when they are stale.

- Migrations use Alembic (`apps/api/migrations`) and run when the API container starts.
- `INVALID_INPUT` names the invalid fields in `message`, never their values.
- API tests use their own database (`learnloop_test`), created on the first run, because they empty the tables.

## Language

- The UI is bilingual (Spanish and English) with next-intl. Routes carry a locale prefix and are translated: `/es/materiales/{id}` and `/en/materials/{id}`, `/es/registro` and `/en/register`, `/es/ingresar` and `/en/login`, `/es/repasar` and `/en/review`.
- Code, identifiers and commit messages are in English.
- Generated content is always in the material's language, whatever the UI language.

## Dates and time

- Every timestamp is stored as `timestamptz` in UTC and sent as ISO 8601. Nothing is rounded to midnight.
- A flashcard is due when `due_at <= now`, where `due_at` is the review time plus the box interval (1, 3, 7, 14 or 30 days).
- The generation limit is 10 generations in a rolling 24-hour window. `retryAfter` says when the oldest generation in the window leaves it.
- Tests use an injectable clock.

## Accounts

- The session is a 7-day JWT in an `HttpOnly`, `Secure`, `SameSite=Lax` cookie. It is reissued on use when less than 3 days remain. There is no refresh token table, so logging out deletes the cookie but does not revoke the token.
- Registering also logs the person in.
- Emails are stored in lowercase, so `Ana@x.com` and `ana@x.com` are the same account. Passwords have 10 to 128 characters and names up to 100.
- A failed login answers `401 UNAUTHORIZED` with the same body whether or not the email exists, and takes the same time.
- The login limit (5 failures per email in a rolling minute) lives in memory: it assumes a single API process and resets when it restarts. A blocked email is refused even with the right password, and a successful login clears its failures.
- Private pages check `GET /auth/me` in the browser and send people without a session to `/ingresar?next=…`. Only paths of this site are accepted as `next`. This guides people; the data is protected by the API.
- Out of scope for the first version: deleting an account, password reset and email verification.

## Forms

- With Cache Components, Next.js hides the previous page instead of unmounting it, so its state survives. Forms are emptied when they are sent, and the account forms also when the person leaves the page.

## Materials

- Files are read with pypdf and python-docx. The type comes from the extension, and the content has to match it.
- Scanned PDFs are not read (no OCR): they answer `NO_TEXT`. Recognizing text would add usage and could put content in the study material that the document does not have.
- A TXT can be UTF-8, UTF-16 with a byte order mark, or Windows-1252.
- The title of a file is its name without the extension. Pasted text needs a title of up to 200 characters.
- `chars` counts the characters stored in the sections, and the 100,000 limit applies to that count. Text after the limit is not read.
- A DOCX that expands to more than 50 MB answers `INVALID_FILE`, judging by the sizes its ZIP index declares. A DOCX with a password answers `NO_TEXT`, like a PDF.
- Bodies over 4 MB (plus 64 KB for the form around the file) are cut while they arrive, on every endpoint.
- `GET /materials/{id}` will include the generations from Phase 3 on.

## Generation

- For quizzes the user chooses the question types (multiple choice, true or false, open). All three are selected by default, and the requested count is split among the selected types.
- Regenerating creates a new generation and keeps the previous one, with its attempts and flashcard progress.

## Sections

- **PDF:** one section per page, keeping the page number. Pages without text give no section.
- **DOCX:** split at heading styles; a section longer than about 3000 characters is split again at paragraph boundaries. Table rows are read as `a | b`.
- **TXT and pasted text:** paragraphs grouped into sections of about 3000 characters, never splitting a paragraph. Paragraphs are separated by blank lines; in a text without any, each line is a paragraph.
