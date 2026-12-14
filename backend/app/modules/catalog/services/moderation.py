from sqlalchemy.orm import Session

from app.api.errors import DomainError
from app.db.transaction import transaction
from app.modules.catalog.schemas.product import ProjectRead
from app.modules.catalog.services.product import get_product
from app.modules.catalog.types import ProductStatus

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
    item.status = target
    item.moderation_reason = reason if target == ProductStatus.REJECTED else None
    return ProjectRead.model_validate(item)
