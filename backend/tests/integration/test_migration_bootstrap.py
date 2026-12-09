import os
import subprocess
import sys
import unittest
from pathlib import Path
from uuid import uuid4

import psycopg
from dotenv import dotenv_values
from psycopg import sql

BACKEND = Path(__file__).resolve().parents[2]
ROOT = BACKEND.parent
INIT_SQL = ROOT / "infrastructure/postgres/001_create_schemas.sql"
EXPECTED_SCHEMAS = {"identity", "catalog", "projects", "commerce", "distribution"}


class MigrationBootstrapTest(unittest.TestCase):
  def test_upgrade_downgrade_upgrade(self):
    env = {**dotenv_values(ROOT / ".env"), **os.environ}
    connection_options = {
      "host": env.get("POSTGRES_HOST", "127.0.0.1"),
      "port": env.get("POSTGRES_PORT", "5432"),
      "user": env["POSTGRES_USER"],
      "password": env["POSTGRES_PASSWORD"],
      "connect_timeout": 3,
    }
    test_db = f"game_store_test_{uuid4().hex}"

    with psycopg.connect(
      dbname="postgres", autocommit=True, **connection_options
    ) as admin:
      name = sql.Identifier(test_db)
      admin.execute(sql.SQL("CREATE DATABASE {}").format(name))
      try:
        with psycopg.connect(dbname=test_db, **connection_options) as conn:
          conn.execute(INIT_SQL.read_text(encoding="utf-8-sig"))

        alembic_env = {**env, "POSTGRES_DB": test_db}
        for action, revision in (
          ("upgrade", "head"),
          ("downgrade", "base"),
          ("upgrade", "head"),
        ):
          subprocess.run(
            [sys.executable, "-m", "alembic", action, revision],
            cwd=BACKEND,
            env=alembic_env,
            check=True,
          )

        with psycopg.connect(dbname=test_db, **connection_options) as conn:
          rows = conn.execute(
            "SELECT schema_name FROM information_schema.schemata"
          ).fetchall()
          actual_schemas = {row[0] for row in rows}
          self.assertTrue(
            EXPECTED_SCHEMAS <= actual_schemas,
            f"Missing schemas: {EXPECTED_SCHEMAS - actual_schemas}",
          )
      finally:
        admin.execute(sql.SQL("DROP DATABASE {}").format(name))
