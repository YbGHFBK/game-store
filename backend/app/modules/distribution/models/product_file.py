from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ProductFile(Base):
  __tablename__ = "product_files"
  __table_args__ = (
    sa.UniqueConstraint("product_id", "platform", "version"),
    sa.CheckConstraint("file_size>0", name="ck_product_file_size"),
    sa.CheckConstraint(
      "checksum_sha256 ~ '^[0-9a-f]{64}$'", name="ck_product_file_hash"
    ),
    {"schema": "distribution"},
  )
  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  product_id: Mapped[int] = mapped_column(sa.ForeignKey("catalog.products.id"))
  version: Mapped[str] = mapped_column(sa.String(64))
  platform: Mapped[str] = mapped_column(sa.String(64))
  file_name: Mapped[str] = mapped_column(sa.String(160))
  file_path: Mapped[str] = mapped_column(sa.String(32), unique=True)
  file_size: Mapped[int] = mapped_column(sa.BigInteger)
  checksum_sha256: Mapped[str] = mapped_column(sa.String(64))
  is_active: Mapped[bool] = mapped_column(server_default=sa.false())
  created_at: Mapped[datetime] = mapped_column(
    sa.DateTime(timezone=True), server_default=sa.func.now()
  )
