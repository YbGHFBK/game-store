from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class WishlistItem(Base):
  __tablename__ = "wishlist_items"
  __table_args__ = (sa.UniqueConstraint("user_id", "product_id"), {"schema": "catalog"})
  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  user_id: Mapped[int] = mapped_column(sa.ForeignKey("identity.users.id"))
  product_id: Mapped[int] = mapped_column(sa.ForeignKey("catalog.products.id"))
  added_at: Mapped[datetime] = mapped_column(
    sa.DateTime(timezone=True), server_default=sa.func.now()
  )
