from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.modules.catalog.models.wishlist import WishlistItem


class WishlistRepository:
  def __init__(self, db: Session):
    self.db = db

  def page(self, uid: int, offset: int, limit: int) -> list[WishlistItem]:
    stmt = (
      select(WishlistItem)
      .where(WishlistItem.user_id == uid)
      .order_by(WishlistItem.id.desc())
      .offset(offset)
      .limit(limit)
    )
    return list(self.db.scalars(stmt))

  def add(self, uid: int, pid: int) -> WishlistItem:
    item = WishlistItem(user_id=uid, product_id=pid)
    self.db.add(item)
    self.db.flush()
    return item

  def remove(self, uid: int, pid: int) -> bool:
    stmt = (
      delete(WishlistItem)
      .where(WishlistItem.user_id == uid, WishlistItem.product_id == pid)
      .returning(WishlistItem.id)
    )
    return self.db.scalar(stmt) is not None

  def product_ids(self, user_id: int) -> set[int]:
    statement = select(WishlistItem.product_id).where(WishlistItem.user_id == user_id)

    return set(self.db.scalars(statement))
