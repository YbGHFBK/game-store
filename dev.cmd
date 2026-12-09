@echo off
setlocal
cd /d "%~dp0" || exit /b 1
".venv\Scripts\python.exe" -m uvicorn app.main:app --app-dir backend --env-file .env --reload --reload-dir backend %*
exit /b %errorlevel%
