#!/usr/bin/env sh
# macOS / Linux equivalent of setup_backend.bat
set -e
cd "$(dirname "$0")/.."
[ -f .env ] || cp .env.example .env
cd backend
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python -m app.seed.seed
echo "Done. Start with: cd backend && . .venv/bin/activate && uvicorn app.main:app --reload --port 8000"
