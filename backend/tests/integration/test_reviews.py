from app.modules.catalog.models.review import Review
from app.modules.commerce.services.order import checkout
from app.modules.commerce.services.payment import pay
from app.modules.identity.roles import UserRole

URL = "/api/v1/products"


def test_reviews(shop, actor, client, db_session):
  uid, headers, (a, _, _), add = shop
  _, other = actor("second")
  _, admin = actor("moderator", UserRole.ADMIN)
  card = f"{URL}/{a.id}"
  url = card + "/reviews"
  data = {"rating": 5, "content": " Great "}
  assert client.post(url, headers=headers, json=data).status_code == 403
  add(a)
  pay(db_session, uid, checkout(db_session, uid, "order").id, "pay")
  for rating in [0, 6, True, 3.5]:
    assert (
      client.post(url, headers=headers, json={**data, "rating": rating}).status_code
      == 422
    )
  review = client.post(url, headers=headers, json=data).json()
  assert review["content"] == "Great"
  assert client.post(url, headers=headers, json=data).status_code == 409
  path = f"/api/v1/reviews/{review['id']}"
  assert client.patch(path, headers=other, json=data).status_code == 404
  assert client.delete(path, headers=other).status_code == 404
  assert client.patch(path, headers=headers, json={"rating": 4}).json()["rating"] == 4
  assert client.get(card).json()["average_rating"] == "4.00"
  moderate = f"/api/v1/admin/reviews/{review['id']}"
  assert (
    client.patch(moderate, headers=headers, json={"is_visible": False}).status_code
    == 403
  )
  assert (
    client.patch(moderate, headers=admin, json={"is_visible": False}).status_code == 200
  )
  assert (
    client.patch(path, headers=headers, json={"content": "Updated"}).json()[
      "is_visible"
    ]
    is False
  )
  assert client.get(url).json() == [] and client.get(card).json()["review_count"] == 0
  assert client.get(card).json()["average_rating"] is None
  hidden = client.get("/api/v1/admin/reviews?is_visible=false", headers=admin).json()
  assert [entry["id"] for entry in hidden] == [review["id"]]
  assert client.get("/api/v1/admin/reviews?is_visible=true", headers=admin).json() == []
  assert (
    client.patch(moderate, headers=admin, json={"is_visible": True}).status_code == 200
  )
  assert client.get(url).json()[0]["content"] == "Updated"
  assert client.delete(path, headers=headers).status_code == 204
  assert client.get(url).json() == []


def test_weighted_rating(shop, actor, client, db_session):
  _, _, (a, b, c), _ = shop

  def ranked():
    return client.get(URL + "?sort=rating").json()

  assert [x["id"] for x in ranked()] == [a.id, b.id, c.id]
  for n in range(6):
    uid, _ = actor(f"voter{n}")
    for product, score, count in [(a, 5, 1), (b, 4, 5), (c, 1, 6)]:
      if n < count:
        db_session.add(
          Review(user_id=uid, product_id=product.id, rating=score, content="Review")
        )
  db_session.commit()
  assert [(x["id"], x["average_rating"], x["review_count"]) for x in ranked()] == [
    (b.id, "4.00", 5),
    (a.id, "5.00", 1),
    (c.id, "1.00", 6),
  ]
  c.status = "archived"
  db_session.commit()
  assert [x["id"] for x in ranked()] == [a.id, b.id]


def test_unrated_product_uses_visible_catalog_mean(shop, actor, client, db_session):
  _, _, (unrated, low, high), _ = shop
  uid, _ = actor("reader")
  _, admin = actor("moderator", UserRole.ADMIN)
  hidden = Review(user_id=uid, product_id=high.id, rating=5, content="Highest")
  db_session.add_all(
    [hidden, Review(user_id=uid, product_id=low.id, rating=1, content="Lowest")]
  )
  db_session.commit()

  def ranked():
    return client.get(URL + "?sort=rating").json()

  assert [p["id"] for p in ranked()] == [high.id, unrated.id, low.id]
  assert client.get(URL + "?sort=rating&page=2&limit=1").json()[0]["id"] == unrated.id
  assert (
    client.patch(
      f"/api/v1/admin/reviews/{hidden.id}", headers=admin, json={"is_visible": False}
    ).status_code
    == 200
  )
  assert [p["id"] for p in ranked()] == [unrated.id, low.id, high.id]
  assert ranked()[0]["average_rating"] is None
