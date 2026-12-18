from sqlalchemy.orm import Session

from app.api.errors import DomainError
from app.db.transaction import transaction
from app.modules.catalog.models.product import Product
from app.modules.catalog.schemas.product import ProjectRead
from app.modules.catalog.services.embeddings import refresh_embedding
from app.modules.catalog.services.product import get_product
from app.modules.catalog.types import ProductStatus
from app.modules.distribution.contracts import has_active_build

TRANSITIONS = {
  ProductStatus.PENDING_REVIEW: {ProductStatus.DRAFT, ProductStatus.REJECTED},
  ProductStatus.PUBLISHED: {ProductStatus.PENDING_REVIEW},
  ProductStatus.REJECTED: {ProductStatus.PENDING_REVIEW},
}


def moderate(
  db: Session, product_id: int, target: ProductStatus, reason: str | None = None
) -> ProjectRead:
  with transaction(db):
    item = get_product(db, product_id, lock=True)
    if item.status not in TRANSITIONS[target]:
      raise DomainError("Invalid moderation transition")
    if target == ProductStatus.REJECTED and not (reason and reason.strip()):
      raise DomainError("Rejection reason required")
    if target in (ProductStatus.PENDING_REVIEW, ProductStatus.PUBLISHED):
      validate_card(item)
    if target == ProductStatus.PUBLISHED:
      if not has_active_build(db, product_id):
        raise DomainError("An active build is required before publication")

      refresh_embedding(db, item)

    item.status = target
    item.moderation_reason = reason if target == ProductStatus.REJECTED else None
    return ProjectRead.model_validate(item)


def validate_card(item: Product) -> None:
  if (
    not item.title.strip()
    or not item.description.strip()
    or not item.developer_id
    or not item.categories
  ):
    raise DomainError("Title, description, developer and category required")
  if item.price is None or item.price < 0 or not 0 <= item.discount_percent <= 100:
    raise DomainError("Invalid price or discount")
  if not any(r.requirement_type == "minimum" for r in item.requirements):
    raise DomainError("Minimum system requirements required")
