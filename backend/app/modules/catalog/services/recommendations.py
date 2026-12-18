from sqlalchemy.orm import Session

from app.modules.catalog.repositories.product import ProductRepository
from app.modules.catalog.schemas.recommendations import (
  RecommendationGroup,
  RecommendationItem,
  RecommendationsRead,
)
from app.modules.catalog.services.embeddings import current_vectors
from app.modules.catalog.services.preferences import (
  build_profiles,
  load_history,
)
from app.modules.catalog.services.product import card
from app.modules.catalog.services.search import ranked_cards
from app.modules.catalog.services.similarity import cosine_similarity
from app.modules.catalog.types import ProductType


def recommend_group(
  db: Session,
  product_type: ProductType,
  profile: list[float] | None,
  candidates: dict[int, list[float]],
  limit: int,
) -> RecommendationGroup:
  if profile is None:
    rows = ProductRepository(db).recommendation_fallback(
      product_type,
      list(candidates),
      limit,
    )

    return RecommendationGroup(
      strategy="rating",
      items=[
        RecommendationItem(
          product=card(product, average, count),
        )
        for product, average, count in rows
      ],
    )

  scores = {
    product_id: cosine_similarity(profile, vector)
    for product_id, vector in candidates.items()
  }

  ranked = ranked_cards(db, scores, limit)

  return RecommendationGroup(
    strategy="personalized",
    items=[
      RecommendationItem(
        product=item.product,
        score=item.score,
      )
      for item in ranked
    ],
  )


def recommendations(
  db: Session,
  user_id: int,
  limit: int,
) -> RecommendationsRead:
  vectors = current_vectors(db)

  product_types = ProductRepository(db).published_types()

  history = load_history(
    db,
    user_id,
    list(vectors),
  )

  profiles = build_profiles(
    history,
    vectors,
    product_types,
  )

  candidates: dict[
    ProductType,
    dict[int, list[float]],
  ] = {product_type: {} for product_type in ProductType}

  for product_id, vector in vectors.items():
    if product_id in history.owned:
      continue

    product_type = product_types.get(product_id)

    if product_type is None:
      continue

    candidates[product_type][product_id] = vector

  games = recommend_group(
    db,
    ProductType.GAME,
    profiles[ProductType.GAME],
    candidates[ProductType.GAME],
    limit,
  )

  software = recommend_group(
    db,
    ProductType.SOFTWARE,
    profiles[ProductType.SOFTWARE],
    candidates[ProductType.SOFTWARE],
    limit,
  )

  return RecommendationsRead(
    games=games,
    software=software,
  )
