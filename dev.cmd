@echo off
setlocal
rem Use this project's .env for the local backend connection.
for %%V in (DATABASE_URL POSTGRES_DB POSTGRES_USER POSTGRES_PASSWORD POSTGRES_HOST POSTGRES_PORT) do set "%%V="
cd /d "%~dp0" || exit /b 1
".venv\Scripts\python.exe" -m uvicorn app.main:app --app-dir backend --reload --reload-dir backend --no-access-log %*
exit /b %errorlevel%
