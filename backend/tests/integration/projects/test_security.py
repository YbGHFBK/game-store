def test_wrong_project_id(client, project, team):
  path, _, owner, uid, user = team
  second, _, second_owner = project("separate")
  other = f"/api/v1/projects/{second}"
  assert client.get(other, headers=user).status_code == 403
  assert client.patch(other, headers=owner, json={"title": "Wrong"}).status_code == 403
  assert (
    client.patch(
      path, headers=owner, json={"product_id": second, "title": "Wrong"}
    ).status_code
    == 422
  )
  assert (
    client.patch(
      f"{other}/members/{uid}/permissions",
      headers=second_owner,
      json={"permissions": ["submit_review"]},
    ).status_code
    == 404
  )
  assert client.get(other + "/audit-logs", headers=owner).status_code == 403
  assert (
    client.post(
      other + "/transfer-ownership",
      headers=second_owner,
      json={"new_owner_user_id": uid},
    ).status_code
    == 404
  )
  assert client.get(other, headers=second_owner).json()["title"] == "separate"


def test_live_revocation_with_same_token(client, team):
  path, _, owner, uid, user = team
  grants = f"{path}/members/{uid}/permissions"
  roles = f"{path}/members/{uid}/roles"
  assert (
    client.patch(
      grants, headers=owner, json={"permissions": ["manage_discounts"]}
    ).status_code
    == 200
  )
  assert (
    client.patch(
      path, headers=user, json={"title": "Allowed", "discount_percent": 10}
    ).status_code
    == 200
  )
  assert (
    client.patch(grants, headers=owner, json={"permissions": []}).status_code == 200
  )
  assert (
    client.patch(
      path, headers=user, json={"title": "Blocked", "discount_percent": 0}
    ).status_code
    == 403
  )
  assert client.patch(roles, headers=owner, json={"roles": []}).status_code == 200
  assert client.patch(path, headers=user, json={"title": "Blocked"}).status_code == 403
  card = client.get(path, headers=owner).json()
  assert card["title"] == "Allowed" and card["discount_percent"] == 10


def test_actor_injection_and_self_promotion(team, client):
  path, owner_id, owner, uid, user = team
  member = f"{path}/members/{uid}"
  assert (
    client.patch(
      member + "/roles", headers=owner, json={"roles": ["owner"]}
    ).status_code
    == 422
  )
  assert (
    client.patch(
      member + "/roles",
      headers=user,
      json={"roles": ["publisher"], "actor_id": owner_id},
    ).status_code
    == 422
  )
  assert (
    client.patch(
      member + "/permissions", headers=user, json={"permissions": ["manage_members"]}
    ).status_code
    == 403
  )
  assert (
    client.post(
      path + "/transfer-ownership",
      headers=user,
      json={"new_owner_user_id": uid, "actor_id": owner_id},
    ).status_code
    == 422
  )
  assert (
    client.patch(path, headers=user, json={"status": "published"}).status_code == 422
  )
  assert client.get(path, headers=user).json()["owner_user_id"] == owner_id
