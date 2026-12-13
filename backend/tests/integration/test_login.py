from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.db.session import get_db
from app.modules.identity.dependencies import CurrentUser
from app.modules.identity.repositories.user import UserRepository

LOGIN = "/api/v1/auth/login"
REGISTER = "/api/v1/auth/register"
USERNAME = "jwt-player"
PASSWORD = "example login password"


@pytest.fixture
def account(client):
  response = client.post(
    REGISTER,
    json={
      "username": USERNAME,
      "email": "jwt-player@example.com",
      "password": PASSWORD,
    },
  )
  assert response.status_code == 201
  return response.json()


@pytest.fixture
def protected_client(db_session):
  test_app = FastAPI()
  test_app.dependency_overrides[get_db] = lambda: db_session

  @test_app.get("/protected")
  def protected(user: CurrentUser):
    return {"id": user.id}

  with TestClient(test_app) as client:
    yield client


def test_login_and_use_token(client, account, protected_client):
  response = client.post(LOGIN, json={"username": USERNAME, "password": PASSWORD})

  assert response.status_code == 200
  body = response.json()
  assert body["token_type"] == "bearer"

  protected = protected_client.get(
    "/protected", headers={"Authorization": f"Bearer {body['access_token']}"}
  )
  assert protected.status_code == 200
  assert protected.json() == {"id": account["id"]}


@pytest.mark.parametrize(
  ("username", "password"),
  [(USERNAME, "wrong-password"), ("unknown-player", PASSWORD)],
)
def test_invalid_credentials(client, account, username, password):
  response = client.post(LOGIN, json={"username": username, "password": password})

  assert response.status_code == 401
  assert response.json() == {"detail": "Invalid username or password"}
  assert "access_token" not in response.json()


def test_blocked_account_loses_access(client, account, protected_client, db_session):
  response = client.post(LOGIN, json={"username": USERNAME, "password": PASSWORD})
  assert response.status_code == 200
  token = response.json()["access_token"]

  user = UserRepository(db_session).get_by_id(account["id"])
  user.is_active = False
  db_session.commit()

  login_again = client.post(LOGIN, json={"username": USERNAME, "password": PASSWORD})
  assert login_again.status_code == 401
  assert login_again.json() == {"detail": "Invalid username or password"}

  protected = protected_client.get(
    "/protected", headers={"Authorization": f"Bearer {token}"}
  )
  assert protected.status_code == 401


@pytest.mark.parametrize(
  "case", ["expired", "wrong-signature", "missing-exp", "bad-sub"]
)
def test_invalid_token(account, protected_client, case):
  now = datetime.now(UTC)
  secret = get_settings().jwt_secret.get_secret_value()
  payload = {
    "sub": str(account["id"]),
    "iat": now - timedelta(minutes=2),
    "exp": now + timedelta(minutes=5),
  }

  if case == "expired":
    payload["exp"] = now - timedelta(minutes=1)
  elif case == "wrong-signature":
    secret = "different-signing-key-only-used-for-this-test"
  elif case == "missing-exp":
    del payload["exp"]
  elif case == "bad-sub":
    payload["sub"] = "invalid-user-id"

  token = jwt.encode(payload, secret, algorithm="HS256")
  response = protected_client.get(
    "/protected", headers={"Authorization": f"Bearer {token}"}
  )

  assert response.status_code == 401
  assert response.headers["www-authenticate"] == "Bearer"


def test_missing_bearer_token(protected_client):
  response = protected_client.get("/protected")

  assert response.status_code == 401
  assert response.headers["www-authenticate"] == "Bearer"
