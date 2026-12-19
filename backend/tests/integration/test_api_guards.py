import json
import logging

import pytest

from app.core import login_limit
from app.core.config import get_settings

AUTH = "/api/v1/auth"


def test_login_budget(client, monkeypatch):
  monkeypatch.setattr(
    login_limit, "login_limiter", login_limit.LoginLimiter(attempts=1)
  )
  body = {"username": "no-such-user", "password": "not-a-password"}
  assert client.post(AUTH + "/login", json=body).status_code == 401
  result = client.post(
    AUTH + "/login", json=body, headers={"X-Forwarded-For": "1.2.3.4"}
  )
  assert result.status_code == 429
  assert 0 < int(result.headers["retry-after"]) <= 60


def test_window_expires(monkeypatch):
  limiter = login_limit.LoginLimiter(attempts=1)
  monkeypatch.setattr(login_limit, "monotonic", lambda: 10)
  assert limiter.retry_after("one") == 0
  assert limiter.retry_after("one") == 60
  assert limiter.retry_after("two") == 0
  monkeypatch.setattr(login_limit, "monotonic", lambda: 70)
  assert limiter.retry_after("one") == 0


@pytest.mark.parametrize("stream", [False, True])
def test_request_size(client, monkeypatch, stream):
  monkeypatch.setattr(get_settings(), "max_request_bytes", 8)
  body = iter([b"1234", b"56789"]) if stream else b"123456789"
  response = client.post(
    AUTH + "/login", content=body, headers={"Content-Type": "application/json"}
  )
  assert response.status_code == 413
  assert response.json() == {"detail": "Request too large"}
  assert response.headers["x-request-id"]


@pytest.mark.parametrize("path", ["refresh", "logout", "login"])
def test_origin(client, path):
  response = client.post(
    AUTH + "/" + path,
    json={"username": "user", "password": "test"},
    headers={"Origin": "https://external.invalid", "X-CSRF-Protection": "1"},
  )
  assert response.status_code == 403
  assert "access-control-allow-origin" not in response.headers


def test_correlation(client, caplog):
  with caplog.at_level(logging.INFO, logger="uvicorn.error.game_store"):
    response = client.post(
      AUTH + "/register?q=secret-query",
      json={"password": "secret"},
      headers={
        "Authorization": "Bearer secret-token",
        "X-Request-ID": "secret-id",
        "Cookie": "refresh_token=secret-cookie",
      },
    )
  assert response.status_code == 422
  record = next(
    json.loads(r.message)
    for r in caplog.records
    if r.name == "uvicorn.error.game_store"
  )
  assert record["request_id"] == response.headers["x-request-id"]
  assert record["status"] == 422
  assert "secret" not in str(record) + response.text
  assert client.get("/health").headers["x-request-id"] != record["request_id"]


def test_other_project_cannot_read_or_revoke(client, project, actor, approved_build):
  from app.modules.identity.roles import UserRole

  pid, _, _ = project()
  other, _, headers = project("separate")
  _, admin = actor("moderator", UserRole.ADMIN)
  item = approved_build(f"/api/v1/projects/{pid}", admin)
  path = f"/api/v1/projects/{other}/files/{item['id']}"
  response = client.patch(path, headers=headers, json={"is_active": False})
  assert response.status_code == 404
  assert "file_path" not in response.text
  assert (
    client.get(f"/api/v1/admin/products/{pid}/files", headers=headers).status_code
    == 403
  )
  assert (
    client.get(f"/api/v1/downloads/{item['id']}", headers=headers).status_code == 403
  )
  assert client.get(f"/api/v1/admin/products/{pid}/files", headers=admin).json()[0][
    "is_active"
  ]
