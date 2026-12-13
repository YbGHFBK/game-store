import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.modules.identity.schemas.user import UserCreate


def test_registration_accepts_eight_character_password():
  data = UserCreate(username="player", email="player@example.com", password="eight123")
  assert data.password.get_secret_value() == "eight123"


@pytest.mark.parametrize(
  ("password", "email", "field"),
  [
    ("short12", "player@example.com", "password"),
    ("x" * 129, "player@example.com", "password"),
    ("eight123", "invalid-email", "email"),
  ],
)
def test_validation_error_omits_input(password, email, field):
  with TestClient(app) as client:
    response = client.post(
      "/api/v1/auth/register",
      json={"username": "player", "password": password, "email": email},
    )
  assert response.status_code == 422
  assert password not in response.text
  (error,) = response.json()["detail"]
  assert set(error) == {"type", "loc", "msg"}
  assert error["loc"] == ["body", field]
  if len(password) < 8:
    assert error["msg"] == "Password must contain at least 8 characters"
