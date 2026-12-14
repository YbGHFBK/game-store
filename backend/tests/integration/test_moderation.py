from app.modules.identity.roles import UserRole


def test_review_cycle(team, actor, client, ready_card):
  path, _, owner, _, developer = team
  _, admin = actor("moderator", UserRole.ADMIN)
  base = path.replace("/projects/", "/admin/products/")
  submit = path + "/submit-review"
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
