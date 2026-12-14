from app.modules.identity.roles import UserRole
from app.modules.projects.repositories.membership import MembershipRepository
from app.modules.projects.types import RoleCode


def test_per_field_permissions_and_isolation(client, db_session, project, actor):
  pid, _, owner = project()
  other, _, _ = project("other")
  uid, developer = actor("developer")
  _, admin = actor("admin", UserRole.ADMIN)
  repo = MembershipRepository(db_session)
  member = repo.add(pid, uid, repo.roles({RoleCode.DEVELOPER}))
  db_session.commit()
  path = f"/api/v1/projects/{pid}"

  def edit(headers, **data):
    return client.patch(path, headers=headers, json=data)

  assert edit(developer, title="Edited").status_code == 200
  assert edit(developer, title="Blocked", price="9.99").status_code == 403
  assert client.get(path, headers=owner).json()["title"] == "Edited"
  assert edit(developer, discount_percent=10).status_code == 403
  assert edit(developer, owner_user_id=uid).status_code == 422
  assert edit(admin, title="Blocked").status_code == 403
  assert (
    client.patch(
      f"/api/v1/projects/{other}", headers=developer, json={"title": "Wrong"}
    ).status_code
    == 403
  )
  member.roles = repo.roles(set(RoleCode))
  db_session.commit()
  values = {
    "price": "4.99",
    "discount_percent": 10,
    "requirements": [{"platform": "PC", "requirement_type": "minimum"}],
  }
  assert edit(developer, **values).status_code == 200
  assert edit(developer, **values).status_code == 200
  member.roles = []
  db_session.commit()
  assert edit(developer, title="Again").status_code == 403
  assert edit(owner, price="6.50").status_code == 200


def test_price_and_discount_are_independent(team, client):
  path, _, owner, uid, user = team
  grants = f"{path}/members/{uid}/permissions"
  for allowed, denied, permission in (
    ("price", "discount_percent", "manage_prices"),
    ("discount_percent", "price", "manage_discounts"),
  ):
    assert (
      client.patch(
        grants, headers=owner, json={"permissions": [permission]}
      ).status_code
      == 200
    )
    assert client.patch(path, headers=user, json={allowed: 10}).status_code == 200
    assert client.patch(path, headers=user, json={denied: 50}).status_code == 403
    assert (
      client.patch(path, headers=user, json={denied: 50, allowed: 50}).status_code
      == 403
    )
    assert str(client.get(path, headers=user).json()[allowed]) in {"10", "10.00"}
