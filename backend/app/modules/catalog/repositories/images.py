from sqlalchemy.orm import Session

from app.api.errors import NotFound
from app.modules.catalog.models.product_image import ProductImage


def get_image(db: Session, image_id: int) -> ProductImage:
  item = db.get(ProductImage, image_id)
  if item is None:
    raise NotFound("Image not found")
  return item


def add_image(db: Session, item: ProductImage) -> None:
  db.add(item)
  db.flush()


def delete_image(db: Session, item: ProductImage) -> None:
  db.delete(item)
