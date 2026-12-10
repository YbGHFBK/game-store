import os
from pathlib import Path

import pytest
from dotenv import dotenv_values
from sqlalchemy.engine import URL, make_url

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def test_database_url() -> URL:
  env = {**dotenv_values(ROOT / ".env"), **os.environ}
  raw_url = env.get("TEST_DATABASE_URL")
  if not raw_url:
    pytest.fail("Set TEST_DATABASE_URL before running database tests")

  url = make_url(raw_url)
  if url.drivername != "postgresql+psycopg" or url.database != "game_store_test":
    pytest.fail("TEST_DATABASE_URL must point to PostgreSQL database game_store_test")

  app_url = env.get("DATABASE_URL")
  if app_url and make_url(app_url).database == url.database:
    pytest.fail("DATABASE_URL and TEST_DATABASE_URL must use separate databases")

  return url
