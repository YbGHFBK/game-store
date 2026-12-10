from unittest.mock import create_autospec

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.main import app


def test_health_does_not_access_database(monkeypatch):
  def unexpected_db_access():
    raise AssertionError("/health requested a database session")

  monkeypatch.setitem(app.dependency_overrides, get_db, unexpected_db_access)

  with TestClient(app) as client:
    response = client.get("/health")

  assert response.status_code == 200
  assert response.json() == {"status": "ok"}


def test_ready_with_database(client):
  response = client.get("/ready")

  assert response.status_code == 200
  assert response.json() == {"status": "ready"}


def test_ready_when_database_is_unavailable(monkeypatch):
  session = create_autospec(Session, instance=True)
  session.execute.side_effect = OperationalError(
    "SELECT 1", {}, OSError("database unavailable")
  )

  def unavailable_db():
    return session

  monkeypatch.setitem(app.dependency_overrides, get_db, unavailable_db)

  with TestClient(app) as client:
    response = client.get("/ready")

  assert response.status_code == 503
  assert response.json() == {"detail": "Database unavailable"}
  session.execute.assert_called_once()
