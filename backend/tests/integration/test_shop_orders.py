from app.modules.commerce.repositories.order import OrderRepository
from app.modules.commerce.services.order import checkout

URL = "/api/v1/orders"
KEY = {"idempotency_key": "test-1"}


def test_checkout(shop, actor, client, db_session):
  _, headers, (a, b, _), add = shop
  _, other = actor("second")

  def submit():
    return client.post(URL, headers=headers, json=KEY)

  assert submit().status_code == 409
  assert (
    client.post(URL, headers=headers, json={**KEY, "total_amount": 0}).status_code
    == 422
  )
  add(a)
  add(b)
  a.status = "draft"
  db_session.commit()
  assert submit().status_code == 409
  a.status = "published"
  db_session.commit()
  order = submit().json()
  assert order["status"] == "pending" and order["total_amount"] == "1.52"
  a.title = "Different"
  a.price = 100
  db_session.commit()
  assert submit().json() == order
  path = f"{URL}/{order['id']}"
  assert client.get(path, headers=headers).json() == order
  assert client.get(path, headers=other).status_code == 404
  assert client.post(path + "/cancel", headers=other).status_code == 404
  assert client.get(URL, headers=other).json() == []
  assert client.post(path + "/cancel", headers=headers).json()["status"] == "cancelled"
  assert submit().json()["status"] == "cancelled"
  assert client.post(path + "/cancel", headers=headers).status_code == 409
  assert len(client.get(URL, headers=headers).json()) == 1
  client.post("/api/v1/cart/items", headers=other, json={"product_id": a.id})
  assert client.post(URL, headers=other, json=KEY).json()["id"] != order["id"]


def test_concurrent_checkout(live_cart, independent_sessions, race):
  uid, _ = live_cart

  def place(db):
    return checkout(db, uid, "one").id

  first, second = race(place, place)
  assert first == second
  with independent_sessions() as db:
    assert [o.id for o in OrderRepository(db).history(uid, 0, 10)] == [first]
