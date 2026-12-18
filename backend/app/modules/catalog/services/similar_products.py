from sqlalchemy.orm import Session

from app.modules.catalog.models.product import Product
from app.modules.catalog.repositories.product import ProductRepository
from app.modules.catalog.schemas.search import RankedProductRead
from app.modules.catalog.services.embeddings import current_vectors
from app.modules.catalog.services.product import public_product
from app.modules.catalog.services.search import ranked_cards
from app.modules.catalog.services.similarity import (
  cosine_similarity,
  jaccard_index,
  weighted_similarity,
)


def product_platforms(product: Product) -> set[str]:
  return {
    requirement.platform.strip().casefold()
    for requirement in product.requirements
    if requirement.platform.strip()
  }


def rank_similar_products(
  db: Session,
  product_id: int,
) -> dict[int, float]:
  source = public_product(db, product_id)

  vectors = current_vectors(db)

  source_vector = vectors.get(source.id)

  if source_vector is None:
    return {}

  source_categories = set(source.category_ids)
  source_platforms = product_platforms(source)

  candidates = ProductRepository(db).similarity_candidates(
    product_type=source.product_type,
    exclude_id=source.id,
  )

  scores = {}

  for candidate in candidates:
    candidate_vector = vectors.get(candidate.id)

    if candidate_vector is None:
      continue

    text_similarity = cosine_similarity(
      source_vector,
      candidate_vector,
    )

    category_similarity = jaccard_index(
      source_categories,
      set(candidate.category_ids),
    )

    platform_similarity = jaccard_index(
      source_platforms,
      product_platforms(candidate),
    )

    scores[candidate.id] = weighted_similarity(
      text_similarity,
      category_similarity,
      platform_similarity,
    )

  return scores


def similar_products(
  db: Session,
  product_id: int,
  limit: int,
) -> list[RankedProductRead]:
  scores = rank_similar_products(db, product_id)

  return ranked_cards(db, scores, limit)
