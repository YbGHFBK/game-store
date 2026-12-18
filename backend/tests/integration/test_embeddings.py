import numpy as np
import pytest
from sqlalchemy.exc import IntegrityError

from app.modules.catalog.models.product import Product
from app.modules.catalog.models.product_embedding import ProductEmbedding
from app.modules.catalog.services import encoding
from app.modules.catalog.services.embeddings import (
  current_vectors,
  refresh_published_product,
)
from app.modules.catalog.types import ProductStatus
from app.modules.identity.roles import UserRole


@pytest.fixture
def prepared_product(team, actor, client, ready_card, approved_build):
  path, _, owner, _, developer = team

  _, admin = actor("embedding_admin", UserRole.ADMIN)

  approved_build(path, admin)

  response = client.patch(
    path,
    headers=developer,
    json=ready_card,
  )

  assert response.status_code == 200

  submit = path + "/submit-review"
  publish = path.replace("/projects/", "/admin/products/") + "/publish"

  response = client.post(submit, headers=owner)

  assert response.status_code == 200

  return {
    "id": int(path.rsplit("/", 1)[1]),
    "path": path,
    "submit": submit,
    "publish": publish,
    "owner": owner,
    "developer": developer,
    "admin": admin,
  }


@pytest.fixture
def published_product(prepared_product, client):
  data = prepared_product

  response = client.post(
    data["publish"],
    headers=data["admin"],
  )

  assert response.status_code == 200, response.text

  return data


def test_publication_creates_embedding(
  published_product,
  db_session,
  fake_embedding_model,
):
  product_id = published_product["id"]

  product = db_session.get(Product, product_id)
  item = db_session.get(ProductEmbedding, product_id)

  assert item is not None
  assert item.model_version == encoding.ENCODING_VERSION
  assert len(item.embedding) == 384
  assert np.isclose(np.linalg.norm(item.embedding), 1.0)

  text = encoding.product_text(
    product.title,
    product.description,
  )

  assert item.text_hash == encoding.text_hash(text)
  assert len(fake_embedding_model.calls) == 1
  assert product_id in current_vectors(db_session)


def test_repeated_refresh_skips_current_embedding(
  published_product,
  db_session,
  fake_embedding_model,
):
  product_id = published_product["id"]

  changed = refresh_published_product(
    db_session,
    product_id,
  )

  assert changed is False
  assert len(fake_embedding_model.calls) == 1


def test_model_version_change(
  published_product,
  db_session,
  fake_embedding_model,
  monkeypatch,
):
  product_id = published_product["id"]

  monkeypatch.setattr(
    encoding,
    "ENCODING_VERSION",
    "new-model-version",
  )

  assert product_id not in current_vectors(db_session)

  changed = refresh_published_product(
    db_session,
    product_id,
  )

  item = db_session.get(ProductEmbedding, product_id)

  assert changed is True
  assert item.model_version == "new-model-version"
  assert len(fake_embedding_model.calls) == 2
  assert product_id in current_vectors(db_session)


def test_republication_updates_embedding(
  published_product,
  client,
  db_session,
  fake_embedding_model,
):
  data = published_product
  product_id = data["id"]

  item = db_session.get(ProductEmbedding, product_id)

  previous_hash = item.text_hash

  response = client.patch(
    data["path"],
    headers=data["developer"],
    json={"description": "Racing game with fast cars"},
  )

  assert response.status_code == 200
  assert response.json()["status"] == "draft"
  assert product_id not in current_vectors(db_session)

  response = client.post(
    data["submit"],
    headers=data["owner"],
  )

  assert response.status_code == 200

  response = client.post(
    data["publish"],
    headers=data["admin"],
  )

  assert response.status_code == 200

  db_session.refresh(item)

  assert item.text_hash != previous_hash
  assert item.embedding[0] == 0.0
  assert item.embedding[1] == 1.0
  assert len(fake_embedding_model.calls) == 2


def test_republication_with_same_text(
  published_product,
  client,
  fake_embedding_model,
):
  data = published_product

  response = client.patch(
    data["path"],
    headers=data["developer"],
    json={"description": "Build a city"},
  )

  assert response.status_code == 200
  assert response.json()["status"] == "draft"

  assert (
    client.post(
      data["submit"],
      headers=data["owner"],
    ).status_code
    == 200
  )

  assert (
    client.post(
      data["publish"],
      headers=data["admin"],
    ).status_code
    == 200
  )

  assert len(fake_embedding_model.calls) == 1


def test_stale_text_excluded(
  published_product,
  db_session,
):
  product_id = published_product["id"]

  product = db_session.get(Product, product_id)

  product.description = "Changed outside normal moderation"
  db_session.flush()

  assert product_id not in current_vectors(db_session)


def test_archived_product_excluded(
  published_product,
  client,
  db_session,
):
  data = published_product

  response = client.post(
    data["path"] + "/archive",
    headers=data["owner"],
  )

  assert response.status_code == 200

  assert data["id"] not in current_vectors(db_session)

  assert (
    refresh_published_product(
      db_session,
      data["id"],
    )
    is False
  )


def test_model_failure_rolls_back_publication(
  prepared_product,
  client,
  db_session,
  monkeypatch,
):
  data = prepared_product

  def unavailable():
    raise OSError("Model missing")

  monkeypatch.setattr(
    encoding,
    "get_embedding_model",
    unavailable,
  )

  response = client.post(
    data["publish"],
    headers=data["admin"],
  )

  assert response.status_code == 503
  assert response.json()["detail"] == "Embedding model unavailable"

  product = db_session.get(Product, data["id"])

  assert product.status == ProductStatus.PENDING_REVIEW
  assert db_session.get(ProductEmbedding, data["id"]) is None


def test_regular_search_without_model(
  published_product,
  client,
  monkeypatch,
):
  def unavailable():
    raise AssertionError("Regular search must not load the model")

  monkeypatch.setattr(
    encoding,
    "get_embedding_model",
    unavailable,
  )

  response = client.get(
    "/api/v1/products",
    params={"search": "owner"},
  )

  assert response.status_code == 200

  assert any(item["id"] == published_product["id"] for item in response.json())


@pytest.mark.parametrize(
  "vector",
  [
    [0.0] * 383,
    [0.0] * 385,
    [0.0] * 383 + [None],
    [],
  ],
)
def test_database_rejects_invalid_embedding(
  prepared_product,
  db_session,
  vector,
):
  item = ProductEmbedding(
    product_id=prepared_product["id"],
    model_version=encoding.ENCODING_VERSION,
    text_hash="a" * 64,
    embedding=vector,
  )

  with pytest.raises(IntegrityError):
    with db_session.begin_nested():
      db_session.add(item)
      db_session.flush()
