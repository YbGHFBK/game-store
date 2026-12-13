from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.core.security import read_access_token
from app.modules.identity.models.refresh_token import RefreshToken
from app.modules.identity.services.sessions import hash_refresh_token

AUTH = "/api/v1/auth"
CSRF = {"X-CSRF-Protection": "1"}
COOKIE = "refresh_token"


@pytest.fixture
def signed_in(client):
  credentials = {"username": "session-player", "password": "session example password"}
  registration = client.post(
    f"{AUTH}/register",
    json={**credentials, "email": "session-player@example.com"},
  )
  assert registration.status_code == 201

  login = client.post(f"{AUTH}/login", json=credentials)
  assert login.status_code == 200
  raw = login.cookies[COOKIE]
  return registration.json()["id"], raw, login


def send_cookie(client, endpoint, raw):
  # Явно выбираем токен, чтобы проверить повторное использование старой cookie.
  return client.post(
    f"{AUTH}/{endpoint}",
    headers={**CSRF, "Cookie": f"{COOKIE}={raw}"},
  )


def stored_token(db_session, raw):
  statement = select(RefreshToken).where(
    RefreshToken.token_hash == hash_refresh_token(raw)
  )
  return db_session.execute(statement).scalar_one()


def test_refresh_rotates_cookie(client, db_session, signed_in):
  user_id, first, login = signed_in
  cookie_header = login.headers["set-cookie"].lower()
  assert "httponly" in cookie_header
  assert "samesite=strict" in cookie_header
  assert "path=/api/v1/auth" in cookie_header
  assert COOKIE not in login.json()
  assert stored_token(db_session, first).token_hash != first

  response = client.post(f"{AUTH}/refresh", headers=CSRF)
  assert response.status_code == 200
  second = response.cookies[COOKIE]
  assert second != first
  assert COOKIE not in response.json()
  secret = get_settings().jwt_secret.get_secret_value()
  assert read_access_token(response.json()["access_token"], secret) == user_id

  assert stored_token(db_session, first).revoked_at is not None
  assert stored_token(db_session, second).revoked_at is None
  assert send_cookie(client, "refresh", first).status_code == 401
  assert send_cookie(client, "refresh", second).status_code == 200


def test_expired_refresh_is_rejected(client, db_session, signed_in):
  _, raw, _ = signed_in
  stored_token(db_session, raw).expires_at = datetime.now(UTC) - timedelta(seconds=1)
  db_session.commit()

  response = send_cookie(client, "refresh", raw)
  assert response.status_code == 401
  assert "set-cookie" not in response.headers


def test_logout_revokes_and_removes_cookie(client, db_session, signed_in):
  _, raw, _ = signed_in
  response = client.post(f"{AUTH}/logout", headers=CSRF)

  assert response.status_code == 204
  assert response.content == b""
  assert "max-age=0" in response.headers["set-cookie"].lower()
  assert COOKIE not in client.cookies
  assert stored_token(db_session, raw).revoked_at is not None
  assert send_cookie(client, "refresh", raw).status_code == 401
  assert client.post(f"{AUTH}/logout", headers=CSRF).status_code == 204


def test_refresh_without_cookie_or_with_unknown_cookie(client):
  assert client.post(f"{AUTH}/refresh", headers=CSRF).status_code == 401
  assert send_cookie(client, "refresh", "unknown-test-token").status_code == 401


@pytest.mark.parametrize("endpoint", ["refresh", "logout"])
def test_cookie_operation_requires_csrf_header(client, signed_in, endpoint):
  _, raw, _ = signed_in
  response = client.post(f"{AUTH}/{endpoint}")

  assert response.status_code == 403
  assert send_cookie(client, "refresh", raw).status_code == 200
