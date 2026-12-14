import pytest

from app.modules.catalog.repositories.product import ProductRepository
from app.modules.catalog.schemas.product import ProductCreate
from app.modules.identity.roles import UserRole
from app.modules.projects.repositories.membership import MembershipRepository
from app.modules.projects.services.projects import create_project

URL = "/api/v1/projects"
DATA = {"title": "New", "slug": "owner", "product_type": "software"}


def test_draft_owner_and_access(client, project, actor):
  pid, uid, headers = project()
  _, other = actor("other")
  admin_id, admin = actor("admin", UserRole.ADMIN)
  path = f"{URL}/{pid}"
  assert client.post(URL, json=DATA).status_code == 401
  assert (
    client.post(URL, json={**DATA, "owner_user_id": uid}, headers=other).status_code
    == 422
  )
  assert client.post(URL, json=DATA, headers=other).status_code == 409
  assert client.get(URL, headers=other).json() == []
  assert client.get(path, headers=other).status_code == 403
  response = client.get(path, headers=headers).json()
  assert response["owner_user_id"] == uid and response["status"] == "draft"
  assert client.get(URL, headers=headers).json() == [response]
  assert client.get(path, headers=admin).json() == response
  result = client.post(
    "/api/v1/admin/products", headers=admin, json={**DATA, "slug": "second"}
  )
  assert result.status_code == 201 and result.json()["owner_user_id"] == admin_id
  assert client.get(URL, headers=admin).json() == [result.json()]


def test_rollback_after_membership_failure(db_session, actor, monkeypatch):
  uid, _ = actor("before")
  db_session.commit()

  def fail(self, product_id, user_id):
    assert ProductRepository(db_session).get(product_id) is not None
    raise RuntimeError("Membership failed")

  monkeypatch.setattr(MembershipRepository, "add", fail)
  with pytest.raises(RuntimeError, match="Membership failed"):
    create_project(db_session, uid, ProductCreate(**DATA))
  assert not ProductRepository(db_session).list_products()
