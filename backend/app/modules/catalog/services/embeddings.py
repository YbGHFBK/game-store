from sqlalchemy.orm import Session

from app.db.transaction import transaction
from app.modules.catalog.models.product import Product
from app.modules.catalog.repositories.product_embedding import (
  ProductEmbeddingRepository,
)
from app.modules.catalog.services import encoding
from app.modules.catalog.services.product import get_product
from app.modules.catalog.types import ProductStatus, ProductType


def refresh_embedding(db: Session, product: Product) -> bool:
  repository = ProductEmbeddingRepository(db)

  text = encoding.product_text(
    product.title,
    product.description,
  )

  digest = encoding.text_hash(text)

  existing = repository.get(product.id)

  if (
    existing is not None
    and existing.model_version == encoding.ENCODING_VERSION
    and existing.text_hash == digest
  ):
    return False

  vector = encoding.encode_product(
    product.title,
    product.description,
  )

  repository.save(
    product_id=product.id,
    model_version=encoding.ENCODING_VERSION,
    text_hash=digest,
    embedding=vector,
  )

  return True


def current_vectors(
  db: Session, product_type: ProductType | None = None
) -> dict[int, list[float]]:
  repository = ProductEmbeddingRepository(db)

  rows = repository.published_vectors(encoding.ENCODING_VERSION, product_type)

  result = {}

  for product_id, title, description, digest, vector in rows:
    text = encoding.product_text(title, description)

    if encoding.text_hash(text) != digest:
      continue

    result[product_id] = vector

  return result


def refresh_published_product(db: Session, product_id: int) -> bool:
  with transaction(db):
    product = get_product(db, product_id, lock=True)

    if product.status != ProductStatus.PUBLISHED:
      return False

    return refresh_embedding(db, product)
