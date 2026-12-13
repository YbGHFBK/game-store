import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.db.session import get_db
from app.modules.identity.dependencies import AdminUser
from app.modules.identity.repositories.user import UserRepository
from app.modules.identity.roles import UserRole

AUTH = "/api/v1/auth"
PROFILE = "/api/v1/users/me"
PASSWORD = f"{PROFILE}/password"

USERNAME = "profile-player"
EMAIL = "profile-player@example.com"
OLD_PASSWORD = "example old password"
NEW_PASSWORD = "example new password"


@pytest.fixture
def account(client):
  response = client.post(
    f"{AUTH}/register",
    json={
      "username": USERNAME,
      "email": EMAIL,
      "password": OLD_PASSWORD,
    },
  )

  assert response.status_code == 201
  return response.json()


def login(client, password=OLD_PASSWORD):
  return client.post(
    f"{AUTH}/login",
    json={"username": USERNAME, "password": password},
  )


@pytest.fixture
def headers(client, account):
  response = login(client)

  assert response.status_code == 200

  token = response.json()["access_token"]
  return {"Authorization": f"Bearer {token}"}


def test_get_profile(client, headers, account):
  response = client.get(PROFILE, headers=headers)

  assert response.status_code == 200

  body = response.json()

  assert body["id"] == account["id"]
  assert body["username"] == USERNAME
  assert body["email"] == EMAIL
  assert body["role"] == "user"
  assert "password_hash" not in body
  assert "password" not in body


def test_profile_requires_authentication(client):
  assert client.get(PROFILE).status_code == 401


@pytest.mark.parametrize(
  ("field", "value"),
  [
    ("username", "updated-player"),
    ("email", "updated@example.com"),
  ],
)
def test_update_profile(client, headers, field, value):
  response = client.patch(
    PROFILE,
    headers=headers,
    json={field: value},
  )

  assert response.status_code == 200
  assert response.json()[field] == value

  saved = client.get(PROFILE, headers=headers)

  assert saved.json()[field] == value


@pytest.mark.parametrize(
  "payload",
  [
    {"role": "admin"},
    {"is_active": False},
    {"id": 999},
    {"password_hash": "invalid"},
    {"username": None},
    {"email": None},
    {},
  ],
)
def test_forbidden_profile_fields(client, headers, payload):
  response = client.patch(
    PROFILE,
    headers=headers,
    json=payload,
  )

  assert response.status_code == 422


def test_duplicate_email(client, headers):
  other = client.post(
    f"{AUTH}/register",
    json={
      "username": "another-profile-player",
      "email": "another@example.com",
      "password": OLD_PASSWORD,
    },
  )

  assert other.status_code == 201

  response = client.patch(
    PROFILE,
    headers=headers,
    json={"email": "another@example.com"},
  )

  assert response.status_code == 409


def test_wrong_current_password(client, headers):
  response = client.post(
    PASSWORD,
    headers=headers,
    json={
      "current_password": "incorrect",
      "new_password": NEW_PASSWORD,
    },
  )

  assert response.status_code == 400
  assert login(client).status_code == 200


def test_change_password(client, headers):
  response = client.post(
    PASSWORD,
    headers=headers,
    json={
      "current_password": OLD_PASSWORD,
      "new_password": NEW_PASSWORD,
    },
  )

  assert response.status_code == 204
  assert response.content == b""

  assert login(client, OLD_PASSWORD).status_code == 401
  assert login(client, NEW_PASSWORD).status_code == 200


def test_password_change_revokes_all_sessions(client, headers):
  first_token = client.cookies["refresh_token"]

  second_login = login(client)

  assert second_login.status_code == 200

  second_token = second_login.cookies["refresh_token"]

  assert first_token != second_token

  response = client.post(
    PASSWORD,
    headers=headers,
    json={
      "current_password": OLD_PASSWORD,
      "new_password": NEW_PASSWORD,
    },
  )

  assert response.status_code == 204

  for token in (first_token, second_token):
    refresh = client.post(
      f"{AUTH}/refresh",
      headers={
        "Cookie": f"refresh_token={token}",
        "X-CSRF-Protection": "1",
      },
    )

    assert refresh.status_code == 401


@pytest.fixture
def admin_client(db_session):
  test_app = FastAPI()

  test_app.dependency_overrides[get_db] = lambda: db_session

  @test_app.get("/admin-only")
  def admin_only(admin: AdminUser):
    return {"id": admin.id}

  with TestClient(test_app) as client:
    yield client


def test_regular_user_cannot_access_admin(admin_client, headers):
  response = admin_client.get("/admin-only", headers=headers)

  assert response.status_code == 403


def test_admin_can_access_admin(
  admin_client,
  headers,
  account,
  db_session,
):
  user = UserRepository(db_session).get_by_id(account["id"])

  user.role = UserRole.ADMIN
  db_session.commit()

  response = admin_client.get("/admin-only", headers=headers)

  assert response.status_code == 200
  assert response.json()["id"] == account["id"]


def test_blocked_user_loses_profile_and_refresh(
  client,
  headers,
  account,
  db_session,
):
  assert client.get(PROFILE, headers=headers).status_code == 200
  assert "refresh_token" in client.cookies

  user = UserRepository(db_session).get_by_id(account["id"])

  user.is_active = False
  db_session.commit()

  assert client.get(PROFILE, headers=headers).status_code == 401

  edit = client.patch(
    PROFILE,
    headers=headers,
    json={"username": "blocked-edit"},
  )

  assert edit.status_code == 401

  change = client.post(
    PASSWORD,
    headers=headers,
    json={
      "current_password": OLD_PASSWORD,
      "new_password": NEW_PASSWORD,
    },
  )

  assert change.status_code == 401

  refresh = client.post(
    f"{AUTH}/refresh",
    headers={"X-CSRF-Protection": "1"},
  )

  assert refresh.status_code == 401
  assert login(client).status_code == 401


def test_admin_demotion_applies_to_existing_token(
  client,
  admin_client,
  account,
  db_session,
):
  user = UserRepository(db_session).get_by_id(account["id"])

  user.role = UserRole.ADMIN
  db_session.commit()

  response = login(client)

  assert response.status_code == 200

  auth = {
    "Authorization": f"Bearer {response.json()['access_token']}",
  }

  assert (
    admin_client.get(
      "/admin-only",
      headers=auth,
    ).status_code
    == 200
  )

  user.role = UserRole.USER
  db_session.commit()

  assert (
    admin_client.get(
      "/admin-only",
      headers=auth,
    ).status_code
    == 403
  )

  profile = client.get(PROFILE, headers=auth)

  assert profile.status_code == 200
  assert profile.json()["role"] == "user"


def test_admin_requires_authentication(admin_client):
  response = admin_client.get("/admin-only")

  assert response.status_code == 401
