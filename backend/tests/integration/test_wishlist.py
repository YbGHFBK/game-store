URL = "/api/v1/wishlist"


def test_wishlist(shop, actor, client, db_session):
  _, headers, (a, b, _), _ = shop
  _, other = actor("second")

  def add(item):
    return client.post(URL + "/items", headers=headers, json={"product_id": item.id})

  assert client.get(URL).status_code == 401
  assert add(a).json()["final_price"] == "0.51"
  assert add(a).status_code == 409
  assert client.get(URL, headers=other).json() == []
  path = f"{URL}/items/{a.id}"
  assert client.delete(path, headers=other).status_code == 404
  a.status = "draft"
  b.status = "archived"
  db_session.commit()
  assert add(b).status_code == 404
  entry = client.get(URL, headers=headers).json()[0]
  assert not entry["available"] and entry["title"] is None
  assert client.delete(path, headers=headers).status_code == 204
  assert client.get(URL, headers=headers).json() == []
