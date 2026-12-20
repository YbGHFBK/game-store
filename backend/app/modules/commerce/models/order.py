from decimal import Decimal

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin


class Order(TimestampMixin, Base):
  __tablename__ = "orders"
  __table_args__ = (
    sa.Index("ix_orders_user_id_id", "user_id", "id"),
    sa.UniqueConstraint("user_id", "idempotency_key"),
    sa.CheckConstraint(
      "status IN ('pending','paid','cancelled')", name="ck_orders_status"
    ),
    sa.CheckConstraint(
      "total_amount>=0 AND total_amount <> 'NaN'::numeric", name="ck_orders_total"
    ),
    sa.CheckConstraint("currency IN ('BYN','RUB')", name="ck_orders_currency"),
    {"schema": "commerce"},
  )
  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  user_id: Mapped[int] = mapped_column(sa.ForeignKey("identity.users.id"))
  status: Mapped[str] = mapped_column(sa.String(12), server_default="pending")
  total_amount: Mapped[Decimal] = mapped_column(sa.Numeric(12, 2))
  currency: Mapped[str] = mapped_column(sa.String(3), server_default="BYN")
  idempotency_key: Mapped[str] = mapped_column(sa.String(128))
  items: Mapped[list["OrderItem"]] = relationship(
    lazy="selectin", order_by="OrderItem.id"
  )


class OrderItem(Base):
  __tablename__ = "order_items"
  __table_args__ = (
    sa.Index("ix_order_items_product_id", "product_id"),
    sa.UniqueConstraint("order_id", "product_id"),
    sa.CheckConstraint(
      "original_price>=0 AND original_price <> 'NaN'::numeric AND final_price=round(original_price*(100-discount_percent)/100,2)",
      name="ck_order_item_price",
    ),
    sa.CheckConstraint(
      "discount_percent BETWEEN 0 AND 100", name="ck_order_item_discount"
    ),
    {"schema": "commerce"},
  )
  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  order_id: Mapped[int] = mapped_column(sa.ForeignKey("commerce.orders.id"))
  product_id: Mapped[int] = mapped_column(sa.ForeignKey("catalog.products.id"))
  product_title: Mapped[str] = mapped_column(sa.String(200))
  original_price: Mapped[Decimal] = mapped_column(sa.Numeric(12, 2))
  discount_percent: Mapped[int] = mapped_column(sa.SmallInteger)
  final_price: Mapped[Decimal] = mapped_column(sa.Numeric(12, 2))
