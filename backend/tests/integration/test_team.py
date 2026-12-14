from app.modules.identity.roles import UserRole


def test_manage_team(client, team, actor, project):
  path, owner_id, owner, uid, user = team
  members = path + "/members"
  roles = f"{members}/{uid}/roles"
  _, outsider = actor("outside")
  _, admin = actor("global", UserRole.ADMIN)
  result = client.get(members, headers=user)
  assert result.status_code == 200
  assert [m["is_owner"] for m in result.json()] == [True, False]
  assert all(
    set(m) == {"user_id", "is_owner", "roles", "permissions", "joined_at"}
    for m in result.json()
  )
  assert client.get(members, headers=outsider).status_code == 403
  data = {"roles": ["developer", "publisher"]}
  for invalid in [user, outsider, admin]:
    assert client.patch(roles, headers=invalid, json=data).status_code == 403
    assert client.delete(f"{members}/{uid}", headers=invalid).status_code == 403
  assert (
    client.patch(roles, headers=owner, json={"roles": ["owner"]}).status_code == 422
  )
  assert (
    client.patch(f"{members}/{owner_id}/roles", headers=owner, json=data).status_code
    == 403
  )
  assert client.delete(f"{members}/{owner_id}", headers=owner).status_code == 403
  second, _, second_owner = project("second")
  assert (
    client.patch(
      f"/api/v1/projects/{second}/members/{uid}/roles", headers=second_owner, json=data
    ).status_code
    == 404
  )
  assert client.patch(roles, headers=owner, json=data).json()["roles"] == data["roles"]
  assert client.patch(path, headers=user, json={"price": "2.00"}).status_code == 200
  assert client.patch(roles, headers=owner, json={"roles": []}).json()["roles"] == []
  assert client.patch(path, headers=user, json={"price": "3.00"}).status_code == 403
  assert client.delete(f"{members}/{uid}", headers=owner).status_code == 204
  assert client.get(path, headers=user).status_code == 403
  assert client.get(members, headers=user).status_code == 403
  assert client.delete(f"{members}/{uid}", headers=owner).status_code == 404
