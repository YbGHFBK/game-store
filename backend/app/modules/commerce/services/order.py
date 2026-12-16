from sqlalchemy.orm import Session

from app.api.errors import DomainError
from app.modules.catalog.contracts import get_offers
from app.modules.catalog.schemas.offer import ProductOffer


def eligible_offers(db: Session, ids: list[int]) -> list[ProductOffer]:
  if not ids:
    raise DomainError("Empty cart")
  offers = get_offers(db, ids, lock=True)
  if any(pid not in offers or not offers[pid].available for pid in ids):
    raise DomainError("Product unavailable")
  return [offers[pid] for pid in ids]
