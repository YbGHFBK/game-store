from sqlalchemy import select

from app.modules.projects.models.membership import Member, member_permissions
from app.modules.projects.types import PermissionCode


def test_replace_grants_and_role_union(client, team, project, db_session):
  path, owner_id, owner, uid, user = team
  member = f"{path}/members/{uid}"
  me = path + "/permissions/me"
  grants = member + "/permissions"

  def replace(*codes, headers=owner):
    return client.patch(grants, headers=headers, json={"permissions": codes})

  def permissions():
    return client.get(me, headers=user).json()["permissions"]

  assert client.get(me).status_code == 401
  assert set(client.get(me, headers=owner).json()["permissions"]) == set(PermissionCode)
  assert "manage_prices" not in permissions()
  assert replace("manage_prices", headers=user).status_code == 403
  assert replace("manage_members").status_code == 403
  assert replace("nonexistent").status_code == 422
  assert (
    client.patch(
      f"{path}/members/{owner_id}/permissions", headers=owner, json={"permissions": []}
    ).status_code
    == 403
  )
  assert replace("manage_prices", "edit_metadata").status_code == 200
  assert "manage_prices" in permissions()
  assert permissions().count("edit_metadata") == 1
  assert client.patch(path, headers=user, json={"price": "4.90"}).status_code == 200
  assert replace().json()["permissions"] == []
  assert "edit_metadata" in permissions()
  assert "manage_prices" not in permissions()
  assert client.patch(path, headers=user, json={"price": "0"}).status_code == 403
  assert replace("manage_prices").status_code == 200
  assert (
    client.patch(member + "/roles", headers=owner, json={"roles": []}).status_code
    == 200
  )
  assert permissions() == ["manage_prices"]
  other, _, other_owner = project("other")
  assert (
    client.get(f"/api/v1/projects/{other}/permissions/me", headers=user).status_code
    == 403
  )
  assert replace("upload_builds", headers=other_owner).status_code == 403
  member_id = db_session.scalar(
    select(member_permissions.c.member_id)
    .join(Member, Member.id == member_permissions.c.member_id)
    .where(Member.user_id == uid)
  )
  assert member_id is not None
  assert client.delete(member, headers=owner).status_code == 204
  assert client.get(me, headers=user).status_code == 403
  assert not db_session.execute(
    select(member_permissions).where(member_permissions.c.member_id == member_id)
  ).all()


def test_blocked_member_loses_access(client, team, db_session):
  path, _, _, uid, user = team
  from app.modules.identity.models.user import User

  account = db_session.get(User, uid)
  account.is_active = False
  db_session.commit()
  assert client.get(path + "/permissions/me", headers=user).status_code == 401
  assert client.patch(path, headers=user, json={"title": "New"}).status_code == 401
