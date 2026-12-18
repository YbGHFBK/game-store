import pytest

from app.modules.commerce.repositories.order import OrderRepository
from app.modules.commerce.repositories.payment import PaymentRepository
from app.modules.commerce.services import payment
from app.modules.commerce.services.cart import read
from app.modules.commerce.services.order import cancel, checkout
from app.modules.distribution.contracts import has_entitlement

ORDERS = "/api/v1/orders"
LIB = "/api/v1/library"
CART = "/api/v1/cart"


def test_payment_lifecycle(client, shop, actor, db_session):
  _, headers, (a, b, c), add = shop
  _, other = actor("second")
  add(a)
  add(b)
  result = client.post(
    ORDERS, headers=headers, json={"idempotency_key": "purchase"}
  ).json()
  path = f"{ORDERS}/{result['id']}"
  url = path + "/payments"
  key = {"idempotency_key": "success"}
  assert client.post(url, headers=other, json=key).status_code == 404
  assert client.get(url, headers=other).status_code == 404
  assert client.post(url, headers=headers, json={**key, "amount": 0}).status_code == 422
  assert (
    client.post(
      url, headers=headers, json={**key, "payment_method": "card"}
    ).status_code
    == 422
  )
  failed = {"idempotency_key": "first", "payment_method": "mock_decline"}
  attempt = client.post(url, headers=headers, json=failed).json()
  assert attempt["status"] == "failed"
  assert client.post(url, headers=headers, json=failed).json() == attempt
  assert (
    client.post(url, headers=headers, json={"idempotency_key": "first"}).status_code
    == 409
  )
  assert client.get(path, headers=headers).json()["status"] == "pending"
  assert client.get(LIB, headers=headers).json() == []
  assert len(client.get(CART, headers=headers).json()["items"]) == 2
  a.status = "archived"
  db_session.commit()
  assert client.post(url, headers=headers, json=key).status_code == 409
  a.status = "published"
  a.price = 200
  db_session.commit()
  add(c)
  paid = client.post(url, headers=headers, json=key).json()
  assert paid["amount"] == "1.52" and paid["status"] == "succeeded"
  assert client.post(url, headers=headers, json=key).json() == paid
  assert (
    client.post(url, headers=headers, json={"idempotency_key": "again"}).json() == paid
  )
  assert client.get(url, headers=headers).json() == [paid, attempt]
  assert client.get(path, headers=headers).json()["status"] == "paid"
  assert client.post(path + "/cancel", headers=headers).status_code == 409
  assert {x["product_id"] for x in client.get(LIB, headers=headers).json()} == {
    a.id,
    b.id,
  }
  assert [
    x["product_id"] for x in client.get(CART, headers=headers).json()["items"]
  ] == [c.id]
  assert add(a).status_code == 409
  free = client.post(ORDERS, headers=headers, json={"idempotency_key": "free"}).json()
  assert (
    client.post(f"{ORDERS}/{free['id']}/payments", headers=headers, json=key).json()[
      "amount"
    ]
    == "0.00"
  )
  assert client.get(f"{LIB}/{c.id}", headers=headers).json()["owned"]


def test_rollback_after_second_grant(shop, db_session, monkeypatch):
  uid, _, (a, b, _), add = shop
  add(a)
  add(b)
  oid = checkout(db_session, uid, "rollback").id
  real = payment.grant_entitlement
  calls = []

  def fail(db, **kwargs):
    real(db, **kwargs)
    calls.append(kwargs["product_id"])
    if len(calls) == 2:
      raise RuntimeError("Injected failure")

  monkeypatch.setattr(payment, "grant_entitlement", fail)
  with pytest.raises(RuntimeError, match="Injected failure"):
    payment.pay(db_session, uid, oid, "pay")
  assert len(calls) == 2
  assert OrderRepository(db_session).get(uid, oid).status == "pending"
  assert not PaymentRepository(db_session).history(oid, 0, 10)
  assert len(read(db_session, uid).items) == 2
  assert not any(has_entitlement(db_session, uid, pid) for pid in calls)


@pytest.mark.parametrize("same_order", [True, False])
def test_payment_race(live_cart, independent_sessions, race, same_order):
  uid, pid = live_cart
  with independent_sessions() as db:
    first = checkout(db, uid, "one").id
    second = first if same_order else checkout(db, uid, "two").id
  results = race(
    lambda db: str(payment.pay(db, uid, first, "a").transaction_id),
    lambda db: str(payment.pay(db, uid, second, "b").transaction_id),
  )
  if same_order:
    assert results[0] == results[1] and isinstance(results[0], str)
  else:
    assert results.count(409) == 1
  with independent_sessions() as db:
    assert has_entitlement(db, uid, pid)
    assert not read(db, uid).items
    assert (
      sum(len(PaymentRepository(db).history(oid, 0, 10)) for oid in {first, second})
      == 1
    )


def test_payment_vs_cancel(live_cart, independent_sessions, race):
  uid, pid = live_cart
  with independent_sessions() as db:
    oid = checkout(db, uid, "one").id
  results = race(
    lambda db: payment.pay(db, uid, oid, "a").status,
    lambda db: cancel(db, uid, oid).status,
  )
  assert results.count(409) == 1
  with independent_sessions() as db:
    status = OrderRepository(db).get(uid, oid).status
    assert status in {"paid", "cancelled"}
    assert has_entitlement(db, uid, pid) == (status == "paid")
    assert bool(read(db, uid).items) == (status == "cancelled")
    assert bool(PaymentRepository(db).successful(oid)) == (status == "paid")


def test_cancelled_order_cannot_be_paid(client, shop):
  _, headers, (a, _, _), add = shop
  add(a)
  oid = client.post(ORDERS, headers=headers, json={"idempotency_key": "cancel"}).json()[
    "id"
  ]
  path = f"{ORDERS}/{oid}"
  assert client.post(path + "/cancel", headers=headers).status_code == 200
  assert (
    client.post(
      path + "/payments", headers=headers, json={"idempotency_key": "pay"}
    ).status_code
    == 409
  )
  assert client.get(path + "/payments", headers=headers).json() == []
  assert client.get(LIB, headers=headers).json() == []


def test_published_project_to_library(
  client, project, actor, ready_card, approved_build
):
  from app.modules.identity.roles import UserRole

  pid, _, owner = project("strategy")
  _, admin = actor("admin", UserRole.ADMIN)
  _, buyer = actor("buyer")
  path = f"/api/v1/projects/{pid}"
  assert (
    client.patch(
      path, headers=owner, json={**ready_card, "price": "49.99", "discount_percent": 20}
    ).status_code
    == 200
  )
  approved_build(path, admin)
  assert client.post(path + "/submit-review", headers=owner).status_code == 200
  assert (
    client.post(f"/api/v1/admin/products/{pid}/publish", headers=admin).status_code
    == 200
  )
  assert client.get(f"/api/v1/products/{pid}").json()["final_price"] == "39.99"
  assert (
    client.post(CART + "/items", headers=buyer, json={"product_id": pid}).json()[
      "total_amount"
    ]
    == "39.99"
  )
  oid = client.post(ORDERS, headers=buyer, json={"idempotency_key": "order"}).json()[
    "id"
  ]
  assert (
    client.post(
      f"{ORDERS}/{oid}/payments", headers=buyer, json={"idempotency_key": "attempt"}
    ).json()["amount"]
    == "39.99"
  )
  assert client.get(f"{LIB}/{pid}", headers=buyer).json()["owned"] is True
  assert client.get(f"{LIB}/{pid}", headers=owner).json()["owned"] is False


def test_failure_after_cart_removal(shop, db_session, monkeypatch):
  uid, _, (a, _, _), add = shop
  add(a)
  oid = checkout(db_session, uid, "rollback").id
  real = payment.finalize

  def fail(db, order):
    real(db, order)
    assert not read(db, uid).items
    raise RuntimeError("Late failure")

  with monkeypatch.context() as patch:
    patch.setattr(payment, "finalize", fail)
    with pytest.raises(RuntimeError, match="Late failure"):
      payment.pay(db_session, uid, oid, "pay")
  assert not has_entitlement(db_session, uid, a.id)
  assert len(read(db_session, uid).items) == 1
  assert not PaymentRepository(db_session).history(oid, 0, 10)
  assert payment.pay(db_session, uid, oid, "pay").status == "succeeded"


def test_checkout_and_payment_retries_across_connections(
  live_cart, independent_sessions, race
):
  from sqlalchemy import select

  from app.modules.commerce.models.order import Order, OrderItem
  from app.modules.commerce.models.payment import Payment
  from app.modules.distribution.models.library import LibraryItem

  uid, pid = live_cart

  def buy(db):
    order = checkout(db, uid, "retry-order")
    return order.id, payment.pay(db, uid, order.id, "retry-payment").transaction_id

  first, second = race(buy, buy)
  assert isinstance(first, tuple) and first == second
  oid, charge = first
  with independent_sessions() as db:
    assert db.scalars(select(Order.id).where(Order.user_id == uid)).all() == [oid]
    line = db.scalars(select(OrderItem.id).where(OrderItem.order_id == oid)).one()
    assert db.scalars(
      select(Payment.transaction_id).where(Payment.order_id == oid)
    ).all() == [charge]
    assert db.execute(
      select(LibraryItem.product_id, LibraryItem.order_item_id).where(
        LibraryItem.user_id == uid
      )
    ).all() == [(pid, line)]
    assert not read(db, uid).items
