from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AuditLog(Base):
  __tablename__ = "project_audit_logs"
  __table_args__ = (
    sa.Index("ix_audit_product_id", "product_id", "id"),
    {"schema": "projects"},
  )
  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  product_id: Mapped[int] = mapped_column(sa.ForeignKey("catalog.products.id"))
  actor_user_id: Mapped[int] = mapped_column(sa.ForeignKey("identity.users.id"))
  action: Mapped[str] = mapped_column(sa.String(64))
  details: Mapped[dict] = mapped_column(JSONB)
  created_at: Mapped[datetime] = mapped_column(
    sa.DateTime(timezone=True), server_default=sa.func.now()
  )
