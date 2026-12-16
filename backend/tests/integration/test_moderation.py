from app.modules.identity.roles import UserRole


def test_review_cycle(team, actor, client, ready_card, approved_build):
  path, _, owner, _, developer = team
  _, admin = actor("moderator", UserRole.ADMIN)
  base = path.replace("/projects/", "/admin/products/")
  submit = path + "/submit-review"
  approved_build(path, admin)
  assert client.post(submit, headers=owner).status_code == 409
  assert client.patch(path, headers=developer, json=ready_card).status_code == 200
  assert client.post(submit, headers=owner).json()["status"] == "pending_review"
  assert client.post(submit, headers=owner).status_code == 409
  assert (
    client.post(base + "/reject", headers=admin, json={"reason": "  "}).status_code
    == 422
  )
  rejected = client.post(
    base + "/reject", headers=admin, json={"reason": "Add details"}
  ).json()
  assert (
    rejected["status"] == "rejected" and rejected["moderation_reason"] == "Add details"
  )
  assert (
    client.patch(
      path, headers=developer, json={"description": "Detailed city game"}
    ).status_code
    == 200
  )
  assert client.post(submit, headers=owner).json()["moderation_reason"] is None
  assert client.post(base + "/publish", headers=admin).json()["status"] == "published"
  assert (
    client.patch(path, headers=developer, json={"title": "Revised"}).json()["status"]
    == "draft"
  )
  assert client.post(path + "/archive", headers=owner).json()["status"] == "archived"
  assert client.post(submit, headers=owner).status_code == 409


def test_only_authorized_review(team, actor, client, ready_card, approved_build):
  path, _, owner, uid, user = team
  _, admin = actor("admin", UserRole.ADMIN)
  publish = path.replace("/projects/", "/admin/products/") + "/publish"
  approved_build(path, admin)
  assert client.post(publish, headers=admin).status_code == 409
  assert client.post(path + "/archive", headers=user).status_code == 403
  assert client.post(path + "/submit-review", headers=user).status_code == 403
  assert client.patch(path, headers=owner, json=ready_card).status_code == 200
  assert (
    client.patch(
      f"{path}/members/{uid}/permissions",
      headers=owner,
      json={"permissions": ["submit_review"]},
    ).status_code
    == 200
  )
  assert client.post(path + "/submit-review", headers=user).status_code == 200
  assert client.post(publish, headers=owner).status_code == 403
  assert client.post(publish, headers=admin).status_code == 200
  assert client.post(publish, headers=admin).status_code == 409
