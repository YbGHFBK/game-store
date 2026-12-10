import os
import secrets
import subprocess
import sys
from pathlib import Path

import psycopg
from dotenv import dotenv_values
from psycopg import sql
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]


def main():
  env_path = ROOT / ".env"
  if not env_path.exists():
    template = (ROOT / ".env.example").read_text(encoding="utf-8")
    for key in ("POSTGRES_PASSWORD", "JWT_SECRET"):
      template = template.replace(f"{key}=\n", f"{key}={secrets.token_urlsafe(32)}\n")
    with env_path.open("x", encoding="utf-8") as file:
      file.write(template)

  env = {**dotenv_values(env_path), **os.environ}
  urls = []
  for key, db in (
    ("DATABASE_URL", env.get("POSTGRES_DB")),
    ("TEST_DATABASE_URL", "game_store_test"),
  ):
    if not env.get(key):
      sys.exit(f"Missing {key} in .env")
    url = make_url(env[key])
    if (
      url.drivername != "postgresql+psycopg"
      or url.host not in ("localhost", "127.0.0.1")
      or url.port not in (None, 5432)
      or url.database != db
      or url.query
      or url.username != env.get("POSTGRES_USER")
      or url.password != env.get("POSTGRES_PASSWORD")
    ):
      sys.exit(f"Check {key}: local Compose credentials and database name required.")
    urls.append(url)
  app_url, test_url = urls
  if app_url.database == test_url.database or len(env.get("JWT_SECRET") or "") < 32:
    sys.exit("Check database isolation and JWT_SECRET in .env.")

  subprocess.run(
    ["docker", "compose", "up", "-d", "--wait", "db"], cwd=ROOT, env=env, check=True
  )
  options = test_url.translate_connect_args(username="user", database="dbname")
  with psycopg.connect(**{**options, "dbname": "postgres"}, autocommit=True) as admin:
    if not admin.execute(
      "SELECT 1 FROM pg_database WHERE datname = %s", (test_url.database,)
    ).fetchone():
      admin.execute(
        sql.SQL("CREATE DATABASE {}").format(sql.Identifier(test_url.database))
      )
  init_sql = (ROOT / "infrastructure/postgres/001_create_schemas.sql").read_text(
    encoding="utf-8-sig"
  )
  for url in urls:
    with psycopg.connect(
      **url.translate_connect_args(username="user", database="dbname")
    ) as conn:
      conn.execute(init_sql)
    subprocess.run(
      [sys.executable, "-m", "alembic", "upgrade", "head"],
      cwd=ROOT / "backend",
      env={**env, "DATABASE_URL": url.render_as_string(hide_password=False)},
      check=True,
    )
  subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT, env=env, check=True)
  print("Setup complete. Start the API with dev.cmd.")


if __name__ == "__main__":
  main()
