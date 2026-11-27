# Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `'python' is not recognized` | Reinstall Python and tick **Add python.exe to PATH**, then open a new terminal. Alternatively use `py -3.12` instead of `python`. |
| `pip install` fails building `psycopg` or `bcrypt` | Use Python **3.11 or 3.12** (64-bit). Upgrade pip: `python -m pip install --upgrade pip`. |
| PowerShell: "running scripts is disabled" when activating the venv | Use a **Command Prompt** terminal (`+ ▾` → Command Prompt), or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` in PowerShell. |
| `connection refused` / `could not connect to server` on port 5432 | Start Docker Desktop, then `docker compose up -d`, and wait until `docker compose ps` shows *healthy*. If you have a local PostgreSQL on 5432, stop it or change the port in `docker-compose.yml` **and** `DATABASE_URL`. |
| `password authentication failed for user "assess"` | `DATABASE_URL` in `.env` doesn't match the database. With Docker the defaults are correct. To start over: `docker compose down -v` then `docker compose up -d`. |
| `relation "users" does not exist` | Run the migrations: `cd backend`, activate the venv, `alembic upgrade head`, then `python -m app.seed.seed`. |
| Login fails for demo users | Seed data missing. Run `python -m app.seed.seed` (or `scripts\reset_demo_data.bat`). |
| Frontend shows "Cannot reach the backend" | The backend isn't running on port 8000. Start `scripts\start_backend.bat` and check http://localhost:8000/api/health. |
| **Run tests** → "Docker CLI not found" | Install/start Docker Desktop and reopen the terminal. |
| **Run tests** → "Sandbox container failed to run" | Docker Desktop isn't running, or the images are missing. Run `scripts\pull_runner_images.bat`. The first run can be slow while Docker starts. |
| Run tests is slow the first time | Docker is starting the image for the first time. Later runs take ~0.5–1 s. |
| No Docker available at all | Set `EXECUTION_MODE=local` in `.env` (UNSAFE, development only, results are labelled) and restart the backend. |
| AI shows "MOCK AI" although I set Azure values | All three of `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY` and `AZURE_OPENAI_DEPLOYMENT` must be set, `AI_MODE` must be `auto` or `azure`, and the backend must be restarted. Check http://localhost:8000/api/system/status. |
| "Azure OpenAI request failed: 404 / DeploymentNotFound" | `AZURE_OPENAI_DEPLOYMENT` must be your **deployment name**, not the model name. Check the endpoint URL and `AZURE_OPENAI_API_VERSION`. |
| "Azure OpenAI request failed: 401" | Wrong API key or endpoint/region mismatch. |
| 429 "Token budget exhausted" | Expected behaviour at 100 % of the budget. Edit the challenge's token budget for new assignments. |
| Monaco editor area stays blank | Hard-refresh the browser (Ctrl+F5). The editor is bundled locally and needs no internet. |
| `npm install` very slow / EPERM errors | Extract the project to a short path outside OneDrive (e.g. `C:\Projects`), and close VS Code windows that lock `node_modules`. |
| Port 5173 or 8000 already in use | Close the other program, or run `npm run dev -- --port 5174` / `uvicorn app.main:app --port 8001`. When you change the backend port, set `VITE_BACKEND_URL=http://localhost:8001` in `frontend/.env`. |
| Excel file won't open | Open it with Excel 2010+ or LibreOffice. A copy of every export is also in `reports/`. |
