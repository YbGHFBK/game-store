from hashlib import sha256

from app.core.config import get_settings
from app.modules.identity.roles import UserRole


def test_upload_permissions(
  client, team, actor, project, ready_card, build_data, tmp_path
):
  path, _, owner, uid, user = team
  _, admin = actor("moderator", UserRole.ADMIN)
  other, _, other_owner = project("other")
  base = path.replace("/projects/", "/admin/products/")
  files = path + "/files"
  data = {"version": "1.0", "platform": "Windows"}

  def send(headers, body=data):
    return client.post(
      files, headers=headers, data=body, files={"file": ("../../bad.zip", build_data)}
    )

  assert send(other_owner).status_code == 403
  assert client.patch(path, headers=owner, json=ready_card).status_code == 200
  assert client.post(path + "/submit-review", headers=owner).status_code == 200
  assert client.post(base + "/publish", headers=admin).status_code == 409
  assert send(user, {**data, "version": "../bad"}).status_code == 422
  first = send(user)
  assert first.status_code == 201, first.text
  item = first.json()
  assert not item["is_active"] and "file_path" not in item
  assert item["checksum_sha256"] == sha256(build_data).hexdigest()
  assert item["platform"] == "windows" and item["file_size"] == len(build_data)
  assert send(user).status_code == 409
  assert len(list((tmp_path / "builds").iterdir())) == 1
  assert (
    client.patch(
      f"{path}/members/{uid}/roles", headers=owner, json={"roles": []}
    ).status_code
    == 200
  )
  assert send(user).status_code == 403
  assert client.post(path + "/submit-review", headers=owner).status_code == 200
  assert client.post(base + "/publish", headers=admin).status_code == 409
  url = f"/api/v1/admin/files/{item['id']}"
  project_url = f"{files}/{item['id']}"
  active = {"is_active": True}
  off = {"is_active": False}
  assert client.patch(url, headers=owner, json=active).status_code == 403
  assert client.patch(project_url, headers=owner, json=active).status_code == 403
  assert (
    client.patch(
      f"/api/v1/projects/{other}/files/{item['id']}", headers=other_owner, json=off
    ).status_code
    == 404
  )
  assert client.patch(url, headers=admin, json=active).json()["is_active"]
  assert client.post(base + "/publish", headers=admin).status_code == 200
  assert client.patch(project_url, headers=owner, json=off).status_code == 200
  assert client.get(path, headers=owner).json()["status"] == "draft"
  assert len(client.get(files, headers=owner).json()) == 1
  assert not client.get(base + "/files", headers=admin).json()[0]["is_active"]


def test_build_size_and_integrity(
  team, actor, client, build_data, tmp_path, monkeypatch
):
  path, _, owner, _, _ = team
  _, admin = actor("moderator", UserRole.ADMIN)

  def send(raw):
    return client.post(
      path + "/files",
      headers=owner,
      files={"file": ("demo.zip", raw)},
      data={"platform": "linux", "version": "2"},
    )

  assert send(b"bad").status_code == 415
  item = send(build_data).json()
  next((tmp_path / "builds").iterdir()).write_bytes(b"bad")
  assert (
    client.patch(
      f"/api/v1/admin/files/{item['id']}", headers=admin, json={"is_active": True}
    ).status_code
    == 409
  )
  monkeypatch.setattr(get_settings(), "max_build_bytes", 5)
  assert send(build_data).status_code == 413
  assert len(list((tmp_path / "builds").iterdir())) == 1
