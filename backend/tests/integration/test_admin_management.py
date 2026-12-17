from uuid import uuid4

import pytest

from app.modules.commerce.services.order import cancel, checkout
from app.modules.commerce.services.payment import pay
from app.modules.identity.models.user import User
from app.modules.identity.roles import UserRole
from app.modules.identity.services.admin import set_active
from app.modules.identity.services.sessions import (
  InvalidRefreshTokenError,
  rotate_refresh_token,
  start_refresh_session,
)

BASE = "/api/v1/admin"
USERS = BASE + "/users"


def test_admin_access(actor, client, db_session):
  aid, admin = actor("manager", UserRole.ADMIN)
  uid, normal = actor("tester")
  url = f"{USERS}/{uid}"
  for path in (
    "/users",
    f"/users/{uid}",
    "/orders",
    "/reviews",
    "/moderation/products",
    "/moderation/files",
  ):
    assert client.get(BASE + path, headers=normal).status_code == 403
    assert client.get(BASE + path, headers=admin).status_code == 200
  page = client.get(USERS, headers=admin, params={"limit": 1, "offset": 1}).json()
  assert len(page) == 1 and page[0]["id"] == uid
  assert set(page[0]) == {
    "id",
    "email",
    "username",
    "role",
    "is_active",
    "created_at",
    "updated_at",
  }
  off = {"is_active": False}
  assert client.patch(url, headers=normal, json=off).status_code == 403
  assert client.patch(url, headers=admin, json={"role": "admin"}).status_code == 422
  assert client.patch(f"{USERS}/{aid}", headers=admin, json=off).status_code == 409
  first = start_refresh_session(db_session, uid)
  second = start_refresh_session(db_session, uid)
  assert client.patch(url, headers=admin, json=off).json()["is_active"] is False
  assert client.get("/api/v1/users/me", headers=normal).status_code == 401
  assert client.get("/api/v1/wishlist", headers=normal).status_code == 401
  assert client.patch(url, headers=admin, json={"is_active": True}).json()["is_active"]
  for token in (first, second):
    with pytest.raises(InvalidRefreshTokenError):
      rotate_refresh_token(db_session, token)


def test_order_filters(shop, actor, client, db_session):
  uid, _, (a, _, _), add = shop
  _, admin = actor("admin", UserRole.ADMIN)
  add(a)
  pending = checkout(db_session, uid, "pending")
  cancelled = cancel(db_session, uid, checkout(db_session, uid, "cancel").id)
  paid = checkout(db_session, uid, "paid")
  pay(db_session, uid, paid.id, "pay")
  for status, order in [("pending", pending), ("cancelled", cancelled), ("paid", paid)]:
    rows = client.get(BASE + "/orders", headers=admin, params={"status": status}).json()
    assert [row["id"] for row in rows] == [order.id]
    assert rows[0]["user_id"] == uid and "idempotency_key" not in rows[0]
  assert client.get(BASE + "/orders?status=other", headers=admin).status_code == 422


def test_queue(team, client, actor, build_data, ready_card):
  path, _, owner, _, _ = team
  _, admin = actor("admin", UserRole.ADMIN)

  def queue(name):
    return client.get(BASE + "/moderation/" + name, headers=admin).json()

  assert not queue("products")
  result = client.post(
    path + "/files",
    headers=owner,
    data={"platform": "linux", "version": "42"},
    files={"file": ("a.zip", build_data)},
  ).json()
  assert queue("files") == [result]
  assert client.patch(path, headers=owner, json=ready_card).status_code == 200
  assert client.post(path + "/submit-review", headers=owner).status_code == 200
  assert [x["id"] for x in queue("products")] == [result["product_id"]]
  assert (
    client.patch(
      f"{BASE}/files/{result['id']}", headers=admin, json={"is_active": True}
    ).status_code
    == 200
  )
  assert (
    client.post(
      f"{BASE}/products/{result['product_id']}/publish", headers=admin
    ).status_code
    == 200
  )
  assert not queue("products") and not queue("files")


def test_concurrent_admin_blocks(independent_sessions, race):
  with independent_sessions() as db:
    people = []
    for _ in range(2):
      name = uuid4().hex
      people.append(
        User(
          username=name,
          email=name + "@example.com",
          password_hash="unused",
          role=UserRole.ADMIN,
        )
      )
    db.add_all(people)
    db.commit()
    first, second = [u.id for u in people]
  results = race(
    lambda db: set_active(db, first, second, False).is_active,
    lambda db: set_active(db, second, first, False).is_active,
  )
  assert sorted(results) == [False, 403]
  with independent_sessions() as db:
    assert sum(db.get(User, uid).is_active for uid in (first, second)) == 1
