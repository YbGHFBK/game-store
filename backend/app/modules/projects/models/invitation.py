from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.modules.projects.models.membership import Role

invitation_roles = sa.Table(
  "project_invitation_roles",
  Base.metadata,
  sa.Column(
    "invitation_id",
    sa.ForeignKey("projects.project_invitations.id", ondelete="CASCADE"),
    primary_key=True,
  ),
  sa.Column("role_id", sa.ForeignKey("projects.project_roles.id"), primary_key=True),
  schema="projects",
)


class Invitation(Base):
  __tablename__ = "project_invitations"
  __table_args__ = (
    sa.CheckConstraint(
      "status IN ('pending','accepted','declined','expired','revoked')",
      name="ck_invitation_status",
    ),
    sa.CheckConstraint("invited_user_id <> invited_by", name="ck_invitation_target"),
    sa.Index(
      "uq_pending_invitation",
      "product_id",
      "invited_user_id",
      unique=True,
      postgresql_where=sa.text("status = 'pending'"),
    ),
    {"schema": "projects"},
  )
  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  product_id: Mapped[int] = mapped_column(sa.ForeignKey("catalog.products.id"))
  invited_user_id: Mapped[int] = mapped_column(
    sa.ForeignKey("identity.users.id"), index=True
  )
  invited_by: Mapped[int] = mapped_column(sa.ForeignKey("identity.users.id"))
  status: Mapped[str] = mapped_column(sa.String(16), server_default="pending")
  expires_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True))
  created_at: Mapped[datetime] = mapped_column(
    sa.DateTime(timezone=True), server_default=sa.func.now()
  )
  resolved_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True))
  roles: Mapped[list[Role]] = relationship(
    secondary=invitation_roles, lazy="selectin", order_by=Role.code
  )
