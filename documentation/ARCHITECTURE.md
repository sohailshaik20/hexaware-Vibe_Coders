# Architecture

```
 Browser (React + Vite, Monaco, Recharts)
      │  REST/JSON + JWT   (Vite dev proxy /api → :8000, or nginx in full-Docker mode)
      ▼
 FastAPI  ── routers/ auth · candidate · admin
      │
      ├── services/assessment_service   workflow + stage machine
      │     ├── context_optimizer       minimal context per AI request
      │     ├── ai_service              Azure OpenAI GPT-4o (LangChain) | MOCK
      │     ├── token_service           budget checks, warnings, summaries
      │     ├── test_evaluator          visibility-aware results
      │     │     └── executor          DockerExecutor | LocalSubprocessExecutor (dev)
      │     ├── bug_injector            deterministic AST / pattern mutations
      │     └── scoring                 rule-based 100-point engine
      ├── services/excel_export         openpyxl workbook
      └── SQLAlchemy 2 ──► PostgreSQL 16 (Alembic migrations)

 DockerExecutor ──docker run (no network, read-only, limits)──► python:3.11-slim / node:20-slim
```

## Session state machine

```
assigned ──start──► in_progress ──all public+hidden tests pass──► debugging ──finish──► completed
                         │                                            │
                         └──────────── deadline passed ───────────────┴──► expired (auto-scored)
```
* The deadline is enforced server-side on every request (`refresh_expiry`).
* `in_progress`: AI requests allowed (within budget), tests runs are scored.
* `debugging`: AI disabled. "Run" is a practice run on public tests only. "Submit fix" runs the debug tests and is scored.
  Code from the coding stage is hidden in history responses.

## Data model (11 tables)

| Table | Key columns |
|---|---|
| `users` | email (unique), password_hash (bcrypt), role, is_active |
| `challenges` | slug (unique), statement fields, examples (JSON), supported_languages, time_limit_minutes, token_budget, rubric, starter_code, reference_solution*, mock_naive_solution*, bug_config* |
| `test_cases` | challenge_id FK, kind (public/hidden/debug), input_data, expected_output, order_index |
| `assessment_sessions` | candidate_id FK, challenge_id FK, language, status, started/deadline/debugging/completed timestamps, token_budget, tokens_used, current_code, conversation_summary, is_synthetic |
| `prompt_history` | session_id FK, request_number (unique per session), prompt_text, response_text, generated_code, ai_mode, is_cached, quality |
| `code_submissions` | session_id FK, revision_number (unique per session), code, source, stage, prompt_id FK |
| `test_execution_results` | session_id FK, submission_id FK, run_number, stage, counts per kind, results (JSON, full detail), execution_mode, duration_ms |
| `token_usage` | session_id FK, candidate_id FK, prompt_id FK, request_number, input/output/total/cached tokens, is_estimated, usage_source, model, token_budget, cumulative_tokens, remaining_tokens, optimization (JSON), created_at |
| `bug_injections` | session_id FK (unique), operator, strategy, seed, line_number, original/mutated snippet, original/buggy code, explanation_keywords, candidate_explanation, location_identified, explanation_matched, fixed |
| `scores` | session_id FK (unique), 4 components, total, breakdown (JSON with explanations) |
| `assessment_audit_logs` | user_id FK, session_id FK, action, details (JSON), ip_address, created_at |

\* never returned by candidate endpoints. All foreign keys are indexed, and cascade rules delete a session's children with it.

## Code execution

`DockerExecutor.run()` builds an in-memory tar with the solution, a small POSIX `run.sh`, and `tests/NNN.in`
(inputs only), then runs:

```
docker run -i --rm --network none --read-only --tmpfs /tmp:rw,nosuid,size=16m
  --memory 256m --memory-swap 256m --cpus 0.5 --pids-limit 64 --cap-drop ALL
  --security-opt no-new-privileges --user 65534:65534 <image>
  sh -c "mkdir -p /tmp/w && cd /tmp/w && tar -x -f - && sh run.sh <timeout>"
```
`run.sh` runs the program once per input under `timeout -s KILL`, and prints one line per test:
`@@R <id> <exit> <ms> <base64 stdout> <base64 stderr>`. The candidate's own stdout goes to a file, so it
can't spoof result lines. The backend compares normalised outputs (trailing whitespace trimmed).
One container per run keeps runs fast (~0.5 s) while isolating candidates from each other.

## Bug injection (deterministic)

1. Build mutation candidates from the candidate's passing code:
   * Python: AST analysis. Only the mutated expression's source segment is replaced, so formatting and comments survive.
   * JavaScript: anchored regex patterns.
   Operators: `remove_dedup`, `flip_comparison`, `off_by_one_index`, `wrong_initial_value`, `boundary_constant`, `swap_min_max`, `reverse_sort`.
2. Order: the challenge's `preferred_operators` first (its "known bug"), then the rest rotated by `seed = session id`.
3. Run each candidate against the **debug tests** in the sandbox. Take the first that makes ≥ 1 debug test fail
   (not purely by crashing). At most 8 attempts.
4. If none qualifies, use the challenge's `fallback` (its reference solution with the known bug).
5. Store everything in `bug_injections`. The candidate only receives the buggy code.

Identification scoring: `difflib` finds which buggy-code lines the fix changed (the injected line must be among them),
and the explanation must contain one of the operator's keywords.

## AI request pipeline

`generate_code()` checks the stage → rejects short prompts → looks up the session cache (prompt + code fingerprint) →
builds optimised messages → pre-checks the budget with an estimate and caps `max_tokens` to what remains →
calls the AI → stores prompt, response, code revision and token usage (actual or estimated) → audit log.

## Scoring

See README §4. Implemented in `services/scoring.py` as pure functions over the stored session data, so a score can
always be recomputed (admin **Recalculate**) and is covered by unit tests.
