import pytest

from app.api.errors import DomainError
from app.db.transaction import transaction
from app.modules.commerce.services.order import checkout
from app.modules.distribution.contracts import grant_entitlement, has_entitlement


def test_personal_licenses(shop, client, db_session, actor):
  uid, headers, (a, b, _), add = shop
  _, other = actor("second")
  add(a)
  add(b)
  first = checkout(db_session, uid, "a")
  second = checkout(db_session, uid, "b")

  def grant(product, line):
    with transaction(db_session):
      grant_entitlement(
        db_session, user_id=uid, product_id=product.id, order_item_id=line.id
      )

  grant(a, first.items[0])
  with pytest.raises(DomainError):
    grant(a, second.items[0])
  with pytest.raises(DomainError):
    grant(b, first.items[0])
  assert has_entitlement(db_session, uid, a.id)
  url = "/api/v1/library"
  assert client.get(url, headers=other).json() == []
  assert client.get(f"{url}/{a.id}", headers=other).json()["owned"] is False
  assert client.get(f"{url}/{a.id}", headers=headers).json()["owned"] is True
  assert (
    client.post(
      "/api/v1/orders", json={"idempotency_key": "new"}, headers=headers
    ).status_code
    == 409
  )
  client.delete("/api/v1/cart", headers=headers)
  assert add(a).status_code == 409
  a.status = "archived"
  db_session.commit()
  assert [entry["product_id"] for entry in client.get(url, headers=headers).json()] == [
    a.id
  ]
