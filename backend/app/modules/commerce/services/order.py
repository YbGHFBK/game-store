from decimal import Decimal

from sqlalchemy.orm import Session

from app.api.errors import DomainError
from app.modules.catalog.contracts import get_offers
from app.modules.catalog.schemas.offer import ProductOffer
from app.modules.commerce.models.order import OrderItem


def eligible_offers(db: Session, ids: list[int]) -> list[ProductOffer]:
  if not ids:
    raise DomainError("Empty cart")
  offers = get_offers(db, ids, lock=True)
  if any(pid not in offers or not offers[pid].available for pid in ids):
    raise DomainError("Product unavailable")
  return [offers[pid] for pid in ids]


def snapshot(offers: list[ProductOffer]) -> tuple[list[OrderItem], Decimal]:
  items = [
    OrderItem(
      product_id=o.id,
      product_title=o.title,
      original_price=o.original_price,
      discount_percent=o.discount_percent,
      final_price=o.final_price,
    )
    for o in offers
  ]
  total = sum((item.final_price for item in items), Decimal("0.00"))
  if total > Decimal("9999999999.99"):
    raise DomainError("Order total exceeds limit")
  return items, total
