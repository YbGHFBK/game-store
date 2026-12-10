@echo off
setlocal
cd /d "%~dp0" || exit /b 1
".venv\Scripts\python.exe" -m uvicorn app.main:app --app-dir backend --reload --reload-dir backend %*
exit /b %errorlevel%
