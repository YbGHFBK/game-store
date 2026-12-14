from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from app.api.errors import Forbidden
from app.modules.catalog.contracts import read_project
from app.modules.catalog.schemas.product import ProductCreate
from app.modules.identity.models.user import User
from app.modules.projects.repositories.membership import MembershipRepository
from app.modules.projects.services.ownership import transfer
from app.modules.projects.services.projects import create_project


def test_transfer_and_leave(client, team, actor):
  path, old_id, old, new_id, new = team
  url = path + "/transfer-ownership"

  def send(who, target):
    return client.post(url, headers=who, json={"new_owner_user_id": target}).status_code

  outsider, _ = actor("outside")
  assert send(old, outsider) == 404
  assert send(old, old_id) == 409
  assert send(new, old_id) == 403
  assert client.post(path + "/leave", headers=old).status_code == 403
  assert send(old, new_id) == 204
  assert client.get(path, headers=old).json()["owner_user_id"] == new_id
  assert client.get(path + "/permissions/me", headers=old).json()["permissions"] == []
  assert send(new, old_id) == 204
  assert client.get(path + "/permissions/me", headers=new).json()["permissions"] == []
  assert client.post(path + "/leave", headers=new).status_code == 204
  assert client.get(path, headers=new).status_code == 403


def test_simultaneous_transfers(independent_sessions):
  with independent_sessions() as db:
    users = [
      User(username=n, email=n + "@example.com", password_hash="unused")
      for n in ("first", "next", "last")
    ]
    db.add_all(users)
    db.flush()
    owner, a, b = [user.id for user in users]
    pid = create_project(
      db, owner, ProductCreate(title="Race", slug="race", product_type="game")
    ).id
    for uid in (a, b):
      MembershipRepository(db).add(pid, uid)
    db.commit()
  barrier = Barrier(2)

  def attempt(target):
    with independent_sessions() as db:
      barrier.wait(timeout=10)
      try:
        transfer(db, pid, owner, target)
        return target
      except Forbidden:
        return None

  with ThreadPoolExecutor(max_workers=2) as pool:
    result = list(pool.map(attempt, [a, b]))
  assert result.count(None) == 1
  with independent_sessions() as db:
    assert read_project(db, pid).owner_user_id == next(
      x for x in result if x is not None
    )
