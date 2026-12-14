from sqlalchemy.orm import Session

from app.api.errors import NotFound
from app.modules.catalog.models.product import Product
from app.modules.catalog.repositories.product import ProductRepository
from app.modules.catalog.types import ProductStatus


def get_product(db: Session, product_id: int, *, lock: bool = False) -> Product:
  item = ProductRepository(db).get(product_id, lock=lock)
  if item is None:
    raise NotFound("Product not found")
  return item


def list_products(
  db: Session, status: ProductStatus | None, offset: int, limit: int
) -> list[Product]:
  return ProductRepository(db).list(status, offset=offset, limit=limit)
