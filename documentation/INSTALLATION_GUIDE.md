# PromptForge Installation Guide (Windows, beginner-friendly)

This guide assumes nothing is installed yet. Allow about 30–45 minutes the first time, mostly downloads.

---

## Step 0. Install the prerequisites (one time)

| Tool | Version | Download | Check it works (in Command Prompt) |
|---|---|---|---|
| Python | 3.11 or 3.12 | https://www.python.org/downloads/ (**tick "Add python.exe to PATH"** in the installer) | `python --version` |
| Node.js | 20 LTS | https://nodejs.org/ | `node --version` and `npm --version` |
| Docker Desktop | latest | https://www.docker.com/products/docker-desktop/ (use the WSL 2 backend; restart when asked) | `docker --version` and `docker info` |
| VS Code | latest | https://code.visualstudio.com/ | - |

After installing Docker Desktop, **start it** (whale icon in the system tray) and wait until it says "Engine running".
Docker runs PostgreSQL **and** the isolated sandbox for candidate code.

> No Docker? See "Without Docker" at the end. You'll need to install PostgreSQL yourself and use the unsafe local execution mode.

---

## Step 1. Extract the ZIP

1. Right-click `AI_Coding_Assessment_Platform.zip`, choose **Extract All…**, and pick a short path, e.g. `C:\Projects\`.
2. You should now have `C:\Projects\AI-Coding-Assessment\` containing `backend`, `frontend`, `README.md`, etc.

> Avoid very long paths or OneDrive-synced folders. They cause slow `npm install` runs and path-length errors.

## Step 2. Open it in VS Code

1. VS Code → **File → Open Folder…** → select `AI-Coding-Assessment`.
2. If asked "Do you trust the authors?", click **Yes**.
3. Open a terminal: **Terminal → New Terminal**. In the terminal's `+ ▾` dropdown choose **Command Prompt**.
   (The `.bat` scripts and commands below assume Command Prompt, not PowerShell.)

## Step 3. Start the database

```bat
docker compose up -d
```
The first run downloads PostgreSQL 16. Check it's running:
```bat
docker compose ps
```
You should see `ai-assessment-db` with status `healthy` (it may take ~10 seconds).
It creates user `assess`, password `assess` and database `ai_assessment`, matching `.env.example`.

## Step 4. Download the sandbox images (one time)

```bat
scripts\pull_runner_images.bat
```
This downloads `python:3.11-slim` and `node:20-slim`, which run candidate code.

## Step 5. Set up the backend

```bat
scripts\setup_backend.bat
```
This script:
1. copies `.env.example` to `.env` (only if `.env` does not exist yet),
2. creates a Python virtual environment in `backend\.venv`,
3. installs `backend\requirements.txt`,
4. creates all tables (`alembic upgrade head`),
5. seeds demo users, 3 challenges and 5 synthetic candidates.

You should finish with `Backend setup complete.` and a list of demo logins.

<details><summary>Doing it by hand instead (same result)</summary>

```bat
copy .env.example .env
cd backend
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
alembic upgrade head
python -m app.seed.seed
```
</details>

## Step 6. (Optional) Configure Azure OpenAI

Skip this to use **MOCK AI** mode. Everything works without Azure, and mock responses are clearly labelled.

To use real GPT-4o, open `.env` in VS Code and fill in:
```ini
AZURE_OPENAI_ENDPOINT=https://<your-resource>.openai.azure.com/
AZURE_OPENAI_API_KEY=<one of the two keys from Azure portal → your resource → Keys and Endpoint>
AZURE_OPENAI_DEPLOYMENT=<deployment name of your gpt-4o model>
```
Also replace `JWT_SECRET_KEY` with a long random value:
```bat
python -c "import secrets; print(secrets.token_urlsafe(48))"
```
Restart the backend after editing `.env`.

## Step 7. Start the backend

```bat
scripts\start_backend.bat
```
Leave this terminal running. Check it works: open http://localhost:8000/docs to see the Swagger API page.

## Step 8. Start the frontend

Open a **second** terminal (`+` → Command Prompt):
```bat
scripts\start_frontend.bat
```
The first run executes `npm install` (a few minutes). When you see `Local: http://localhost:5173/`, open that address in your browser.

## Step 9. Log in

| Role | Email | Password |
|---|---|---|
| Admin | admin@promptforge.dev | Forge@Admin1 |
| Candidate | candidate@promptforge.dev | Forge@2026 |

Next: follow **DEMO_GUIDE.md** to try every feature.

---

## Everyday use

| Task | Command |
|---|---|
| Start database | `docker compose up -d` |
| Start backend | `scripts\start_backend.bat` |
| Start frontend | `scripts\start_frontend.bat` |
| Stop database | `docker compose down` (data is kept in a Docker volume) |
| Reset all demo data | `scripts\reset_demo_data.bat` |
| Delete the database completely | `docker compose down -v` |

## Alternative: run everything in Docker

```bat
copy .env.example .env
docker compose --profile full up -d --build
```
Then open http://localhost:8080. The backend container starts sandbox containers through the Docker socket.
This mode suits a demo machine. For development, the local setup above is easier to debug.

## Without Docker (not recommended)

1. Install PostgreSQL 16 from https://www.postgresql.org/download/windows/ and remember the `postgres` password.
2. Open **pgAdmin → Query Tool** (or `psql -U postgres`) and run `database\create_database.sql`.
3. In `.env` set `EXECUTION_MODE=local`. Candidate code then runs **without isolation**, and the UI shows a warning.
4. Continue from Step 5.
