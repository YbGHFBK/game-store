import pytest

from app.core.security import verify_password
from app.modules.identity.repositories.user import UserRepository

REGISTER_URL = "/api/v1/auth/register"


@pytest.fixture
def registration_data():
  return {
    "username": "player",
    "email": "player@example.com",
    "password": "example password for registration",
  }


def test_register_creates_user(client, db_session, registration_data):
  response = client.post(REGISTER_URL, json=registration_data)

  assert response.status_code == 201
  body = response.json()
  assert body["username"] == registration_data["username"]
  assert body["email"] == registration_data["email"]
  assert body["role"] == "user"
  assert body["is_active"] is True
  assert "password" not in body
  assert "password_hash" not in body

  user = UserRepository(db_session).get_by_id(body["id"])
  assert user is not None
  assert user.password_hash.startswith("$argon2id$")
  assert verify_password(registration_data["password"], user.password_hash)


@pytest.mark.parametrize(
  "changes",
  [
    {"username": "another-player"},  # совпадает только email
    {"email": "another@example.com"},  # совпадает только username
  ],
)
def test_register_rejects_duplicate(client, registration_data, changes):
  first = client.post(REGISTER_URL, json=registration_data)
  assert first.status_code == 201

  duplicate = client.post(REGISTER_URL, json={**registration_data, **changes})
  assert duplicate.status_code == 409


@pytest.mark.parametrize(
  ("field", "value"),
  [
    ("username", "   "),
    ("email", "invalid-email"),
    ("password", "short"),
    ("role", "admin"),
  ],
)
def test_register_rejects_invalid_input(
  client, db_session, registration_data, field, value
):
  payload = {**registration_data, field: value}
  response = client.post(REGISTER_URL, json=payload)

  assert response.status_code == 422
  assert any(error["loc"][-1] == field for error in response.json()["detail"])
  assert UserRepository(db_session).get_by_username(payload["username"].strip()) is None
