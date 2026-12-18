from sqlalchemy.orm import Session

from app.modules.catalog.repositories.product import ProductRepository
from app.modules.catalog.schemas.search import (
  RankedProductRead,
  SemanticQuery,
)
from app.modules.catalog.services import encoding
from app.modules.catalog.services.embeddings import current_vectors
from app.modules.catalog.services.product import card
from app.modules.catalog.services.similarity import cosine_similarity


def ranked_cards(
  db: Session,
  scores: dict[int, float],
  limit: int,
) -> list[RankedProductRead]:
  ranked = sorted(
    scores.items(),
    key=lambda item: (-item[1], item[0]),
  )[:limit]

  if not ranked:
    return []

  ids = [product_id for product_id, _ in ranked]

  rows = ProductRepository(db).rated_by_ids(ids)

  products = {
    product.id: card(product, average, count) for product, average, count in rows
  }

  return [
    RankedProductRead(
      product=products[product_id],
      score=score,
    )
    for product_id, score in ranked
    if product_id in products
  ]


def semantic_search(
  db: Session,
  query: SemanticQuery,
) -> list[RankedProductRead]:
  query_vector = encoding.encode_query(query.q)

  vectors = current_vectors(db)

  scores = {}

  for product_id, vector in vectors.items():
    scores[product_id] = cosine_similarity(
      query_vector,
      vector,
    )

  return ranked_cards(db, scores, query.limit)
