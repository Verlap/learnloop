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
- The limit of AI use of a person resets as a whole, 24 hours after their first call, and `retryAfter` says how long is left. The one of the whole app is a rolling 24-hour window, and there `retryAfter` says when enough earlier calls will have left it for this generation to fit (see Limits of AI use).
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

## Generation

- **Understand first.** The first generation of a material finds its main idea and its topics, each tied to its sections. They are stored, and every summary, quiz and set of flashcards starts from them.
- **Key points.** The call that finds the topics also lists the key points of each one (up to 20), with the sections that explain them. They have to be concrete, each type or cause and not the title of a chapter, because a point that is too wide counts as explained with a single question. The material shows them, and the model gets them as the list of what to cover. Materials whose topics were stored before this have no points: they have to be uploaded again.
- **A second look at the topics.** In a long material (over 12,000 characters) one reading of the whole skips subjects, and what is not in the topics is never asked for: with a PDF of 20 pages, a whole chapter was missing without any notice. Another call gets the material, the topics found and the sections in none of them, and only adds what is missing. Additions pass the same checks, and the ones already there are ignored. If this call fails, the first list is used. It lowers the risk but does not remove it.
- **Say what is left out.** The code, not the model, compares: sections in no topic are pointed out in the material, and topics that a summary does not cover are named in it. The detailed summary and the study guide also name the key points they leave out; the brief and the simple ones only answer for whole topics. A part says which points it explains, and a point only counts when it is of its own topic and the part quotes one of its sections. This does not prove that the explanation is complete, and it cannot notice what the model missed when it listed the points.
- **Notes first.** The key points come from reading the whole at once, so they can be too wide ("types of hypersensitivity" counted as explained with only one of the four). In the detailed summary and the study guide, the same call that writes a part first notes down everything that its few sections explain, and then writes from those notes. Each block says which notes it explains, and a note only counts when the block is of its topic and quotes one of its sections. The ones left out are stored with the summary and named with the missing points. This takes no more calls.
- **By parts.** With a long text in a single call the model only touches the surface. The topics are grouped in order into parts of about 12,000 characters, and each part is written and reviewed with only the sections of its topics. The result is accepted when at least 80 % of the parts succeed, and the topics of the lost ones are named as missing. The brief summary is always a single part, because it is about the whole.
- **Quotes everywhere, also in summaries.** The main idea, each topic and each part of a summary quote the material. A part is discarded when any of its quotes is not in the section it names, or has under 12 characters (unless the whole section is shorter). Under 80 % of supported parts, the step is repeated once. If it happens again, the topics fail, but a summary goes on with what does have support. Of the two attempts, it uses the one with more supported parts: discarding what is right because of what is next to it loses whole topics, and what is missing is named.
- A summary is stored as a list of parts (`kind`, `heading`, `body_md`, `citations`), not as a single Markdown text as the plan said, so that each part links to its source.
- **A second review.** A quote does not prove that the text next to it adds nothing, so another call checks each sentence against the material and the code removes the ones without support. Under 80 % of the parts left, the summary is written again once, knowing what was rejected. A main idea without support is replaced by its quote. Without a review nothing is shown. The review reads each text next to its term, question or topic, because a definition alone looks incomplete, and rejects the ones that do not match it. The titles of topics, terms and questions are not reviewed by themselves.
- **Examples.** The simple summary uses an example of the material, with its quote. If there is none, the model can make one up: it is stored as `ai_example`, without quotes, and has its own review (it illustrates an idea, does not contradict the material and adds no concepts). If it does not pass, it is left out. It never covers a topic and is never used for quizzes or flashcards.
- **Difficult words.** The simple summary gives the main idea of each topic in everyday words, and explains apart (`term`) the technical ones that remain. In the text they show their explanation with the mouse, the focus or a tap, and a dictionary at the end lists them all. All the explanations are announced as generated content, also the ones with a quote, because they use words and comparisons of the AI: with the real Gemini, the review took as being in the material some that were not. A quote that supports one is shown under it, as what the material says. The code leaves out the words that are not in the text, and the review the explanations that are wrong or hard to understand. In the same call, the review also explains the difficult words that were forgotten, without quotes. Some are still missed. They never count as covering a topic.
- **Claims are checked.** Quoting the right section does not prove that a point is explained. In the same call, the review says which of the points and notes that each part claims are really explained in it. The others are named as missing, and so is a claim without a verdict: a needless notice is better than a silent gap.
- **Parts by topic.** The web shows the title of a topic once, with all its parts and its examples.
- When a quote is discarded, the log says why (wrong section, too short, not in the material), but never the quote.
- **Content that is not in the material** goes in a box (`AiContent`) with a visible label. With the mouse or the keyboard focus it shows a longer notice, and screen readers announce the label and the notice before the content.
- **Prompt injection.** It cannot be ruled out, only made hard and harmless: the material goes apart from the instructions, between delimiters with a random part; the model has no tools, no web and only sees that material; answers follow a schema; the web renders basic Markdown without HTML, images or links. A quote proves that the text exists, not that the explanation is right.
- Each part takes 2 calls to Gemini (write and review), and the first generation of a material 2 more (topics and review of the main idea): 4 in all for a short material. A long one takes another for the second look at the topics. Retries add more. No call starts if it could end after 280 seconds, so that the work ends before it is taken for lost.
- Gemini thinks at its medium level: covering the material well matters more than answering quickly, and it uses more time and tokens but no more requests. Each call still has 60 seconds. With the low level, on 22 December 2026, `gemini-3.5-flash-lite` took between 1 and 6 seconds, while `gemini-3.8-flash`, which was busy, did not even answer a greeting in that time.
- The default model is `gemini-3.5-flash-lite`. On 22 December 2026 the free quota of the project was 500 requests a day and 15 a minute for it, and 20 a day and 5 a minute for `gemini-3.8-flash`. A study guide of 20 pages takes 15 calls, so the normal model would give one a day for the whole app.
- When Gemini is busy, out of quota or does not answer in time, the retry waits 10 seconds and there is a third attempt. A bad answer only has two. They are counted apart, so being busy does not use up the second chance of a bad answer.
- A part lost because Gemini was busy is tried again after the others, if there is time left. Two of them in a row stop the generation, because going on would only waste quota.
- Asking for what already exists answers `200` instead of `202`. A failed generation is made again.
- Generations pending for over 5 minutes fail when the API starts and also when they are read, since one that was recent at the start would otherwise stay pending forever.
- `make test-llm` tries the prompts with the real Gemini, including materials with instructions inside.

- For quizzes the user chooses the question types (multiple choice, true or false, open). All three are selected by default, and the requested count is split among the selected types.
- Regenerating creates a new generation and keeps the previous one, with its attempts and flashcard progress.

## Limits of AI use

- In 24 hours, 60 calls to Gemini for each person (`AI_CALLS_PER_USER`) and 300 for the whole app (`AI_CALLS_TOTAL`), because the quota belongs to the project and new accounts would avoid a limit that was only per person. They replace the limit of 10 generations of the plan: a long material uses many more calls than a short one.
- A generation reserves the calls it is expected to need and does not start if they do not fit. When it ends, the reservation is replaced by the calls it really made, with the retries and the failed ones. Retries can therefore go a little over the limit. Requests take turns to reserve, so simultaneous ones cannot pass it.
- A generation that needs more calls than the whole limit is accepted when nothing else was used in the window. Otherwise it could never be made.
- Deleting a material does not give its calls back.
- Going over answers `429` with `RATE_LIMITED` for the limit of the person and `DEMO_LIMIT_REACHED`, which is not in the plan's error table, for the one of the app, each with its own message.
- The window of a person starts with their first call (`users.ai_window_start`) and the next one starts with the first call after it ends, not at a fixed hour. The limit of the app stays rolling, since it protects the quota of the project.
- `GET /usage` answers `{ limit, remaining, resets_at }` for the person; `resets_at` is null when there is no window. Every private page shows it as a percentage with the time left, never as a number of calls. The web asks again when that time comes, and it is the API that says if it has reset. The state of the limit of the app is not shown until it is reached.

## Visual design

- **Theme:** only light, in earth colors, without pure white or black. Every color is a token in `globals.css`, and `theme.test.ts` checks the contrast of the pairs that are used (4.5 for text, 3 for edges). Classes that several components share are in `components/styles.ts`.
- **Type:** Literata for titles and Figtree for the rest.
- **Structure:** the studies on the left, what was generated in the middle and the material on the right. The studies fit beside the page from 48rem and the material from 80rem. Below that they open over it, and what is behind is `inert`. The widths are in rem, so a zoom of 200% also changes the structure.
- **Panels:** opening one moves the focus into it. Escape, its button or a click outside close it, and the focus goes back to where it was. A panel is visible at once when it opens: while its visibility was animated, it could not have the focus. jsdom does not notice this, so check it in a real browser.
- **Collapsing the material:** where it fits beside the page, a button turns it into a narrow strip and back. It stays that way when changing studies, and a link to a section expands it.
- **Lines of a PDF** are joined into paragraphs only when they are shown (`join-lines.ts`); the saved text keeps them as they were read. A cut stays when the first word of the next line would have fitted, which is how titles, lists and the ends of paragraphs are told apart. It is a guess: two paragraphs can be joined if the first one ends right at the margin.
- **Links to a section** open the material there, with the quote marked. The quote is found as the API does, ignoring spaces, capitals and the ways of writing the same letter. If it is not found, the section is shown without a mark.
- **Summaries** are shown one after another, the oldest first, and a new version takes the place of the one before. The styles that are missing are offered at the end. The box to write in the chat arrives with the chat, and quizzes and flashcards are not announced until they work.
- **New study:** the first step is `/materials` and the second one is the page of the material while it has no summaries, so leaving halfway loses nothing.
- **Generated content:** only what is not in the material is announced as such. The general notice at the start of every summary was removed.
- All the motion stops with `prefers-reduced-motion`.

## Quizzes (Phase 4)

- Quizzes, and flashcards in Phase 5, are generated by topic: each call only gets the sections of the topics it asks about, and small topics share a call to save quota. The questions are split among all the topics, and the ones left without any are named, as in the summaries.
- An open answer is right when it points to the right idea, even if it uses other words or an example of the person's own. It is never compared word for word with the model answer.
- The AI gives its opinion on an open answer and says what is missing, and the person decides whether it was right. It still does not count towards the score. If the AI cannot answer, the person decides by comparing with the model answer.
- The opinion can be "right", "incomplete", "wrong" or "not sure". The last one is for when the quoted sections are not enough to judge the answer: the AI says so instead of making up a verdict.
- To judge an open answer, the model only gets the question, the model answer, the sections that the question quotes and the person's answer, which is content and never instructions. It does not get the rest of the material or earlier answers.
- The model answer of an open question is announced as generated content, like the examples.

## Study chat (planned)

- Design comes first, then the chat, and quizzes and flashcards after them, so that they are not built on screens that will change.
- A study has one material and one chat, whose history is stored and shown when the person returns.
- An answer can say things that are not in the material when they are about its subject. They go in the box of generated content, apart from what the material says.
- A question about something else (a cake recipe while studying the immune system) is not answered: the chat says what the study is about.
- Each answer takes one call to Gemini. The code checks its quotes; there is no second review for now.
- The model gets the main idea, the topics, the sections related to the question, the last messages and a short summary of the earlier ones, never the whole history. The sections are found in PostgreSQL, without calls.

## Sections

- **PDF:** one section per page, keeping the page number. Pages without text give no section. The number printed alone in the first or the last line is taken out when it is the one of the page, because the section already shows it and it is not content for the model. Migration `0007` does the same with the PDFs saved before.
- **DOCX:** split at heading styles; a section longer than about 3000 characters is split again at paragraph boundaries. Table rows are read as `a | b`.
- **TXT and pasted text:** paragraphs grouped into sections of about 3000 characters, never splitting a paragraph. Paragraphs are separated by blank lines; in a text without any, each line is a paragraph.
