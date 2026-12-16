URL = "/api/v1/cart"


def test_personal_cart(shop, client, actor, db_session):
  _, headers, (a, b, c), add = shop
  _, other = actor("other")
  assert client.get(URL).status_code == 401
  assert client.get(URL, headers=headers).json()["items"] == []
  assert (
    client.post(
      URL + "/items", headers=headers, json={"product_id": a.id, "price": 0}
    ).status_code
    == 422
  )
  assert add(a).status_code == 201
  assert add(a).status_code == 409
  assert add(b).json()["total_amount"] == "1.52"
  assert client.delete(f"{URL}/items/{a.id}", headers=other).status_code == 404
  assert client.delete(URL, headers=other).status_code == 204
  a.status = "archived"
  b.price = "4.00"
  c.status = "draft"
  db_session.commit()
  assert add(c).status_code == 404
  result = client.get(URL, headers=headers).json()
  assert result["total_amount"] == "2.00"
  assert result["items"][0]["available"] is False
  assert client.delete(f"{URL}/items/{a.id}", headers=headers).status_code == 204
  assert client.delete(URL, headers=headers).status_code == 204
  assert client.get(URL, headers=headers).json()["total_amount"] == "0.00"
