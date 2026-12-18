from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.errors import NotFound
from app.modules.catalog.models.product_image import ProductImage


def get_image(
  db: Session, image_id: int, product_id: int | None = None
) -> ProductImage:
  stmt = select(ProductImage).where(ProductImage.id == image_id)
  if product_id is not None:
    stmt = stmt.where(ProductImage.product_id == product_id)
  item = db.scalar(stmt)
  if item is None:
    raise NotFound("Image not found")
  return item


def add_image(db: Session, item: ProductImage) -> None:
  db.add(item)
  db.flush()


def delete_image(db: Session, item: ProductImage) -> None:
  db.delete(item)
