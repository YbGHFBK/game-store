from contextlib import contextmanager

import pytest
from sqlalchemy import event

from app.modules.catalog.models.product import Product
from app.modules.catalog.schemas.search import CatalogQuery
from app.modules.catalog.services.embeddings import refresh_embedding
from app.modules.catalog.services.product import public_catalog
from app.modules.catalog.services.similar_products import similar_products
from app.modules.commerce.models.order import Order, OrderItem
from app.modules.commerce.services.order import history


@contextmanager
def select_budget(db, maximum):
  connection = db.connection()
  calls = []

  def record(conn, cursor, stmt, parameters, context, executemany):
    if stmt.lstrip().upper().startswith("SELECT"):
      calls.append(stmt.splitlines()[0])

  event.listen(connection, "before_cursor_execute", record)
  try:
    yield
  finally:
    event.remove(connection, "before_cursor_execute", record)
  assert 0 < len(calls) <= maximum, calls


@pytest.mark.parametrize("size", [3, 60])
def test_similar_products_query_count(actor, db_session, size):
  owner, _ = actor("bench")
  products = [
    Product(
      owner_user_id=owner,
      title="Game",
      slug=f"game-{n}",
      description="City",
      product_type="game",
      status="published",
    )
    for n in range(size)
  ]
  db_session.add_all(products)
  db_session.flush()
  for product in products:
    refresh_embedding(db_session, product)
  ids = sorted(p.id for p in products)
  db_session.expunge_all()
  # Type, current embeddings, two feature projections, ranked rows and three relationships.
  with select_budget(db_session, 8):
    result = similar_products(db_session, ids[0], 10)
    assert [row.product.id for row in result] == ids[1:11]
  actual = []
  for page in [1, 2]:
    db_session.expunge_all()
    with select_budget(db_session, 4):
      results = public_catalog(
        db_session, CatalogQuery(sort="title", page=page, limit=2)
      )
      actual.extend(p.id for p in results)
  assert actual == ids[:4]


def test_customer_history_pages(shop, db_session):
  uid, _, (product, _, _), _ = shop
  orders = [
    Order(
      user_id=uid,
      idempotency_key=f"test-{n}",
      total_amount=10,
      items=[
        OrderItem(
          product_id=product.id,
          product_title="Snapshot",
          original_price=10,
          discount_percent=0,
          final_price=10,
        )
      ],
    )
    for n in range(12)
  ]
  db_session.add_all(orders)
  db_session.flush()
  expected = sorted((o.id for o in orders), reverse=True)
  result = []
  for offset in (0, 6):
    db_session.expunge_all()
    with select_budget(db_session, 2):
      rows = history(db_session, uid, offset, 6)
      assert all(o.items[0].product_title == "Snapshot" for o in rows)
      result.extend(o.id for o in rows)
  assert result == expected
