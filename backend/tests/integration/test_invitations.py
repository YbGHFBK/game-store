from datetime import UTC, datetime, timedelta

from app.modules.projects.models.invitation import Invitation
from app.modules.projects.repositories.membership import MembershipRepository

INBOX = "/api/v1/invitations"


def test_accept_and_isolation(client, project, actor, db_session):
  pid, owner_id, owner = project()
  uid, target = actor("invited")
  _, other = actor("stranger")
  path = f"/api/v1/projects/{pid}/invitations"
  data = {"invited_user_id": uid, "roles": ["developer", "publisher"]}
  assert client.post(path, headers=other, json=data).status_code == 403
  assert (
    client.post(path, headers=owner, json={"invited_user_id": owner_id}).status_code
    == 409
  )
  assert (
    client.post(path, headers=owner, json={"invited_user_id": 2147483647}).status_code
    == 404
  )
  assert (
    client.post(path, headers=owner, json={**data, "roles": ["owner"]}).status_code
    == 422
  )
  response = client.post(path, headers=owner, json=data)
  assert response.status_code == 201
  assert client.post(path, headers=owner, json=data).status_code == 409
  assert client.get(path, headers=owner).json() == [response.json()]
  assert client.get(path, headers=target).status_code == 403
  assert client.get(INBOX, headers=target).json() == [response.json()]
  assert not client.get(INBOX, headers=other).json()
  url = f"{INBOX}/{response.json()['id']}"
  assert client.post(url + "/accept", headers=other).status_code == 403
  assert client.post(url + "/decline", headers=other).status_code == 403
  assert client.delete(url, headers=target).status_code == 403
  assert client.post(url + "/accept", headers=target).json()["status"] == "accepted"
  assert client.post(url + "/accept", headers=target).status_code == 409
  assert client.delete(url, headers=owner).status_code == 409
  assert client.post(path, headers=owner, json=data).status_code == 409
  member = MembershipRepository(db_session).get(pid, uid)
  assert [role.code for role in member.roles] == data["roles"]


def test_expiry_decline_and_revoke(client, project, actor, db_session):
  pid, _, owner = project()
  uid, target = actor("invited")

  def invite():
    response = client.post(
      f"/api/v1/projects/{pid}/invitations",
      headers=owner,
      json={"invited_user_id": uid},
    )
    assert response.status_code == 201
    return response.json()["id"]

  iid = invite()
  item = db_session.get(Invitation, iid)
  item.expires_at = datetime.now(UTC) - timedelta(seconds=5)
  db_session.commit()
  assert client.get(INBOX, headers=target).json()[0]["status"] == "expired"
  assert client.post(f"{INBOX}/{iid}/accept", headers=target).status_code == 409
  url = f"{INBOX}/{invite()}"
  assert client.post(url + "/decline", headers=target).json()["status"] == "declined"
  assert client.post(url + "/accept", headers=target).status_code == 409
  url = f"{INBOX}/{invite()}"
  assert client.delete(url, headers=owner).status_code == 204
  assert client.post(url + "/accept", headers=target).status_code == 409
  assert MembershipRepository(db_session).get(pid, uid) is None
