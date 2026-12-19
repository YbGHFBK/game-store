from io import BytesIO

import pytest
from PIL import Image

from app.core.config import get_settings
from app.modules.catalog.services.image_storage import MAX_BYTES
from app.modules.identity.roles import UserRole


@pytest.fixture
def storage(tmp_path, monkeypatch):
  monkeypatch.setattr(get_settings(), "storage_root", tmp_path)
  return tmp_path / "images"


def picture(fmt="PNG"):
  out = BytesIO()
  Image.new("RGB", (10, 10), "red").save(out, format=fmt)
  return out.getvalue()


def test_image_lifecycle(
  client, team, actor, storage, ready_card, project, approved_build
):
  path, _, owner, _, developer = team
  _, admin = actor("moderator", UserRole.ADMIN)
  other, _, other_owner = project("separate")
  base = path.replace("/projects/", "/admin/products/")
  files = {"file": ("../../untrusted.png", picture(), "image/png")}
  assert (
    client.post(path + "/images", files=files, headers=other_owner).status_code == 403
  )
  response = client.post(
    path + "/images",
    files=files,
    headers=developer,
    data={"image_type": "cover", "sort_order": 2},
  )
  assert response.status_code == 201, response.text
  image = response.json()
  assert image["url"] is None and "file_path" not in image
  assert len(list(storage.glob("*.png"))) == 1
  assert not (storage / "untrusted.png").exists()
  iid = image["id"]
  preview = f"{path}/images/{iid}"
  admin_preview = f"{base}/images/{iid}"
  assert client.get(preview).status_code == 401
  assert client.get(preview, headers=other_owner).status_code == 403
  assert client.get(admin_preview, headers=owner).status_code == 403
  assert client.get(preview, headers=developer).status_code == 200
  check = client.get(admin_preview, headers=admin)
  assert check.status_code == 200 and check.headers["content-type"] == "image/png"
  assert "no-store" in check.headers["cache-control"]
  assert (
    client.get(
      f"/api/v1/projects/{other}/images/{iid}", headers=other_owner
    ).status_code
    == 404
  )
  assert (
    client.delete(
      f"/api/v1/projects/{other}/images/{iid}", headers=other_owner
    ).status_code
    == 404
  )
  public = path.replace("/projects/", "/products/")
  url = f"{public}/images/{iid}"
  assert client.get(url).status_code == 404
  assert client.patch(path, headers=owner, json=ready_card).status_code == 200
  approved_build(path, admin)
  assert client.post(path + "/submit-review", headers=owner).status_code == 200
  assert client.post(base + "/publish", headers=admin).status_code == 200
  assert client.get(public).json()["images"][0]["url"] == url
  assert client.get(url).headers["content-type"] == "image/png"
  assert client.delete(f"{path}/images/{iid}", headers=developer).status_code == 204
  assert not list(storage.iterdir())
  assert client.get(url).status_code == 404
  assert client.get(path, headers=owner).json()["status"] == "draft"
  response = client.post(
    base + "/images",
    files={"file": ("a.jpg", picture("JPEG"), "image/jpeg")},
    headers=admin,
  )
  assert response.status_code == 201
  assert (
    client.delete(
      f"/api/v1/admin/images/{response.json()['id']}", headers=admin
    ).status_code
    == 204
  )
  assert not list(storage.iterdir())


def test_invalid_images(client, team, storage):
  path, _, owner, _, _ = team
  for mime, raw, code in [
    ("image/png", b"invalid", 415),
    ("image/jpeg", picture(), 415),
    ("image/png", picture()[:20], 415),
    ("text/html", picture(), 415),
    ("image/png", b"x" * (MAX_BYTES + 1), 413),
  ]:
    response = client.post(
      path + "/images", files={"file": ("a.png", raw, mime)}, headers=owner
    )
    assert response.status_code == code
  assert not storage.exists()


def test_failed_image_commit_removes_file(
  client, team, db_session, storage, monkeypatch
):
  path, _, owner, _, _ = team

  def fail():
    raise RuntimeError("Injected failure")

  monkeypatch.setattr(db_session, "commit", fail)
  response = client.post(
    path + "/images",
    files={"file": ("cover.png", picture(), "image/png")},
    headers=owner,
  )
  assert response.status_code == 500
  assert response.json() == {"detail": "Internal server error"}
  assert response.headers["x-request-id"]

  assert not list(storage.iterdir())
