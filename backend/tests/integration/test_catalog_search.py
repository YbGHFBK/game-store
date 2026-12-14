from app.modules.catalog.models.product import Product
from app.modules.catalog.models.reference import Category
from app.modules.catalog.types import ProductStatus

URL = "/api/v1/products"


def test_public_listing(client, actor, db_session):
  uid, _ = actor("writer")
  category = Category(name="Puzzle", slug="puzzle")

  def make(title, price, status="published", kind="game"):
    item = Product(
      owner_user_id=uid,
      title=title,
      slug=title.lower().replace("%", "percent").replace("_", "-"),
      product_type=kind,
      price=price,
      status=ProductStatus(status),
      categories=[category],
    )
    db_session.add(item)
    db_session.flush()
    return item

  alpha = make("Alpha", 10)
  beta = make("Beta", 10)
  make("Calculator", 12, kind="software")
  make("Sale%", 0)
  hidden = [
    make(status, 1, status)
    for status in ("draft", "rejected", "pending_review", "archived")
  ]
  db_session.commit()
  for item in hidden:
    assert client.get(f"{URL}/{item.id}").status_code == 404
  card = client.get(f"{URL}/{alpha.id}").json()
  assert "owner_user_id" not in card and "moderation_reason" not in card
  assert card["category_ids"] == [category.id]

  def ids(**params):
    response = client.get(URL, params=params)
    assert response.status_code == 200, response.text
    return [item["id"] for item in response.json()]

  assert len(ids()) == 4
  filters = {
    "search": "A",
    "product_type": "game",
    "category": "puzzle",
    "min_price": "10",
    "max_price": "10",
    "sort": "price_desc",
    "limit": 1,
  }
  assert ids(**filters) == [alpha.id]
  assert ids(page=2, **filters) == [beta.id]
  assert ids(page=3, **filters) == []
  assert ids(category="other") == []
  assert len(ids(search="%")) == 1
  assert ids(sort="price_asc") == [
    ids(search="%")[0],
    alpha.id,
    beta.id,
    ids(product_type="software")[0],
  ]
  for query in (
    "limit=101",
    "page=0",
    "min_price=2&max_price=1",
    "sort=bad",
    "product_type=unknown",
  ):
    assert client.get(URL + "?" + query).status_code == 422
