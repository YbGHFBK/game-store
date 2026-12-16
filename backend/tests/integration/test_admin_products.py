from app.modules.catalog.repositories.product import ProductRepository
from app.modules.catalog.schemas.product import ProductCreate
from app.modules.identity.roles import UserRole

URL = "/api/v1/admin/products"


def test_admin_products(db_session, client, actor):
  uid, user = actor("writer")
  _, admin = actor("manager", UserRole.ADMIN)
  item = ProductRepository(db_session).create(
    uid, ProductCreate(title="Game", slug="demo", product_type="game")
  )
  db_session.commit()
  path = f"{URL}/{item.id}"
  assert client.get(URL).status_code == 401
  assert client.get(URL, headers=user).status_code == 403
  assert client.patch(path, headers=user, json={"price": "3"}).status_code == 403
  assert client.post(path + "/archive", headers=user).status_code == 403
  assert client.get(URL + "?status=draft", headers=admin).json()[0]["id"] == item.id
  assert (
    client.patch(path, headers=admin, json={"status": "published"}).status_code == 422
  )
  assert (
    client.patch(path, headers=admin, json={"owner_user_id": uid}).status_code == 422
  )
  assert (
    client.patch(path, headers=admin, json={"category_ids": [-1]}).status_code == 422
  )
  assert (
    client.patch(path, headers=admin, json={"price": "2.50"}).json()["price"] == "2.50"
  )
  assert client.post(path + "/archive", headers=admin).json()["status"] == "archived"
  assert client.get(path, headers=admin).json()["owner_user_id"] == uid
  assert client.patch(path, headers=admin, json={"price": "4"}).status_code == 409
  assert client.get(URL + "/-1", headers=admin).status_code == 404
