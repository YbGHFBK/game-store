from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ProductImage(Base):
  __tablename__ = "product_images"
  __table_args__ = (
    sa.CheckConstraint(
      "image_type IN ('cover','screenshot')", name="ck_product_image_type"
    ),
    sa.CheckConstraint("sort_order>=0", name="ck_image_order"),
    {"schema": "catalog"},
  )
  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  product_id: Mapped[int] = mapped_column(
    sa.ForeignKey("catalog.products.id"), index=True
  )
  file_path: Mapped[str] = mapped_column(sa.String(64), unique=True)
  image_type: Mapped[str] = mapped_column(sa.String(16))
  sort_order: Mapped[int] = mapped_column(server_default="0")
  created_at: Mapped[datetime] = mapped_column(
    sa.DateTime(timezone=True), server_default=sa.func.now()
  )
