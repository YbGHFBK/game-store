from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.mixins import TimestampMixin


class Cart(TimestampMixin, Base):
  __tablename__ = "carts"
  __table_args__ = {"schema": "commerce"}
  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  user_id: Mapped[int] = mapped_column(sa.ForeignKey("identity.users.id"), unique=True)


class CartItem(Base):
  __tablename__ = "cart_items"
  __table_args__ = (
    sa.UniqueConstraint("cart_id", "product_id"),
    {"schema": "commerce"},
  )
  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  cart_id: Mapped[int] = mapped_column(
    sa.ForeignKey("commerce.carts.id", ondelete="CASCADE")
  )
  product_id: Mapped[int] = mapped_column(sa.ForeignKey("catalog.products.id"))
  added_at: Mapped[datetime] = mapped_column(
    sa.DateTime(timezone=True), server_default=sa.func.now()
  )
