from sqlalchemy import select

from app.modules.distribution.models.download_log import DownloadLog
from app.modules.distribution.models.product_file import ProductFile
from app.modules.identity.roles import UserRole


def test_private_downloads(
  client, actor, team, ready_card, approved_build, build_data, db_session, tmp_path
):
  path, _, owner, _, developer = team
  pid = int(path.split("/")[-1])
  _, admin = actor("moderator", UserRole.ADMIN)
  uid, buyer = actor("buyer")
  assert client.patch(path, headers=owner, json=ready_card).status_code == 200
  first = approved_build(path, admin)
  assert client.post(path + "/submit-review", headers=owner).status_code == 200
  assert (
    client.post(f"/api/v1/admin/products/{pid}/publish", headers=admin).status_code
    == 200
  )
  fid = first["id"]
  url = f"/api/v1/downloads/{fid}"
  library = f"/api/v1/library/{pid}/files"

  def logs():
    return list(
      db_session.scalars(select(DownloadLog).where(DownloadLog.product_file_id == fid))
    )

  assert client.get(url).status_code == 401
  assert client.get(library).status_code == 401
  for user in (buyer, admin, owner, developer):
    assert client.get(url, headers=user).status_code == 403
    assert client.get(library, headers=user).status_code == 403
  assert not logs()
  assert (
    client.post(
      "/api/v1/cart/items", headers=buyer, json={"product_id": pid}
    ).status_code
    == 201
  )
  oid = client.post(
    "/api/v1/orders", headers=buyer, json={"idempotency_key": "checkout"}
  ).json()["id"]
  assert (
    client.post(
      f"/api/v1/orders/{oid}/payments",
      headers=buyer,
      json={"idempotency_key": "payment"},
    ).json()["status"]
    == "succeeded"
  )
  assert client.get(library, headers=buyer).json() == [first]
  assert client.get(library + "?platform=Linux", headers=buyer).json() == []
  second = client.post(
    path + "/files",
    headers=developer,
    data={"version": "1.0", "platform": "Linux"},
    files={"file": ("other.zip", build_data)},
  ).json()
  assert client.get(path, headers=owner).json()["status"] == "draft"
  assert client.get(library, headers=buyer).json() == [first]
  assert (
    client.get(f"/api/v1/downloads/{second['id']}", headers=buyer).status_code == 404
  )
  assert not logs()
  result = client.get(url, headers=buyer)
  assert (
    result.content == build_data and result.headers["content-type"] == "application/zip"
  )
  assert "attachment" in result.headers["content-disposition"]
  assert [request.user_id for request in logs()] == [uid]
  assert client.post(path + "/archive", headers=owner).status_code == 200
  assert client.get(url, headers=buyer).content == build_data
  item = db_session.get(ProductFile, fid)
  original = item.file_path
  item.file_path = "../outside.zip"
  (tmp_path / "outside.zip").write_bytes(build_data)
  db_session.commit()
  assert client.get(url, headers=buyer).status_code == 404
  item.file_path = original
  db_session.commit()
  stored = tmp_path / "builds" / original
  stored.write_bytes(b"x" * len(build_data))
  assert client.get(url, headers=buyer).status_code == 404
  stored.unlink()
  assert client.get(url, headers=buyer).status_code == 404
  assert len(logs()) == 2
  assert (
    client.patch(
      f"/api/v1/admin/files/{fid}", headers=admin, json={"is_active": False}
    ).status_code
    == 200
  )
  assert client.get(library, headers=buyer).json() == []
  assert client.get(url, headers=buyer).status_code == 404
  assert client.get(f"/api/v1/library/{pid}", headers=buyer).json()["owned"] is True
