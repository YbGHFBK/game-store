from sqlalchemy.orm import Session

from app.api.errors import NotFound
from app.db.transaction import transaction
from app.modules.catalog.contracts import get_offer, get_offers
from app.modules.catalog.repositories.wishlist import WishlistRepository
from app.modules.catalog.schemas.wishlist import WishlistEntry


def listing(db: Session, uid: int, offset: int, limit: int) -> list[WishlistEntry]:
  items = WishlistRepository(db).page(uid, offset, limit)
  offers = get_offers(db, [item.product_id for item in items])
  result = []
  for item in items:
    offer = offers.get(item.product_id)
    entry = WishlistEntry(
      product_id=item.product_id, added_at=item.added_at, available=False
    )
    if offer and offer.available:
      entry.available = True
      entry.title = offer.title
      entry.final_price = offer.final_price
    result.append(entry)
  return result


def add(db: Session, uid: int, pid: int) -> WishlistEntry:
  with transaction(db):
    offer = get_offer(db, pid, lock=True)
    if not offer or not offer.available:
      raise NotFound("Product unavailable")
    item = WishlistRepository(db).add(uid, pid)
    return WishlistEntry(
      product_id=pid,
      added_at=item.added_at,
      available=True,
      title=offer.title,
      final_price=offer.final_price,
    )


def remove(db: Session, uid: int, pid: int) -> None:
  with transaction(db):
    if not WishlistRepository(db).remove(uid, pid):
      raise NotFound("Wishlist item not found")
