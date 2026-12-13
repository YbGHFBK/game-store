@echo off
setlocal
rem Read local database settings from .env for this setup run.
for %%V in (DATABASE_URL TEST_DATABASE_URL POSTGRES_DB POSTGRES_TEST_DB POSTGRES_USER POSTGRES_PASSWORD) do set "%%V="
cd /d "%~dp0" || exit /b 1
docker compose version || exit /b 1
docker info >nul || exit /b 1
if not exist ".venv\Scripts\python.exe" (
  where py >nul 2>nul && (
    py -3 -m venv .venv || exit /b 1
  ) || (
    python -m venv .venv || exit /b 1
  )
)
set "PYTHON=.venv\Scripts\python.exe"
"%PYTHON%" -c "import sys; sys.exit(0 if sys.version_info >= (3,12) else 'Python 3.12+ required')" || exit /b 1
"%PYTHON%" -m pip install -r backend\requirements-dev.txt || exit /b 1
"%PYTHON%" scripts\setup_local.py
exit /b %errorlevel%
