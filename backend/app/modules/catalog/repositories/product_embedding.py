from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.catalog.models.product import Product
from app.modules.catalog.models.product_embedding import ProductEmbedding
from app.modules.catalog.types import ProductStatus, ProductType


class ProductEmbeddingRepository:
  def __init__(self, db: Session):
    self.db = db

  def get(self, product_id: int) -> ProductEmbedding | None:
    return self.db.get(ProductEmbedding, product_id)

  def save(
    self,
    product_id: int,
    model_version: str,
    text_hash: str,
    embedding: list[float],
  ) -> ProductEmbedding:
    item = self.get(product_id)

    if item is None:
      item = ProductEmbedding(product_id=product_id)
      self.db.add(item)

    item.model_version = model_version
    item.text_hash = text_hash
    item.embedding = embedding

    self.db.flush()

    return item

  def published_ids(self) -> list[int]:
    statement = (
      select(Product.id)
      .where(Product.status == ProductStatus.PUBLISHED)
      .order_by(Product.id)
    )

    return list(self.db.scalars(statement))

  def published_vectors(
    self, model_version: str, product_type: ProductType | None = None
  ) -> list[tuple[int, str, str, str, list[float]]]:
    statement = (
      select(
        Product.id,
        Product.title,
        Product.description,
        ProductEmbedding.text_hash,
        ProductEmbedding.embedding,
      )
      .join(
        ProductEmbedding,
        ProductEmbedding.product_id == Product.id,
      )
      .where(
        Product.status == ProductStatus.PUBLISHED,
        ProductEmbedding.model_version == model_version,
      )
      .order_by(Product.id)
    )

    if product_type is not None:
      statement = statement.where(Product.product_type == product_type)
    return [
      (pid, title, description, digest, vector)
      for pid, title, description, digest, vector in self.db.execute(statement)
    ]
