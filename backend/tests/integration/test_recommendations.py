import pytest

from app.modules.catalog.models.product import Product
from app.modules.catalog.models.product_embedding import ProductEmbedding
from app.modules.catalog.models.review import Review
from app.modules.catalog.services import encoding
from app.modules.catalog.services.embeddings import refresh_embedding
from app.modules.catalog.types import ProductStatus, ProductType
from app.modules.commerce.services.order import checkout
from app.modules.commerce.services.payment import pay

URL = "/api/v1/recommendations/me"
WISHLIST = "/api/v1/wishlist/items"


@pytest.fixture
def recommendation_catalog(shop, db_session):
  uid, headers, products, add = shop

  alpha, beta, gamma = products

  alpha.description = "Build a city"
  beta.description = "Manage a city"
  gamma.description = "Racing cars"

  def create(
    slug: str,
    description: str,
    product_type: ProductType,
    status: ProductStatus = ProductStatus.PUBLISHED,
  ):
    product = Product(
      owner_user_id=alpha.owner_user_id,
      title=slug,
      slug=slug,
      description=description,
      product_type=product_type,
      status=status,
    )

    db_session.add(product)
    db_session.flush()

    return product

  editor = create(
    "photo-editor",
    "Edit photographs",
    ProductType.SOFTWARE,
  )

  simulator = create(
    "driving-tool",
    "Racing telemetry software",
    ProductType.SOFTWARE,
  )

  draft = create(
    "draft-city",
    "Build a city",
    ProductType.GAME,
    ProductStatus.DRAFT,
  )

  archived = create(
    "archived-city",
    "Build a city",
    ProductType.GAME,
    ProductStatus.ARCHIVED,
  )

  items = [
    alpha,
    beta,
    gamma,
    editor,
    simulator,
    draft,
    archived,
  ]

  for product in items:
    refresh_embedding(db_session, product)

  db_session.commit()

  return {
    "uid": uid,
    "headers": headers,
    "add": add,
    "alpha": alpha,
    "beta": beta,
    "gamma": gamma,
    "editor": editor,
    "simulator": simulator,
    "draft": draft,
    "archived": archived,
  }


def product_ids(group):
  return [item["product"]["id"] for item in group["items"]]


def add_to_wishlist(client, headers, product):
  response = client.post(
    WISHLIST,
    headers=headers,
    json={"product_id": product.id},
  )

  assert response.status_code == 201, response.text


def purchase(db_session, data, product):
  data["add"](product)

  order = checkout(
    db_session,
    data["uid"],
    "recommendation-order",
  )

  payment = pay(
    db_session,
    data["uid"],
    order.id,
    "recommendation-payment",
  )

  assert payment.status == "succeeded"


def test_recommendations_require_authentication(client):
  response = client.get(URL)

  assert response.status_code == 401


def test_cannot_request_another_user(
  client,
  recommendation_catalog,
  actor,
):
  data = recommendation_catalog
  other_id, _ = actor("other_user")

  response = client.get(
    URL,
    headers=data["headers"],
    params={"user_id": other_id},
  )

  assert response.status_code == 422


@pytest.mark.parametrize("limit", [0, -1, 51])
def test_invalid_recommendation_limit(
  client,
  recommendation_catalog,
  limit,
):
  response = client.get(
    URL,
    headers=recommendation_catalog["headers"],
    params={"limit": limit},
  )

  assert response.status_code == 422


def test_cold_start(client, recommendation_catalog):
  data = recommendation_catalog

  response = client.get(
    URL,
    headers=data["headers"],
  )

  assert response.status_code == 200

  result = response.json()

  assert result["games"]["strategy"] == "rating"
  assert result["software"]["strategy"] == "rating"

  assert product_ids(result["games"]) == [
    data["alpha"].id,
    data["beta"].id,
    data["gamma"].id,
  ]

  assert product_ids(result["software"]) == [
    data["editor"].id,
    data["simulator"].id,
  ]

  assert all(item["score"] is None for item in result["games"]["items"])


def test_recommendation_limit(client, recommendation_catalog):
  response = client.get(
    URL,
    headers=recommendation_catalog["headers"],
    params={"limit": 1},
  )

  assert response.status_code == 200

  result = response.json()

  assert len(result["games"]["items"]) == 1
  assert len(result["software"]["items"]) == 1


def test_wishlist_creates_personalized_profile(
  client,
  recommendation_catalog,
):
  data = recommendation_catalog

  add_to_wishlist(
    client,
    data["headers"],
    data["gamma"],
  )

  response = client.get(
    URL,
    headers=data["headers"],
  )

  assert response.status_code == 200

  result = response.json()

  assert result["games"]["strategy"] == "personalized"
  assert result["software"]["strategy"] == "rating"

  first = result["games"]["items"][0]

  assert first["product"]["id"] == data["gamma"].id
  assert first["score"] == pytest.approx(1.0)


def test_user_isolation(
  client,
  recommendation_catalog,
  actor,
):
  data = recommendation_catalog

  _, other_headers = actor("second_buyer")

  add_to_wishlist(
    client,
    data["headers"],
    data["alpha"],
  )

  add_to_wishlist(
    client,
    other_headers,
    data["gamma"],
  )

  first = client.get(
    URL,
    headers=data["headers"],
  ).json()

  second = client.get(
    URL,
    headers=other_headers,
  ).json()

  assert product_ids(first["games"])[0] == data["alpha"].id
  assert product_ids(second["games"])[0] == data["gamma"].id


def test_independent_game_and_software_profiles(
  client,
  recommendation_catalog,
):
  data = recommendation_catalog

  add_to_wishlist(
    client,
    data["headers"],
    data["alpha"],
  )

  before = client.get(
    URL,
    headers=data["headers"],
  ).json()

  add_to_wishlist(
    client,
    data["headers"],
    data["simulator"],
  )

  after = client.get(
    URL,
    headers=data["headers"],
  ).json()

  assert before["games"] == after["games"]

  assert before["software"]["strategy"] == "rating"
  assert after["software"]["strategy"] == "personalized"

  assert product_ids(after["software"])[0] == data["simulator"].id


def test_purchase_excluded_from_recommendations(
  client,
  db_session,
  recommendation_catalog,
):
  data = recommendation_catalog

  purchase(
    db_session,
    data,
    data["alpha"],
  )

  response = client.get(
    URL,
    headers=data["headers"],
  )

  assert response.status_code == 200

  games = response.json()["games"]

  assert games["strategy"] == "personalized"

  ids = product_ids(games)

  assert data["alpha"].id not in ids
  assert ids[0] == data["beta"].id

  assert games["items"][0]["score"] == pytest.approx(1.0)


@pytest.mark.parametrize("rating", [1, 2, 3])
def test_low_rating_overrides_purchase(
  client,
  db_session,
  recommendation_catalog,
  rating,
):
  data = recommendation_catalog

  purchase(
    db_session,
    data,
    data["alpha"],
  )

  response = client.post(
    f"/api/v1/products/{data['alpha'].id}/reviews",
    headers=data["headers"],
    json={
      "rating": rating,
      "content": "Not my type of game",
    },
  )

  assert response.status_code == 201

  result = client.get(
    URL,
    headers=data["headers"],
  ).json()

  games = result["games"]

  assert games["strategy"] == "rating"
  assert data["alpha"].id not in product_ids(games)


def test_positive_rating_has_priority(
  client,
  db_session,
  recommendation_catalog,
):
  data = recommendation_catalog

  purchase(
    db_session,
    data,
    data["alpha"],
  )

  add_to_wishlist(
    client,
    data["headers"],
    data["gamma"],
  )

  response = client.post(
    f"/api/v1/products/{data['alpha'].id}/reviews",
    headers=data["headers"],
    json={
      "rating": 5,
      "content": "Excellent strategy",
    },
  )

  assert response.status_code == 201

  result = client.get(
    URL,
    headers=data["headers"],
  ).json()

  scores = {item["product"]["id"]: item["score"] for item in result["games"]["items"]}

  assert scores[data["beta"].id] == pytest.approx(5 / (26**0.5))

  assert scores[data["gamma"].id] == pytest.approx(1 / (26**0.5))


def test_fallback_uses_rating(
  client,
  db_session,
  recommendation_catalog,
  actor,
):
  data = recommendation_catalog

  first_id, _ = actor("reviewer_one")
  second_id, _ = actor("reviewer_two")

  db_session.add_all(
    [
      Review(
        user_id=first_id,
        product_id=data["alpha"].id,
        rating=1,
        content="Low rating",
      ),
      Review(
        user_id=second_id,
        product_id=data["gamma"].id,
        rating=5,
        content="High rating",
      ),
    ]
  )

  db_session.commit()

  response = client.get(
    URL,
    headers=data["headers"],
  )

  assert response.status_code == 200

  games = response.json()["games"]

  assert games["strategy"] == "rating"

  assert product_ids(games) == [
    data["gamma"].id,
    data["beta"].id,
    data["alpha"].id,
  ]


def test_hidden_products_excluded(
  client,
  recommendation_catalog,
):
  data = recommendation_catalog

  add_to_wishlist(
    client,
    data["headers"],
    data["alpha"],
  )

  result = client.get(
    URL,
    headers=data["headers"],
  ).json()

  ids = product_ids(result["games"])

  assert data["draft"].id not in ids
  assert data["archived"].id not in ids


def test_stale_embeddings_excluded(
  client,
  db_session,
  recommendation_catalog,
):
  data = recommendation_catalog

  embedding = db_session.get(
    ProductEmbedding,
    data["beta"].id,
  )

  embedding.model_version = "outdated-model"

  db_session.commit()

  result = client.get(
    URL,
    headers=data["headers"],
  ).json()

  assert data["beta"].id not in product_ids(result["games"])


def test_recommendations_without_running_model(
  client,
  recommendation_catalog,
  monkeypatch,
):
  data = recommendation_catalog

  add_to_wishlist(
    client,
    data["headers"],
    data["alpha"],
  )

  def unavailable():
    raise AssertionError("Recommendations must use stored vectors")

  monkeypatch.setattr(
    encoding,
    "get_embedding_model",
    unavailable,
  )

  response = client.get(
    URL,
    headers=data["headers"],
  )

  assert response.status_code == 200
  assert response.json()["games"]["strategy"] == "personalized"
