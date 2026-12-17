from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, REAL
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ProductEmbedding(Base):
  __tablename__ = "product_embeddings"

  __table_args__ = (
    sa.CheckConstraint(
      "array_ndims(embedding) = 1 AND cardinality(embedding) = 384",
      name="ck_product_embeddings_dimension",
    ),
    sa.CheckConstraint(
      "array_position(embedding, NULL) IS NULL",
      name="ck_product_embeddings_no_nulls",
    ),
    {"schema": "catalog"},
  )

  product_id: Mapped[int] = mapped_column(
    sa.BigInteger,
    sa.ForeignKey("catalog.products.id", ondelete="CASCADE"),
    primary_key=True,
    autoincrement=False,
  )

  model_version: Mapped[str] = mapped_column(sa.String(255))

  text_hash: Mapped[str] = mapped_column(sa.String(64))

  embedding: Mapped[list[float]] = mapped_column(ARRAY(REAL, dimensions=1))

  updated_at: Mapped[datetime] = mapped_column(
    sa.DateTime(timezone=True),
    server_default=sa.func.now(),
    onupdate=sa.func.now(),
  )
