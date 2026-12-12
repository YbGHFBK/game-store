@echo off
setlocal
cd /d "%~dp0backend" || exit /b 1
if not exist "..\.env" (
  echo Missing project .env. Run setup.cmd first.
  exit /b 1
)
for %%V in (DATABASE_URL POSTGRES_DB POSTGRES_USER POSTGRES_PASSWORD POSTGRES_HOST POSTGRES_PORT) do set "%%V="
"..\.venv\Scripts\python.exe" -m scripts.create_admin
exit /b %errorlevel%
