from app.modules.commerce.services.cart import add as add_product
from app.modules.commerce.services.order import checkout
from app.modules.commerce.services.payment import pay
from app.modules.identity.roles import UserRole

URL = "/api/v1/admin/statistics"


def test_currency_isolation(shop, actor, client, db_session):
  uid, user, (a, b, _), add = shop
  _, admin = actor("admin_currency", UserRole.ADMIN)
  add(a)
  legacy = checkout(db_session, uid, "before")
  legacy.currency = "RUB"
  db_session.commit()
  pay(db_session, uid, legacy.id, "old-payment")
  add(b)
  assert client.get("/api/v1/cart", headers=user).json()["currency"] == "BYN"
  current = checkout(db_session, uid, "after")
  assert current.currency == "BYN"
  pay(db_session, uid, current.id, "new-payment")
  assert (
    client.get(f"/api/v1/orders/{legacy.id}", headers=user).json()["currency"] == "RUB"
  )
  for params, order in [({}, current), ({"currency": "RUB"}, legacy)]:
    for path in ["summary", "sales", "top-products"]:
      result = client.get(URL + "/" + path, headers=admin, params=params).json()
      if path != "summary":
        assert len(result) == 1
        result = result[0]
      assert result["currency"] == order.currency
      assert result["revenue"] == str(order.total_amount)
  assert client.get(URL + "/summary?currency=USD", headers=admin).status_code == 422


def test_paid_sales(shop, actor, client, db_session):
  uid, user, (a, b, _), add = shop
  _, admin = actor("administrator", UserRole.ADMIN)

  def report(name="summary", **params):
    response = client.get(URL + "/" + name, headers=admin, params=params)
    assert response.status_code == 200, response.text
    return response.json()

  empty = {"revenue": "0.00", "order_count": 0, "currency": "BYN"}
  for name in ["summary", "sales", "top-products"]:
    assert client.get(URL + "/" + name, headers=user).status_code == 403
  assert report() == empty
  add(a)
  add(b)
  pending = checkout(db_session, uid, "pending")
  order = checkout(db_session, uid, "one")
  pay(db_session, uid, order.id, "try", "mock_decline")
  assert report() == empty and report("top-products") == []
  paid = pay(db_session, uid, order.id, "retry")
  pay(db_session, uid, order.id, "again")
  assert report() == {"revenue": "1.52", "order_count": 1, "currency": "BYN"}
  assert report("sales")[0]["revenue"] == "1.52"
  assert report(end=paid.completed_at.isoformat()) == empty
  assert report(start=paid.completed_at.isoformat())["order_count"] == 1
  assert report("top-products", limit=1)[0]["product_id"] == b.id
  second, _ = actor("another")
  add_product(db_session, second, a.id)
  pay(db_session, second, checkout(db_session, second, "two").id, "ok")
  a.price = 200
  db_session.commit()
  assert report()["revenue"] == "2.03"
  assert report("top-products")[0] == {
    "product_id": a.id,
    "units": 2,
    "revenue": "1.02",
    "currency": "BYN",
  }
  assert pending.status == "pending"
  assert (
    client.get(
      URL + "/summary",
      headers=admin,
      params={"start": "2026-01-02T00:00:00Z", "end": "2026-01-01T00:00:00Z"},
    ).status_code
    == 422
  )
