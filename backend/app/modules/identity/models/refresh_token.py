from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RefreshToken(Base):
  __tablename__ = "refresh_tokens"
  __table_args__ = {"schema": "identity"}

  id: Mapped[int] = mapped_column(primary_key=True)
  user_id: Mapped[int] = mapped_column(
    sa.ForeignKey("identity.users.id"),
    index=True,
    nullable=False,
  )
  token_hash: Mapped[str] = mapped_column(
    sa.String(64),
    unique=True,
    nullable=False,
  )
  expires_at: Mapped[datetime] = mapped_column(
    sa.DateTime(timezone=True),
    nullable=False,
  )
  revoked_at: Mapped[datetime | None] = mapped_column(
    sa.DateTime(timezone=True),
    nullable=True,
  )
  created_at: Mapped[datetime] = mapped_column(
    sa.DateTime(timezone=True),
    server_default=sa.func.now(),
    nullable=False,
  )
