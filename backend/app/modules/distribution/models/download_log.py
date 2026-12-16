from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class DownloadLog(Base):
  __tablename__ = "download_logs"
  __table_args__ = {"schema": "distribution"}
  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  user_id: Mapped[int] = mapped_column(sa.ForeignKey("identity.users.id"), index=True)
  product_file_id: Mapped[int] = mapped_column(
    sa.ForeignKey("distribution.product_files.id"), index=True
  )
  requested_at: Mapped[datetime] = mapped_column(
    sa.DateTime(timezone=True), server_default=sa.func.now()
  )
