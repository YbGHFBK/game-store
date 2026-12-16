from decimal import Decimal

import pytest

from app.modules.catalog.models.product import Product
from app.modules.catalog.services.pricing import final_price


@pytest.mark.parametrize(
  ("amount", "discount", "expected"),
  [
    ("0", 0, "0.00"),
    ("1.01", 50, "0.51"),
    ("0.01", 50, "0.01"),
    ("199.99", 0, "199.99"),
    ("9999999999.99", 100, "0.00"),
    ("999.95", 10, "899.96"),
  ],
)
def test_final_price(amount, discount, expected):
  assert str(final_price(Decimal(amount), discount)) == expected


@pytest.mark.parametrize(("price", "discount"), [("1", -1), ("1", 101), ("-1", 100)])
def test_invalid_price(price, discount):
  with pytest.raises(ValueError):
    final_price(Decimal(price), discount)


def test_catalog_filters_use_payable_price(db_session, actor, client):
  uid, _ = actor("discounts")
  items = []
  for slug, price, discount in [("one", "1.01", 50), ("two", "0.70", 0)]:
    item = Product(
      owner_user_id=uid,
      title=slug,
      slug=slug,
      product_type="game",
      status="published",
      price=Decimal(price),
      discount_percent=discount,
    )
    db_session.add(item)
    items.append(item)
  db_session.commit()
  url = "/api/v1/products"
  assert [i["final_price"] for i in client.get(url + "?sort=price_asc").json()] == [
    "0.51",
    "0.70",
  ]
  assert len(client.get(url + "?min_price=0.51&max_price=0.51").json()) == 1
  assert not client.get(url + "?max_price=0.50").json()
  assert client.get(url + "?sort=price_desc").json()[0]["slug"] == "two"


def test_price_grant_preserves_publication(
  team, actor, client, ready_card, approved_build
):
  from app.modules.identity.roles import UserRole

  path, _, owner, uid, user = team
  _, admin = actor("moderator", UserRole.ADMIN)
  assert client.patch(path, headers=owner, json=ready_card).status_code == 200
  approved_build(path, admin)
  assert client.post(path + "/submit-review", headers=owner).status_code == 200
  assert (
    client.post(
      path.replace("/projects/", "/admin/products/") + "/publish", headers=admin
    ).status_code
    == 200
  )
  member = f"{path}/members/{uid}"
  assert (
    client.patch(member + "/roles", headers=owner, json={"roles": []}).status_code
    == 200
  )
  assert (
    client.patch(
      member + "/permissions", headers=owner, json={"permissions": ["manage_prices"]}
    ).status_code
    == 200
  )
  assert client.patch(path, headers=user, json={"title": "New"}).status_code == 403
  assert (
    client.patch(path, headers=user, json={"price": "3.50"}).json()["status"]
    == "published"
  )
  assert (
    client.patch(path, headers=owner, json={"discount_percent": 50}).json()["status"]
    == "published"
  )
  assert (
    client.get(path.replace("/projects/", "/products/")).json()["final_price"] == "1.75"
  )
