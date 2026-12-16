from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class LibraryItem(Base):
  __tablename__ = "library_items"
  __table_args__ = (
    sa.UniqueConstraint("user_id", "product_id"),
    {"schema": "distribution"},
  )
  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  user_id: Mapped[int] = mapped_column(sa.ForeignKey("identity.users.id"))
  product_id: Mapped[int] = mapped_column(sa.ForeignKey("catalog.products.id"))
  order_item_id: Mapped[int] = mapped_column(
    sa.ForeignKey("commerce.order_items.id"), unique=True
  )
  acquired_at: Mapped[datetime] = mapped_column(
    sa.DateTime(timezone=True), server_default=sa.func.now()
  )
