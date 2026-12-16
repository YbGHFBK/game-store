from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.errors import NotFound
from app.modules.commerce.models.order import Order


class OrderRepository:
  def __init__(self, db: Session):
    self.db = db

  def save(self, order: Order) -> None:
    self.db.add(order)
    self.db.flush()

  def find(self, user_id: int, key: str) -> Order | None:
    return self.db.scalar(
      select(Order).where(Order.user_id == user_id, Order.idempotency_key == key)
    )

  def get(self, user_id: int, order_id: int, *, lock: bool = False) -> Order:
    stmt = select(Order).where(Order.user_id == user_id, Order.id == order_id)
    if lock:
      stmt = stmt.with_for_update().execution_options(populate_existing=True)
    order = self.db.scalar(stmt)
    if order is None:
      raise NotFound("Order not found")
    return order

  def history(self, user_id: int, offset: int, limit: int) -> list[Order]:
    return list(
      self.db.scalars(
        select(Order)
        .where(Order.user_id == user_id)
        .order_by(Order.id.desc())
        .offset(offset)
        .limit(limit)
      )
    )

  def admin_page(self, status: str | None, offset: int, limit: int) -> list[Order]:
    stmt = select(Order)
    if status is not None:
      stmt = stmt.where(Order.status == status)
    return list(
      self.db.scalars(stmt.order_by(Order.id.desc()).offset(offset).limit(limit))
    )
