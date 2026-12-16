from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Payment(Base):
  __tablename__ = "payments"
  __table_args__ = (
    sa.CheckConstraint(
      "amount>=0 AND amount <> 'NaN'::numeric", name="ck_payments_amount"
    ),
    sa.CheckConstraint(
      "status IN ('pending','succeeded','failed')", name="ck_payments_status"
    ),
    sa.CheckConstraint(
      "(status='pending')=(completed_at IS NULL)", name="ck_payments_completion"
    ),
    sa.UniqueConstraint("order_id", "idempotency_key"),
    sa.Index(
      "uq_successful_payment",
      "order_id",
      unique=True,
      postgresql_where=sa.text("status='succeeded'"),
    ),
    {"schema": "commerce"},
  )
  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  order_id: Mapped[int] = mapped_column(sa.ForeignKey("commerce.orders.id"))
  amount: Mapped[Decimal] = mapped_column(sa.Numeric(12, 2))
  payment_method: Mapped[str] = mapped_column(sa.String(24))
  status: Mapped[str] = mapped_column(sa.String(12), server_default="pending")
  transaction_id: Mapped[UUID] = mapped_column(default=uuid4, unique=True)
  idempotency_key: Mapped[str] = mapped_column(sa.String(128))
  created_at: Mapped[datetime] = mapped_column(
    sa.DateTime(timezone=True), server_default=sa.func.now()
  )
  completed_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
