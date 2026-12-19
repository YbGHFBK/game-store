from sqlalchemy.orm import Session

from app.api.errors import NotFound
from app.modules.catalog.repositories.product import ProductRepository
from app.modules.catalog.schemas.search import RankedProductRead
from app.modules.catalog.services.embeddings import current_vectors
from app.modules.catalog.services.search import ranked_cards
from app.modules.catalog.services.similarity import (
  cosine_similarity,
  jaccard_index,
  weighted_similarity,
)


def rank_similar_products(db: Session, product_id: int) -> dict[int, float]:
  repo = ProductRepository(db)
  kind = repo.published_type(product_id)
  if kind is None:
    raise NotFound("Product not found")
  vectors = current_vectors(db, kind)
  source = vectors.pop(product_id, None)
  if source is None or not vectors:
    return {}
  categories, platforms = repo.similarity_features(kind)
  source_categories = categories.get(product_id, set())
  source_platforms = platforms.get(product_id, set())
  return {
    pid: weighted_similarity(
      cosine_similarity(source, vector),
      jaccard_index(source_categories, categories.get(pid, set())),
      jaccard_index(source_platforms, platforms.get(pid, set())),
    )
    for pid, vector in vectors.items()
  }


def similar_products(
  db: Session,
  product_id: int,
  limit: int,
) -> list[RankedProductRead]:
  scores = rank_similar_products(db, product_id)

  return ranked_cards(db, scores, limit)
