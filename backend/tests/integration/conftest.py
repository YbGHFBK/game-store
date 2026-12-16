import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.core.security import create_access_token
from app.modules.identity.models.user import User
from app.modules.identity.roles import UserRole


@pytest.fixture
def actor(db_session):
  def make(name: str, role: UserRole = UserRole.USER):
    user = User(
      username=name, email=f"{name}@example.com", password_hash="unused", role=role
    )
    db_session.add(user)
    db_session.commit()
    token = create_access_token(user.id, get_settings().jwt_secret.get_secret_value())
    return user.id, {"Authorization": f"Bearer {token}"}

  return make


@pytest.fixture
def project(client, actor):
  def create(name="owner"):
    uid, headers = actor(name)
    response = client.post(
      "/api/v1/projects",
      headers=headers,
      json={"title": name, "slug": name, "product_type": "game"},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"], uid, headers

  return create


@pytest.fixture
def team(client, project, actor):
  pid, owner_id, owner = project()
  uid, user = actor("partner")
  path = f"/api/v1/projects/{pid}"
  result = client.post(
    path + "/invitations",
    headers=owner,
    json={"invited_user_id": uid, "roles": ["developer"]},
  )
  assert result.status_code == 201
  assert (
    client.post(
      f"/api/v1/invitations/{result.json()['id']}/accept", headers=user
    ).status_code
    == 200
  )
  return path, owner_id, owner, uid, user


@pytest.fixture(scope="session")
def independent_sessions(test_database_url):
  """Use a disposable database for tests that require real commits across connections."""
  root = Path(__file__).resolve().parents[3]
  url = test_database_url.set(database=f"game_store_test_{uuid4().hex}")
  name = sql.Identifier(url.database)
  opts = url.translate_connect_args(username="user", database="dbname")
  with psycopg.connect(**{**opts, "dbname": "postgres"}, autocommit=True) as admin:
    admin.execute(sql.SQL("CREATE DATABASE {}").format(name))
    engine = create_engine(url, connect_args={"options": "-c lock_timeout=10000"})
    try:
      with engine.begin() as conn:
        conn.exec_driver_sql(
          (root / "infrastructure/postgres/001_create_schemas.sql").read_text(
            encoding="utf-8-sig"
          )
        )
      subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=root / "backend",
        env={**os.environ, "DATABASE_URL": url.render_as_string(hide_password=False)},
        check=True,
      )
      yield sessionmaker(bind=engine, expire_on_commit=False)
    finally:
      engine.dispose()
      admin.execute(sql.SQL("DROP DATABASE {}").format(name))


@pytest.fixture
def ready_card(db_session):
  from app.modules.catalog.models.reference import Category, Developer

  category = Category(name="Strategy", slug="strategy")
  developer = Developer(name="Test Studio")
  db_session.add_all([category, developer])
  db_session.commit()
  return {
    "description": "Build a city",
    "developer_id": developer.id,
    "category_ids": [category.id],
    "requirements": [
      {"platform": "PC", "requirement_type": "minimum", "memory_mb": 512}
    ],
  }


@pytest.fixture
def shop(db_session, actor, client):
  from app.modules.catalog.models.product import Product

  seller, _ = actor("seller")
  uid, headers = actor("buyer")
  items = [
    Product(
      owner_user_id=seller,
      title=slug,
      slug=slug,
      product_type="game",
      status="published",
      price=price,
      discount_percent=discount,
    )
    for slug, price, discount in [
      ("alpha", "1.01", 50),
      ("beta", "2.01", 50),
      ("gamma", "0.00", 0),
    ]
  ]
  db_session.add_all(items)
  db_session.commit()

  def add(item):
    return client.post(
      "/api/v1/cart/items", headers=headers, json={"product_id": item.id}
    )

  return uid, headers, items, add


@pytest.fixture
def race(independent_sessions):
  from concurrent.futures import ThreadPoolExecutor
  from threading import Barrier

  from app.api.errors import DomainError

  def run(first, second):
    gate = Barrier(2)

    def attempt(fn):
      with independent_sessions() as db:
        gate.wait(timeout=10)
        try:
          return fn(db)
        except DomainError as exc:
          return exc.status

    with ThreadPoolExecutor(max_workers=2) as pool:
      return list(pool.map(attempt, (first, second)))

  return run


@pytest.fixture
def live_cart(independent_sessions):
  from app.modules.catalog.models.product import Product
  from app.modules.commerce.services.cart import add

  suffix = uuid4().hex
  with independent_sessions() as db:
    user = User(
      username=suffix[:16], email=suffix + "@example.com", password_hash="unused"
    )
    db.add(user)
    db.flush()
    product = Product(
      owner_user_id=user.id,
      title="Live",
      slug=suffix,
      product_type="game",
      price=10,
      status="published",
    )
    db.add(product)
    db.commit()
    add(db, user.id, product.id)
    return user.id, product.id


@pytest.fixture
def build_data(tmp_path, monkeypatch):
  from io import BytesIO
  from zipfile import ZipFile

  monkeypatch.setattr(get_settings(), "storage_root", tmp_path)
  stream = BytesIO()
  with ZipFile(stream, "w") as archive:
    archive.writestr("demo.txt", "Game Store")
  return stream.getvalue()


@pytest.fixture
def approved_build(client, build_data):
  def create(path, admin):
    base = path.replace("/projects/", "/admin/products/")
    response = client.post(
      base + "/files",
      headers=admin,
      data={"version": "1.0", "platform": "windows"},
      files={"file": ("demo.zip", build_data)},
    )
    assert response.status_code == 201, response.text
    url = f"/api/v1/admin/files/{response.json()['id']}"
    result = client.patch(url, headers=admin, json={"is_active": True})
    assert result.status_code == 200, result.text
    return result.json()

  return create
