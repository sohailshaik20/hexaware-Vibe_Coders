@echo off
REM Deletes ALL data and re-creates the demo users, challenges and 5 synthetic candidates
cd /d "%~dp0\..\backend"
call .venv\Scripts\activate.bat
python -m app.seed.seed --reset
