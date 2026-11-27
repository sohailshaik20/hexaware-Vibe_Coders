# Testing

## Backend (pytest), 50 tests

```bat
cd backend
.venv\Scripts\activate.bat
pytest
```
The tests use a throw-away **SQLite** database, **MOCK AI** and the local executor for API tests, so they need
neither PostgreSQL nor Azure. Tests marked `docker` exercise the real sandbox and are **skipped automatically** if
Docker isn't running.

| File | Covers |
|---|---|
| `test_scoring.py` | prompt-quality keyword scoring, partial credit, refinement & duplicate penalties, test and debug points, perfect session = 100, rubric keyword format |
| `test_tokens.py` | token estimation, 70/90/100 % thresholds, budget blocking, summaries (actual vs estimated, cache hits) |
| `test_bug_injection.py` | deterministic mutations, operator order/seed, Python AST + JavaScript operators, changed-line detection, explanation matching |
| `test_executor.py` | runner protocol parsing, output normalisation, local executor (output, timeout), hidden-test redaction, **Docker isolation** (no network, read-only FS, timeout kill) |
| `test_ai_service.py` | mock labelling/estimates, naive vs reference behaviour, **Azure path with a stubbed LangChain model** (actual usage + cached tokens recorded), auto mode switching |
| `test_api.py` | login, RBAC, 5 synthetic candidates scored by the engine, **full candidate workflow** (start → generate → fail → refine → cache hit → pass → bug injected → AI blocked → fix → finish → score), hidden data never leaked, budget exhaustion → 429, challenge/test-case/candidate CRUD, validation, analytics, Excel workbook structure, password hashing |

Run one file: `pytest tests/test_scoring.py -v`

## Frontend (Vitest + Testing Library), 8 tests

```bat
cd frontend
npm test
```
Covers the token meter states, the score breakdown rendering, badges and formatting, and the login page (demo fill, API call, error display).

## Manual end-to-end check
Follow DEMO_GUIDE.md Part B. With Docker running, the "Validate reference solution" button on each challenge is a quick sandbox health check (all tests should pass).
