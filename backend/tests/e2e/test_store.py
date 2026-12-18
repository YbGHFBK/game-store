"""Exercise the ASGI application with PostgreSQL and a private ZIP on disk."""

from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile

import pytest

from app.core.config import get_settings
from app.modules.identity.models.user import User
from app.modules.identity.roles import UserRole

API = "/api/v1"


def account(client, name):
  body = {"username": name, "password": "test-only-passphrase"}
  result = client.post(
    API + "/auth/register", json={**body, "email": name + "@example.com"}
  )
  assert result.status_code == 201, result.text
  login = client.post(API + "/auth/login", json=body)
  assert login.status_code == 200
  client.cookies.clear()
  return result.json()["id"], {
    "Authorization": "Bearer " + login.json()["access_token"]
  }


@pytest.fixture
def submission(client, db_session, tmp_path, monkeypatch):
  monkeypatch.setattr(get_settings(), "storage_root", tmp_path)
  admin_id, admin = account(client, "moderator")
  # Global administrator provisioning is intentionally outside the public API.
  db_session.get(User, admin_id).role = UserRole.ADMIN
  db_session.commit()
  _, owner = account(client, "studio")
  partner_id, partner = account(client, "developer")

  category = client.post(
    API + "/admin/categories",
    headers=admin,
    json={"name": "Strategy", "slug": "strategy"},
  )
  developer = client.post(
    API + "/admin/developers", headers=admin, json={"name": "Studio"}
  )
  assert category.status_code == developer.status_code == 201
  project = client.post(
    API + "/projects",
    headers=owner,
    json={
      "title": "City",
      "slug": "city",
      "product_type": "game",
      "price": "10.01",
      "discount_percent": 50,
      "description": "Build a city",
      "developer_id": developer.json()["id"],
      "category_ids": [category.json()["id"]],
      "requirements": [{"platform": "windows", "requirement_type": "minimum"}],
    },
  )
  assert project.status_code == 201, project.text
  pid = project.json()["id"]
  path = f"{API}/projects/{pid}"
  invitation = client.post(
    path + "/invitations",
    headers=owner,
    json={"invited_user_id": partner_id, "roles": ["developer"]},
  )
  assert invitation.status_code == 201
  accept = f"{API}/invitations/{invitation.json()['id']}/accept"
  assert client.post(accept, headers=partner).status_code == 200
  data = BytesIO()
  with ZipFile(data, "w") as archive:
    archive.writestr("readme.txt", "demo")
  raw = data.getvalue()
  upload = client.post(
    path + "/files",
    headers=partner,
    files={"file": ("demo.zip", raw)},
    data={"platform": "windows", "version": "1.0"},
  )
  assert upload.status_code == 201, upload.text
  assert client.post(path + "/submit-review", headers=owner).status_code == 200
  return pid, upload.json()["id"], raw, admin, partner, accept


def test_registration_to_download(client, submission):
  pid, fid, raw, admin, _, _ = submission
  assert (
    client.patch(
      f"{API}/admin/files/{fid}", headers=admin, json={"is_active": True}
    ).status_code
    == 200
  )
  assert (
    client.post(f"{API}/admin/products/{pid}/publish", headers=admin).status_code == 200
  )
  _, buyer = account(client, "customer")
  url = f"{API}/downloads/{fid}"
  assert client.get(url, headers=buyer).status_code == 403
  cart = client.post(API + "/cart/items", headers=buyer, json={"product_id": pid})
  assert cart.json()["total_amount"] == "5.01"
  order = client.post(
    API + "/orders", headers=buyer, json={"idempotency_key": "order"}
  ).json()
  paid = client.post(
    f"{API}/orders/{order['id']}/payments",
    headers=buyer,
    json={"idempotency_key": "payment"},
  )
  assert paid.json()["status"] == "succeeded"
  assert paid.json()["amount"] == "5.01"
  assert client.get(API + "/cart", headers=buyer).json()["items"] == []
  library = client.get(API + "/library", headers=buyer).json()
  assert [entry["product_id"] for entry in library] == [pid]
  files = client.get(f"{API}/library/{pid}/files", headers=buyer).json()
  assert files[0]["id"] == fid
  download = client.get(url, headers=buyer)
  assert download.status_code == 200 and download.content == raw
  assert sha256(download.content).hexdigest() == files[0]["checksum_sha256"]


def test_moderation_gates(client, submission):
  pid, fid, _, admin, partner, accept = submission
  url = f"{API}/products/{pid}"
  publish = f"{API}/admin/products/{pid}/publish"
  activation = f"{API}/admin/files/{fid}"
  assert client.post(accept, headers=partner).status_code == 409
  assert client.get(url).status_code == 404
  assert client.post(publish, headers=admin).status_code == 409
  assert (
    client.patch(activation, headers=partner, json={"is_active": True}).status_code
    == 403
  )
  assert (
    client.patch(activation, headers=admin, json={"is_active": True}).status_code == 200
  )
  assert client.post(publish, headers=partner).status_code == 403
  assert client.post(publish, headers=admin).json()["status"] == "published"
  assert client.get(url).json()["id"] == pid
  results = client.get(API + "/products/search/semantic", params={"q": "city"}).json()
  assert [item["product"]["id"] for item in results] == [pid]
