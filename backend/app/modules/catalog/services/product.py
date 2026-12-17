from sqlalchemy.orm import Session

from app.api.errors import DomainError, NotFound
from app.db.transaction import transaction
from app.modules.catalog.models.product import Product
from app.modules.catalog.repositories.product import (
  ProductRepository,
  UnknownCategoryError,
)
from app.modules.catalog.schemas.product import ProductUpdate, PublicProductRead
from app.modules.catalog.schemas.search import CatalogQuery
from app.modules.catalog.types import ProductStatus


def get_product(db: Session, product_id: int, *, lock: bool = False) -> Product:
  item = ProductRepository(db).get(product_id, lock=lock)
  if item is None:
    raise NotFound("Product not found")
  return item


def list_products(
  db: Session, status: ProductStatus | None, offset: int, limit: int
) -> list[Product]:
  return ProductRepository(db).list_products(status, offset=offset, limit=limit)


def edit_product(db: Session, item: Product, data: ProductUpdate) -> None:
  if item.status == ProductStatus.ARCHIVED:
    raise DomainError("Archived product cannot be edited")
  changes_card = bool(data.model_fields_set - {"price", "discount_percent"})
  if changes_card and item.status in {
    ProductStatus.PUBLISHED,
    ProductStatus.PENDING_REVIEW,
  }:
    item.status = ProductStatus.DRAFT
    item.moderation_reason = None
  try:
    ProductRepository(db).update(item, data)
  except UnknownCategoryError as exc:
    raise DomainError("Invalid or repeated category") from exc


def admin_update(db: Session, product_id: int, data: ProductUpdate) -> Product:
  with transaction(db):
    item = get_product(db, product_id, lock=True)
    edit_product(db, item, data)
  return item


def archive_product(db: Session, product_id: int) -> Product:
  with transaction(db):
    item = get_product(db, product_id, lock=True)
    item.status = ProductStatus.ARCHIVED
  return item


def public_product(db: Session, product_id: int) -> Product:
  item = ProductRepository(db).published_by_id(product_id)
  if item is None:
    raise NotFound("Product not found")
  return item


def card(product: Product, average_rating, review_count: int) -> PublicProductRead:
  result = PublicProductRead.model_validate(product)
  result.average_rating = average_rating
  result.review_count = review_count
  return result


def public_catalog(db: Session, query: CatalogQuery) -> list[PublicProductRead]:
  return [card(*row) for row in ProductRepository(db).published(query)]


def public_card(db: Session, product_id: int) -> PublicProductRead:
  row = ProductRepository(db).rated_by_id(product_id)
  if row is None:
    raise NotFound("Product not found")
  return card(*row)
