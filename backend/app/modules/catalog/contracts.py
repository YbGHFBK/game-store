from sqlalchemy.orm import Session

from app.api.errors import DomainError, NotFound
from app.modules.catalog.repositories.product import (
  ProductRepository,
  UnknownCategoryError,
)
from app.modules.catalog.schemas.offer import ProductOffer
from app.modules.catalog.schemas.product import (
  ProductCreate,
  ProductUpdate,
  ProjectRead,
)
from app.modules.catalog.services.pricing import final_price
from app.modules.catalog.services.product import edit_product, get_product
from app.modules.catalog.types import ProductStatus


def create_draft(db: Session, owner_id: int, data: ProductCreate) -> ProjectRead:
  try:
    item = ProductRepository(db).create(owner_id, data)
  except UnknownCategoryError as exc:
    raise DomainError("Invalid or repeated category") from exc
  # Read database-normalized money and relationship ordering before serialization.
  db.refresh(item)
  return ProjectRead.model_validate(item)


def read_projects(db: Session, ids: list[int]) -> list[ProjectRead]:
  return [
    ProjectRead.model_validate(item) for item in ProductRepository(db).by_ids(ids)
  ]


def read_project(db: Session, product_id: int, *, lock: bool = False) -> ProjectRead:
  return ProjectRead.model_validate(get_product(db, product_id, lock=lock))


def update_project(db: Session, product_id: int, data: ProductUpdate) -> ProjectRead:
  item = get_product(db, product_id)
  edit_product(db, item, data)
  db.refresh(item)
  return ProjectRead.model_validate(item)


def change_owner(db: Session, product_id: int, owner_id: int) -> None:
  """Called under the product row lock held by Projects."""
  item = get_product(db, product_id, lock=True)
  item.owner_user_id = owner_id
  db.flush()


def get_offers(
  db: Session, product_ids: list[int], *, lock: bool = False
) -> dict[int, ProductOffer]:
  """Skip missing IDs. Lock in ID order for the caller's checkout transaction."""
  if not product_ids:
    return {}
  return {
    row.id: ProductOffer(
      id=row.id,
      title=row.title,
      status=row.status,
      original_price=row.price,
      discount_percent=row.discount_percent,
      final_price=final_price(row.price, row.discount_percent),
      available=row.status == ProductStatus.PUBLISHED,
    )
    for row in ProductRepository(db).offer_rows(product_ids, lock=lock)
  }


def get_offer(
  db: Session, product_id: int, *, lock: bool = False
) -> ProductOffer | None:
  return get_offers(db, [product_id], lock=lock).get(product_id)


def get_owner_id(db: Session, product_id: int, *, lock: bool = False) -> int:
  owner_id = ProductRepository(db).owner_id(product_id, lock=lock)
  if owner_id is None:
    raise NotFound("Product not found")
  return owner_id


def require_build_review(db: Session, product_id: int) -> None:
  item = get_product(db, product_id, lock=True)
  if item.status == ProductStatus.ARCHIVED:
    raise DomainError("Cannot upload to archived product")
  if item.status in {ProductStatus.PUBLISHED, ProductStatus.PENDING_REVIEW}:
    item.status = ProductStatus.DRAFT
    item.moderation_reason = None


def withdraw_without_build(db: Session, product_id: int) -> None:
  """Called under the product lock after the last active file is withdrawn."""
  item = get_product(db, product_id, lock=True)
  if item.status == ProductStatus.PUBLISHED:
    item.status = ProductStatus.DRAFT
