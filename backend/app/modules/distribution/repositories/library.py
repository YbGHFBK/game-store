from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.distribution.models.library import LibraryItem


class LibraryRepository:
  def __init__(self, db: Session):
    self.db = db

  def owned(self, user_id: int, ids: list[int]) -> set[int]:
    stmt = select(LibraryItem.product_id).where(
      LibraryItem.user_id == user_id, LibraryItem.product_id.in_(ids)
    )
    return set(self.db.scalars(stmt))

  def add(self, user_id: int, product_id: int, order_item_id: int) -> None:
    self.db.add(
      LibraryItem(user_id=user_id, product_id=product_id, order_item_id=order_item_id)
    )
    self.db.flush()

  def page(self, user_id: int, offset: int, limit: int) -> list[LibraryItem]:
    stmt = (
      select(LibraryItem)
      .where(LibraryItem.user_id == user_id)
      .order_by(LibraryItem.id.desc())
      .offset(offset)
      .limit(limit)
    )
    return list(self.db.scalars(stmt))
