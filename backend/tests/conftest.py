import os
from collections.abc import Iterator
from pathlib import Path

import numpy as np
import pytest
from dotenv import dotenv_values
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import URL, Engine, make_url
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[2]


def pytest_configure(config):
  (ROOT / ".local").mkdir(parents=True, exist_ok=True)

  # Match setup.cmd for local runs, before collection imports the app and its engine.
  env_file = ROOT / ".env"
  if os.environ.get("CI") or not env_file.is_file():
    return

  local = dotenv_values(env_file)
  patch = pytest.MonkeyPatch()
  config.add_cleanup(patch.undo)
  for key in (
    "DATABASE_URL",
    "TEST_DATABASE_URL",
    "POSTGRES_DB",
    "POSTGRES_TEST_DB",
    "POSTGRES_USER",
    "POSTGRES_PASSWORD",
    "POSTGRES_HOST",
    "POSTGRES_PORT",
  ):
    if local.get(key) is not None:
      patch.setenv(key, local[key])
    else:
      patch.delenv(key, raising=False)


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


@pytest.fixture(scope="session")
def db_engine(test_database_url: URL) -> Iterator[Engine]:
  engine = create_engine(test_database_url)
  try:
    yield engine
  finally:
    engine.dispose()


@pytest.fixture
def db_session(db_engine: Engine) -> Iterator[Session]:
  with db_engine.connect() as connection:
    transaction = connection.begin()
    try:
      with Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
      ) as session:
        yield session
    finally:
      transaction.rollback()


@pytest.fixture
def client(db_session: Session) -> Iterator[TestClient]:
  from app.db.session import get_db
  from app.main import app

  def override_get_db() -> Iterator[Session]:
    yield db_session

  previous_overrides = app.dependency_overrides.copy()
  app.dependency_overrides[get_db] = override_get_db
  try:
    with TestClient(app) as test_client:
      yield test_client
  finally:
    app.dependency_overrides = previous_overrides


class FakeTokenizer:
  def encode(self, text: str, **kwargs) -> list[int]:
    return list(range(len(text.split()) + 2))


class FakeEmbeddingModel:
  max_seq_length = 128

  def __init__(self):
    self.tokenizer = FakeTokenizer()
    self.calls = []

  def encode(self, texts: list[str], **kwargs) -> np.ndarray:
    self.calls.append(list(texts))

    vectors = np.zeros((len(texts), 384), dtype=np.float32)

    for index, text in enumerate(texts):
      if "racing" in text.lower():
        vectors[index, 1] = 1.0
      else:
        vectors[index, 0] = 1.0

    return vectors


@pytest.fixture(autouse=True)
def fake_embedding_model(monkeypatch):
  from app.modules.catalog.services import encoding

  model = FakeEmbeddingModel()

  monkeypatch.setattr(
    encoding,
    "get_embedding_model",
    lambda: model,
  )

  return model


@pytest.fixture(autouse=True)
def isolated_login_window(monkeypatch):
  from app.core import login_limit

  monkeypatch.setattr(login_limit, "login_limiter", login_limit.LoginLimiter())
