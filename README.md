# Vibe Coders : AI-Assisted Coding Challenge Assessment Platform

A complete platform for running coding assessments where candidates **work with an AI assistant**
(Azure OpenAI GPT-4o via LangChain, or a clearly-labelled mock). Candidates write prompts, generate and edit
code, run it against public and hidden tests in an **isolated Docker sandbox**, refine their prompts, and then
**debug a deterministic bug injected into their own code**. Every assessment gets a **transparent,
rule-based score out of 100** and full **token-usage analytics**. Administrators manage challenges,
candidates and results, rank candidates on a **leaderboard**, and export everything to **Excel**.
The interface ships with a **dark theme** by default and a one-click **light/dark toggle**.

| | |
|---|---|
| Frontend | React 18 + Vite 5, Monaco Editor, Recharts, React Router |
| Backend | Python 3.11+ / FastAPI, SQLAlchemy 2, Alembic, Pydantic 2 |
| AI | Azure OpenAI GPT-4o through LangChain (`langchain-openai`), plus mock mode |
| Database | PostgreSQL 16 |
| Code execution | Docker containers (no network, read-only, CPU/memory/PID limits, timeouts) |
| Excel | openpyxl |
| Auth | JWT + bcrypt password hashing + role-based access control |

---

## 1. Quick start (Windows + VS Code)

> New to this? Follow **[documentation/INSTALLATION_GUIDE.md](documentation/INSTALLATION_GUIDE.md)**.
> It explains every step, including installing the prerequisites.

Prerequisites: **Python 3.11 or 3.12**, **Node.js 20 LTS**, **Docker Desktop** (running), **Git** (optional), **VS Code**.

Open the project folder in VS Code, then open a terminal (**Terminal → New Terminal**, then choose **Command Prompt** from the `+` dropdown):

```bat
:: 1. Start PostgreSQL in Docker (first time downloads the image)
docker compose up -d

:: 2. Download the sandbox images used to run candidate code (one time)
scripts\pull_runner_images.bat

:: 3. Backend: create venv, install packages, create .env, migrate and seed the database
scripts\setup_backend.bat

:: 4. Start the backend (leave this terminal open)
scripts\start_backend.bat
```

Open a **second** terminal:

```bat
:: 5. Start the frontend (first run installs npm packages)
scripts\start_frontend.bat
```

Open **http://localhost:5173**. The API docs (Swagger) are at **http://localhost:8000/docs**.

### Demo logins

| Role | Email | Password |
|---|---|---|
| Administrator | `admin@promptforge.dev` | `Forge@Admin1` |
| Candidate with 3 fresh assessments | `candidate@promptforge.dev` | `Forge@2026` |
| Synthetic candidates (finished sessions) | `priya.raman@promptforge.dev`, `lucas.moreau@promptforge.dev`, `hana.kobayashi@promptforge.dev`, `omar.siddiqui@promptforge.dev`, `grace.okafor@promptforge.dev` | `Forge@2026` |

The login page has buttons that fill these in for you.

---

## 2. What is implemented

### Candidate workflow (end to end)
1. Open an assigned challenge and click **Start**. The server sets the deadline, and the timer is enforced server-side.
2. Read the problem (left panel), with its examples and public tests.
3. Send a prompt to the **Forge Assistant** AI panel (right). The generated code goes straight into the **Monaco editor**.
4. Edit the code freely and click **Run tests**. It runs in a Docker sandbox against **public + hidden** tests.
   Public tests show input, expected output, actual output and stderr. Hidden tests show **pass/fail only**.
5. Refine the prompt and regenerate. Every prompt, AI response and code revision is stored (see **History**).
6. When **all** tests pass, the **debugging stage** starts. A deterministic bug is injected into the candidate's own
   code, the AI is disabled, and earlier code revisions are hidden.
7. The candidate fixes the bug, writes an explanation and clicks **Submit fix**. This runs the hidden **debug tests**.
8. **Finish** shows the explained score breakdown.

### Administrator
Dashboard overview with charts · challenge management (statement, formats, constraints, examples, languages,
time limit, token budget, starter/reference/mock code, bug configuration, editable scoring rubric) ·
public / hidden / debug test-case management · **Validate reference solution** (runs it in the sandbox) ·
candidate management (create, activate/deactivate, assign challenges) · results with full per-session reports
(prompts, test runs incl. hidden details, injected bug, token charts, code revisions, audit trail) ·
token analytics · **leaderboard** (ranked by total or any score component, ties broken by token efficiency) · audit trail · **Download Excel** (5 sheets) · light/dark theme toggle.

### Seed data
* 3 challenges: **Second-Largest Unique Number** (minimum-scope demo), **Longest Consecutive Run**, **Merge Overlapping Intervals**.
  Each has Python and JavaScript reference solutions, public/hidden/debug tests and a known deterministic bug.
* **5 synthetic candidates** with different prompt histories, code, test outcomes, debugging outcomes and
  token use. Their scores (100, 81.5, 69.2, 66.5, 32.5) are **computed by the real scoring engine** from the
  seeded activity, not hardcoded. They are flagged "synthetic" everywhere, and their token counts are labelled as estimates.

---

## 3. AI modes: mock vs Azure

| `AI_MODE` | Behaviour |
|---|---|
| `auto` (default) | Uses Azure when `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY` and `AZURE_OPENAI_DEPLOYMENT` are set, otherwise mock |
| `mock` | Always mock |
| `azure` | Always Azure (errors if not configured) |

**Mock mode** needs no credentials. It is deterministic and clearly labelled: every response starts with
`[MOCK AI]`, the UI shows a purple **MOCK AI** badge, and token counts are flagged as **estimated** (~4 characters/token).
To make the refine-and-regenerate loop demonstrable, a prompt that doesn't mention edge cases gets a naive
solution that fails some tests, and a thorough prompt gets a correct one.

**Azure mode**: put your values in `.env` and restart the backend:
```ini
AZURE_OPENAI_ENDPOINT=https://<your-resource>.openai.azure.com/
AZURE_OPENAI_API_KEY=<key>
AZURE_OPENAI_API_VERSION=2024-08-01-preview
AZURE_OPENAI_DEPLOYMENT=<your GPT-4o deployment name>
```
Token counts then come from the **actual `usage_metadata`** returned by Azure, including cached prompt tokens,
and are labelled **actual (Azure)**. The key stays on the backend and is never sent to the browser.

---

## 4. Scoring (100 points, rule-based and explainable)

| Category | Points | Rule |
|---|---|---|
| **Prompt quality** | 40 | Best prompt of the session, scored on 4 criteria × 10: *problem understanding*, *input/output requirements*, *edge-case coverage*, *constraints & expected behaviour*. Each criterion has keyword groups ("aspects") in the challenge rubric. Points = 10 × aspects covered / aspects. |
| **Prompt improvement** | 10 | *Effective refinement (5)*: +2.5 if the prompt score improved over the first prompt, +2.5 if the test pass rate improved / reached 100% after refinement. (A single prompt that passes everything gets the full 5.) *Efficient refinement (5)*: 5 − 1 per near-duplicate prompt (word-overlap ≥ threshold) − 0.5 per prompt beyond the allowed count − 0.5 per repeated identical request. |
| **Test cases** | 30 | 30 × passed / total (public + hidden) on the first run where all tests passed, otherwise on the best run. |
| **Debugging** | 20 | *Bug identification (10)*: 5 if the fix changes the injected line, 5 if the written explanation describes the defect (keyword match). *Fix (10)*: 10 × debug tests passed / total on the latest debug submission. |

Every number is stored with a written explanation (`scores.breakdown`) and shown to the admin, and to the candidate after they finish.
Admins can edit rubric keywords and thresholds per challenge, and **Recalculate** any score.

## 5. Token optimisation engine

Per request the backend records: input / output / total / cached tokens, candidate, session, request number,
timestamp, budget, cumulative and remaining tokens, whether the count is **actual or estimated**, and what the
context optimiser did. Techniques used:

1. **Reused system instructions**: one constant system message plus the compact problem statement form an identical
   prefix on every request (Azure caches identical prefixes of 1024+ tokens automatically).
2. **No repeated unchanged context**: examples aren't resent, and previous AI code is never resent. Only the current
   editor code is sent, once, and only if *Include my current code* is ticked.
3. **Concise conversation summary**: older turns become one rule-based line each (no extra AI call).
4. **Only relevant history**: just the latest exchange is sent verbatim, without its code block.
5. **Relevant feedback only**: the latest *public* test failures are attached. Hidden test data never reaches the model.
6. **Avoided requests**: an identical prompt with identical code context is answered from the session cache with 0 tokens.
   Prompts under 10 characters are rejected.

Warnings at **70 %** (warning) and **90 %** (high consumption). At **100 %** further AI requests are blocked (HTTP 429).
A request is also blocked in advance if its estimated input would not fit in the remaining budget.
The candidate's **Tokens** dashboard shows budget, consumed, remaining, %, per-request chart, trend vs budget,
warnings and prompt-efficiency suggestions, refreshed live.

## 6. Security

* bcrypt password hashing · JWT (HS256) authentication · role-based access (`admin` / `candidate`), with candidates
  limited to their own sessions.
* Secrets only in `.env` on the backend. The Azure key is never exposed. `.env` is git-ignored.
* Candidate code is **never** run with `exec()`/`eval()` in the API process. Each test run uses a fresh container:
  `--network none`, `--read-only` root FS, 16 MB `/tmp` tmpfs, memory limit with no swap, CPU limit, PID limit,
  `--cap-drop ALL`, `no-new-privileges`, user `nobody`, per-test timeout plus an overall timeout. Code and test
  *inputs* are streamed in through stdin. Nothing is mounted from the host, and expected outputs never enter the container.
* Hidden-test inputs/outputs and injected-bug details are only returned by admin endpoints (covered by tests).
* Every significant action is written to `assessment_audit_logs`.

`EXECUTION_MODE=local` is an **unsafe development fallback** for machines without Docker. It runs code in a
separate process with a timeout but **no isolation**, and the UI labels these results. Don't use it with real candidates.

## 7. Project structure

```
AI-Coding-Assessment/
├── backend/                 FastAPI app
│   ├── app/
│   │   ├── main.py          app + CORS + routers
│   │   ├── config.py        settings from .env
│   │   ├── models.py        SQLAlchemy models (11 tables)
│   │   ├── security.py      bcrypt, JWT, RBAC
│   │   ├── routers/         auth.py, candidate.py, admin.py
│   │   ├── services/        ai_service, context_optimizer, token_service, executor,
│   │   │                    test_evaluator, bug_injector, scoring, assessment_service, excel_export
│   │   └── seed/            challenges_data.py, seed.py (demo + 5 synthetic candidates)
│   ├── alembic/             migrations (0001_initial_schema.py)
│   ├── tests/               pytest suite (unit + API integration + Docker sandbox)
│   └── requirements.txt
├── frontend/                React + Vite app (src/pages/admin incl. Leaderboard, src/pages/candidate, src/components, ThemeContext)
├── database/                create_database.sql, schema.sql
├── docker/                  backend/frontend Dockerfiles, nginx.conf, optional runner images
├── scripts/                 Windows .bat helpers (setup, start, reset)
├── reports/                 exported Excel scorecards are also saved here
├── documentation/           installation, demo, architecture, API, testing, troubleshooting
├── docker-compose.yml       PostgreSQL (default) / full stack (--profile full)
├── .env.example
└── README.md
```

## 8. Tests

```bat
cd backend
.venv\Scripts\activate
pytest
```
50 tests: scoring, token accounting, bug injection, executor, AI service (Azure path with a stubbed model),
and API integration (auth, RBAC, the full workflow, hidden-test protection, budget blocking, admin CRUD, Excel).
The Docker isolation test runs when Docker is available. Frontend: `cd frontend` then `npm test` (8 tests).
See [documentation/TESTING.md](documentation/TESTING.md).

## 9. More documentation

* [INSTALLATION_GUIDE.md](documentation/INSTALLATION_GUIDE.md): beginner step-by-step setup
* [DEMO_GUIDE.md](documentation/DEMO_GUIDE.md): a walkthrough of every major feature
* [ARCHITECTURE.md](documentation/ARCHITECTURE.md): design, data model, workflow internals
* [API_REFERENCE.md](documentation/API_REFERENCE.md): all REST endpoints
* [TESTING.md](documentation/TESTING.md)
* [TROUBLESHOOTING.md](documentation/TROUBLESHOOTING.md)
