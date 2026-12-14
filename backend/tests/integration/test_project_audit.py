import pytest

from app.modules.identity.roles import UserRole
from app.modules.projects.services import membership
from app.modules.projects.types import RoleCode


def test_audit_history(client, actor, team):
  path, owner_id, owner, uid, user = team
  _, admin = actor("administrator", UserRole.ADMIN)
  history = path + "/audit-logs"
  assert client.get(history, headers=user).status_code == 403
  member = f"{path}/members/{uid}"
  assert (
    client.patch(
      member + "/permissions", headers=owner, json={"permissions": ["submit_review"]}
    ).status_code
    == 200
  )
  assert (
    client.patch(member + "/roles", headers=owner, json={"roles": []}).status_code
    == 200
  )
  events = client.get(history, headers=admin).json()
  assert [e["action"] for e in events] == [
    "roles.replaced",
    "permissions.replaced",
    "invitation.accepted",
    "invitation.created",
    "owner.joined",
  ]
  assert events[0]["details"] == {
    "target_user_id": uid,
    "before": ["developer"],
    "after": [],
  }
  assert events[0]["actor_user_id"] == owner_id
  assert client.get(history + "?limit=1&page=2", headers=owner).json() == events[1:2]
  assert (
    client.post(
      path + "/transfer-ownership", headers=owner, json={"new_owner_user_id": uid}
    ).status_code
    == 204
  )
  assert client.get(history, headers=owner).status_code == 403
  assert (
    client.get(history, headers=user).json()[0]["action"] == "ownership.transferred"
  )


def test_rollback_removes_event(client, team, db_session, monkeypatch):
  path, actor_id, owner, uid, _ = team
  history = path + "/audit-logs"
  before = client.get(history, headers=owner).json()
  original = membership.record

  def fail(*args, **kwargs):
    original(*args, **kwargs)
    db_session.flush()
    raise RuntimeError("Injected failure")

  monkeypatch.setattr(membership, "record", fail)
  with pytest.raises(RuntimeError, match="Injected failure"):
    membership.replace_roles(
      db_session, int(path.split("/")[-1]), actor_id, uid, {RoleCode.PUBLISHER}
    )
  assert client.get(history, headers=owner).json() == before
  assert client.get(path + "/members", headers=owner).json()[1]["roles"] == [
    "developer"
  ]
