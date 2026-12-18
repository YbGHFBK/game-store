import pytest

from app.modules.catalog.models.product import Product, SystemRequirement
from app.modules.catalog.models.product_embedding import ProductEmbedding
from app.modules.catalog.models.reference import Category
from app.modules.catalog.services import encoding
from app.modules.catalog.services.embeddings import refresh_embedding
from app.modules.catalog.types import ProductStatus, ProductType

SEARCH = "/api/v1/products/search/semantic"


@pytest.fixture
def semantic_catalog(db_session, actor):
  owner_id, _ = actor("semantic_owner")

  strategy = Category(
    name="Strategy",
    slug="strategy",
  )

  building = Category(
    name="Building",
    slug="building",
  )

  sport = Category(
    name="Sport",
    slug="sport",
  )

  db_session.add_all([strategy, building, sport])
  db_session.flush()

  def create(
    slug,
    description,
    categories,
    platforms,
    product_type=ProductType.GAME,
    status=ProductStatus.PUBLISHED,
  ):
    product = Product(
      owner_user_id=owner_id,
      title=slug,
      slug=slug,
      description=description,
      product_type=product_type,
      status=status,
      categories=categories,
      requirements=[
        SystemRequirement(
          platform=platform,
          requirement_type="minimum",
          memory_mb=1024,
        )
        for platform in platforms
      ],
    )

    db_session.add(product)
    db_session.flush()

    refresh_embedding(db_session, product)

    return product

  products = {
    "city": create(
      "city-builder",
      "Build and manage a city",
      [strategy, building],
      ["Windows", "Linux"],
    ),
    "similar": create(
      "city-simulator",
      "Manage a growing city",
      [strategy, building],
      ["windows"],
    ),
    "racing": create(
      "racing-game",
      "Racing with fast cars",
      [sport],
      ["Windows"],
    ),
    "software": create(
      "city-editor",
      "City planning software",
      [building],
      ["Windows"],
      product_type=ProductType.SOFTWARE,
    ),
    "draft": create(
      "draft-city",
      "Build a city",
      [building],
      ["Windows"],
      status=ProductStatus.DRAFT,
    ),
    "archived": create(
      "archived-city",
      "Build a city",
      [building],
      ["Windows"],
      status=ProductStatus.ARCHIVED,
    ),
  }

  db_session.commit()

  return {key: product.id for key, product in products.items()}


def test_semantic_search(client, semantic_catalog):
  response = client.get(
    SEARCH,
    params={"q": "Build a city"},
  )

  assert response.status_code == 200

  results = response.json()

  ids = [item["product"]["id"] for item in results]

  assert ids == [
    semantic_catalog["city"],
    semantic_catalog["similar"],
    semantic_catalog["software"],
    semantic_catalog["racing"],
  ]

  assert results[0]["score"] == pytest.approx(1.0)
  assert results[-1]["score"] == pytest.approx(0.0)

  assert semantic_catalog["draft"] not in ids
  assert semantic_catalog["archived"] not in ids


def test_racing_search(client, semantic_catalog):
  response = client.get(
    SEARCH,
    params={"q": "Racing cars"},
  )

  assert response.status_code == 200

  results = response.json()

  assert results[0]["product"]["id"] == semantic_catalog["racing"]
  assert results[0]["score"] == pytest.approx(1.0)


def test_semantic_limit(client, semantic_catalog):
  response = client.get(
    SEARCH,
    params={"q": "City", "limit": 2},
  )

  assert response.status_code == 200

  results = response.json()

  assert len(results) == 2

  assert [item["product"]["id"] for item in results] == [
    semantic_catalog["city"],
    semantic_catalog["similar"],
  ]


@pytest.mark.parametrize(
  "params",
  [
    {},
    {"q": ""},
    {"q": "   "},
    {"q": "x" * 501},
    {"q": "city", "limit": 0},
    {"q": "city", "limit": 51},
  ],
)
def test_invalid_semantic_query(client, params):
  response = client.get(SEARCH, params=params)

  assert response.status_code == 422


def test_semantic_model_unavailable(client, monkeypatch):
  def unavailable():
    raise OSError("Missing model")

  monkeypatch.setattr(
    encoding,
    "get_embedding_model",
    unavailable,
  )

  response = client.get(
    SEARCH,
    params={"q": "Build a city"},
  )

  assert response.status_code == 503
  assert response.json()["detail"] == "Embedding model unavailable"


def test_similar_products(client, semantic_catalog):
  source_id = semantic_catalog["city"]

  response = client.get(f"/api/v1/products/{source_id}/similar")

  assert response.status_code == 200

  results = response.json()

  ids = [item["product"]["id"] for item in results]

  assert ids == [
    semantic_catalog["similar"],
    semantic_catalog["racing"],
  ]

  assert source_id not in ids
  assert semantic_catalog["software"] not in ids
  assert semantic_catalog["draft"] not in ids
  assert semantic_catalog["archived"] not in ids

  assert results[0]["score"] == pytest.approx(0.95)
  assert results[1]["score"] == pytest.approx(0.35)


def test_similar_limit(client, semantic_catalog):
  source_id = semantic_catalog["city"]

  response = client.get(
    f"/api/v1/products/{source_id}/similar",
    params={"limit": 1},
  )

  assert response.status_code == 200

  results = response.json()

  assert len(results) == 1
  assert results[0]["product"]["id"] == semantic_catalog["similar"]


@pytest.mark.parametrize("key", ["draft", "archived"])
def test_hidden_product_similarity(client, semantic_catalog, key):
  product_id = semantic_catalog[key]

  response = client.get(f"/api/v1/products/{product_id}/similar")

  assert response.status_code == 404


def test_missing_product_similarity(client):
  response = client.get("/api/v1/products/999999999/similar")

  assert response.status_code == 404


def test_similar_without_running_model(
  client,
  semantic_catalog,
  monkeypatch,
):
  def unavailable():
    raise AssertionError("Similarity must use stored embeddings")

  monkeypatch.setattr(
    encoding,
    "get_embedding_model",
    unavailable,
  )

  source_id = semantic_catalog["city"]

  response = client.get(f"/api/v1/products/{source_id}/similar")

  assert response.status_code == 200
  assert len(response.json()) == 2


def test_stale_embedding_excluded(
  client,
  semantic_catalog,
  db_session,
):
  product_id = semantic_catalog["similar"]

  embedding = db_session.get(
    ProductEmbedding,
    product_id,
  )

  embedding.model_version = "outdated-version"

  db_session.commit()

  search_response = client.get(
    SEARCH,
    params={"q": "city"},
  )

  assert search_response.status_code == 200

  search_ids = {item["product"]["id"] for item in search_response.json()}

  assert product_id not in search_ids

  source_id = semantic_catalog["city"]

  similar_response = client.get(f"/api/v1/products/{source_id}/similar")

  assert similar_response.status_code == 200

  similar_ids = {item["product"]["id"] for item in similar_response.json()}

  assert product_id not in similar_ids


def test_source_without_embedding(
  client,
  semantic_catalog,
  db_session,
):
  source_id = semantic_catalog["city"]

  embedding = db_session.get(
    ProductEmbedding,
    source_id,
  )

  db_session.delete(embedding)
  db_session.commit()

  response = client.get(f"/api/v1/products/{source_id}/similar")

  assert response.status_code == 200
  assert response.json() == []


def test_changed_text_excluded(
  client,
  semantic_catalog,
  db_session,
):
  product_id = semantic_catalog["similar"]

  product = db_session.get(Product, product_id)

  product.description = "Completely changed description"

  db_session.commit()

  response = client.get(
    SEARCH,
    params={"q": "city"},
  )

  assert response.status_code == 200

  ids = {item["product"]["id"] for item in response.json()}

  assert product_id not in ids
