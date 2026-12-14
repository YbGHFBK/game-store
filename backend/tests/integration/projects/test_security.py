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
