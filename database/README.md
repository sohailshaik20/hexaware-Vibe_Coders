# Database

| File | Purpose |
|------|---------|
| `create_database.sql` | Creates the `assess` user and `ai_assessment` database (run once as superuser). Not needed if you use `docker compose up -d` - the container creates them. |
| `../backend/alembic/versions/0001_initial_schema.py` | **The migration** (recommended): `cd backend` then `alembic upgrade head` |
| `schema.sql` | The same schema as plain SQL (generated from the migration), for reference or manual setup |

Tables: `users`, `challenges`, `test_cases`, `assessment_sessions`, `prompt_history`,
`code_submissions`, `test_execution_results`, `token_usage`, `bug_injections`, `scores`,
`assessment_audit_logs` - with primary keys, foreign keys (cascade rules) and indexes on
every foreign key and common filter column.

Seed data (demo users, 3 challenges, 5 synthetic candidates): `cd backend` then `python -m app.seed.seed`
(add `--reset` to wipe and reseed).
