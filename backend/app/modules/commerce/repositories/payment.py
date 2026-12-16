from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.commerce.models.payment import Payment


class PaymentRepository:
  def __init__(self, db: Session):
    self.db = db

  def create(self, order_id: int, amount: Decimal, method: str, key: str) -> Payment:
    payment = Payment(
      order_id=order_id, amount=amount, payment_method=method, idempotency_key=key
    )
    self.db.add(payment)
    self.db.flush()
    return payment

  def successful(self, order_id: int) -> Payment | None:
    return self.db.scalar(
      select(Payment).where(Payment.order_id == order_id, Payment.status == "succeeded")
    )

  def by_key(self, order_id: int, key: str) -> Payment | None:
    return self.db.scalar(
      select(Payment).where(
        Payment.order_id == order_id, Payment.idempotency_key == key
      )
    )

  def history(self, order_id: int, offset: int, limit: int) -> list[Payment]:
    stmt = (
      select(Payment)
      .where(Payment.order_id == order_id)
      .order_by(Payment.id.desc())
      .offset(offset)
      .limit(limit)
    )
    return list(self.db.scalars(stmt))
