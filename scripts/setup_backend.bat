@echo off
REM One-time backend setup on Windows. Run from the project root:  scripts\setup_backend.bat
cd /d "%~dp0\.."
if not exist .env (
  copy .env.example .env >nul
  echo Created .env from .env.example
)
cd backend
if not exist .venv (
  echo Creating Python virtual environment...
  python -m venv .venv || goto :error
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt || goto :error
echo Applying database migrations...
alembic upgrade head || goto :error
echo Seeding demo data...
python -m app.seed.seed || goto :error
echo.
echo Backend setup complete. Start it with scripts\start_backend.bat
goto :eof
:error
echo.
echo SETUP FAILED - see the message above and documentation\TROUBLESHOOTING.md
exit /b 1
