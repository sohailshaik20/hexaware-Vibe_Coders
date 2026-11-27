# API Reference

Interactive documentation with "Try it out": **http://localhost:8000/docs** (Swagger UI) or **/redoc**.

Authentication: `POST /api/auth/login` with `{"email": "...", "password": "..."}` returns `access_token`.
Send it as `Authorization: Bearer <token>`. In Swagger click **Authorize** and paste the token.

Errors use `{"detail": "message"}` with standard status codes: 401 not logged in, 403 wrong role or not your
session, 404 not found, 409 wrong stage (e.g. not started, AI during debugging), 422 validation,
429 token budget exhausted, 502 Azure OpenAI error, 503 sandbox/Docker unavailable.

| Method | Path | Group | Purpose |
|---|---|---|---|
| POST | `/api/auth/login` | Authentication | Log in with email + password and receive a JWT |
| GET | `/api/auth/me` | Authentication | Current user |
| GET | `/api/candidate/assignments` | Candidate assessment | Challenges assigned to the logged-in candidate |
| POST | `/api/sessions/{session_id}/start` | Candidate assessment | Start the timed assessment |
| GET | `/api/sessions/{session_id}` | Candidate assessment | Session state (problem, timer, stage, tokens, last results) |
| POST | `/api/sessions/{session_id}/ai/generate` | Candidate assessment | Send a prompt to the AI assistant (generate / refine code) |
| POST | `/api/sessions/{session_id}/code` | Candidate assessment | Save a code revision |
| POST | `/api/sessions/{session_id}/run` | Candidate assessment | Run code against public + hidden tests in the Docker sandbox |
| POST | `/api/sessions/{session_id}/debug/submit` | Candidate assessment | Submit the debugging fix + explanation |
| POST | `/api/sessions/{session_id}/finish` | Candidate assessment | Finish the assessment and calculate the final score |
| GET | `/api/sessions/{session_id}/history` | Candidate assessment | Prompt history and code revision history |
| GET | `/api/sessions/{session_id}/tokens` | Candidate assessment | Live token usage dashboard data |
| GET | `/api/sessions/{session_id}/score` | Candidate assessment | Score breakdown (available after completion) |
| GET | `/api/admin/overview` | Administrator | Dashboard overview statistics |
| GET | `/api/admin/challenges` | Administrator | List challenges |
| POST | `/api/admin/challenges` | Administrator | Create a challenge (optionally with test cases) |
| GET | `/api/admin/challenges/{challenge_id}` | Administrator | Challenge detail incl. hidden tests and reference solution |
| PUT | `/api/admin/challenges/{challenge_id}` | Administrator | Update a challenge |
| DELETE | `/api/admin/challenges/{challenge_id}` | Administrator | Delete a challenge (only if it has no sessions) |
| POST | `/api/admin/challenges/{challenge_id}/test-cases` | Administrator | Add a test case |
| PUT | `/api/admin/test-cases/{test_case_id}` | Administrator | Update a test case |
| DELETE | `/api/admin/test-cases/{test_case_id}` | Administrator | Delete a test case |
| POST | `/api/admin/challenges/{challenge_id}/validate` | Administrator | Run the reference solution against all test cases |
| GET | `/api/admin/candidates` | Administrator | List candidates with assessment summary |
| POST | `/api/admin/candidates` | Administrator | Create a candidate account |
| PATCH | `/api/admin/candidates/{candidate_id}` | Administrator | Update / activate / deactivate a candidate |
| POST | `/api/admin/assignments` | Administrator | Assign a challenge to a candidate |
| GET | `/api/admin/sessions` | Administrator | All assessment sessions with scores |
| GET | `/api/admin/sessions/{session_id}` | Administrator | Full session report (admin only: includes hidden test details and bug) |
| POST | `/api/admin/sessions/{session_id}/recalculate` | Administrator | Recalculate the score with the scoring engine |
| GET | `/api/admin/token-analytics` | Administrator | Token usage analytics across all candidates |
| GET | `/api/admin/audit-logs` | Administrator | Assessment audit log |
| GET | `/api/admin/export/excel` | Administrator | Download the scorecard workbook (.xlsx) |
| GET | `/api/health` | System | Health |
| GET | `/api/system/status` | System | AI mode and code-execution mode |

## Key request bodies

```jsonc
// POST /api/sessions/{id}/ai/generate
{ "prompt": "Read n then n integers ...", "code": "<editor code>", "include_code": true }
// → { request_number, response_text, generated_code, ai_mode: "mock"|"azure"|"cache", cached,
//     usage: { input_tokens, output_tokens, total_tokens, is_estimated, usage_source }, tokens: {...dashboard} }

// POST /api/sessions/{id}/run
{ "code": "..." }
// → { stage, practice, run: { passed, total, public, hidden, debug, results: [...] },
//     debugging_activated, buggy_code?, message? }   (hidden results contain only name/status/passed)

// POST /api/sessions/{id}/debug/submit
{ "code": "...", "explanation": "what was wrong and how I fixed it" }

// POST /api/admin/assignments
{ "candidate_id": 2, "challenge_id": 1, "language": "python" }

// GET /api/admin/export/excel?challenge_id=1   → .xlsx file download
```
