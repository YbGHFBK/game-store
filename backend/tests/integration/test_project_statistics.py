from app.modules.catalog.models.product import Product
from app.modules.commerce.services.cart import add
from app.modules.commerce.services.order import checkout
from app.modules.commerce.services.payment import pay


def test_project_isolation(client, team, project, actor, db_session):
  path, _, owner, uid, developer = team
  first = int(path.split("/")[-1])
  second, _, partner = project("other")
  buyer, _ = actor("customer")
  for pid, price in [(first, "3.01"), (second, "100.00")]:
    product = db_session.get(Product, pid)
    product.status = "published"
    product.price = price
    product.discount_percent = 50
  db_session.commit()
  for pid in (first, second):
    add(db_session, buyer, pid)
  order = checkout(db_session, buyer, "mixed")
  route = path + "/statistics"
  other = f"/api/v1/projects/{second}/statistics"
  assert client.get(route, headers=owner).json()["order_count"] == 0
  payment = pay(db_session, buyer, order.id, "mixed")
  first_stats = {"revenue": "1.51", "order_count": 1, "currency": "BYN"}
  assert client.get(route, headers=owner).json() == first_stats
  assert (
    client.get(
      route, headers=owner, params={"end": payment.completed_at.isoformat()}
    ).json()["order_count"]
    == 0
  )
  assert client.get(other, headers=partner).json()["revenue"] == "50.00"
  assert client.get(other, headers=owner).status_code == 403
  assert client.get(route, headers=partner).status_code == 403
  assert client.get(route, headers=developer).status_code == 403
  grants = f"{path}/members/{uid}/permissions"
  assert (
    client.patch(
      grants, headers=owner, json={"permissions": ["view_sales"]}
    ).status_code
    == 200
  )
  assert client.get(route, headers=developer).json() == first_stats
  assert client.get(other, headers=developer).status_code == 403
  assert (
    client.patch(grants, headers=owner, json={"permissions": []}).status_code == 200
  )
  assert client.get(route, headers=developer).status_code == 403
  assert (
    client.get(route, headers=owner, params={"product_id": second}).status_code == 422
  )
