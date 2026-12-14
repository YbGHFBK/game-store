import pytest

from app.core.config import get_settings
from app.core.security import create_access_token
from app.modules.identity.models.user import User
from app.modules.identity.roles import UserRole


@pytest.fixture
def actor(db_session):
  def make(name: str, role: UserRole = UserRole.USER):
    user = User(
      username=name, email=f"{name}@example.com", password_hash="unused", role=role
    )
    db_session.add(user)
    db_session.commit()
    token = create_access_token(user.id, get_settings().jwt_secret.get_secret_value())
    return user.id, {"Authorization": f"Bearer {token}"}

  return make


@pytest.fixture
def project(client, actor):
  def create(name="owner"):
    uid, headers = actor(name)
    response = client.post(
      "/api/v1/projects",
      headers=headers,
      json={"title": name, "slug": name, "product_type": "game"},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"], uid, headers

  return create


@pytest.fixture
def team(client, project, actor):
  pid, owner_id, owner = project()
  uid, user = actor("partner")
  path = f"/api/v1/projects/{pid}"
  result = client.post(
    path + "/invitations",
    headers=owner,
    json={"invited_user_id": uid, "roles": ["developer"]},
  )
  assert result.status_code == 201
  assert (
    client.post(
      f"/api/v1/invitations/{result.json()['id']}/accept", headers=user
    ).status_code
    == 200
  )
  return path, owner_id, owner, uid, user
