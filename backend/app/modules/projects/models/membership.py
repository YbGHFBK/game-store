from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

member_roles = sa.Table(
  "project_member_roles",
  Base.metadata,
  sa.Column(
    "member_id",
    sa.ForeignKey("projects.project_members.id", ondelete="CASCADE"),
    primary_key=True,
  ),
  sa.Column("role_id", sa.ForeignKey("projects.project_roles.id"), primary_key=True),
  schema="projects",
)


class Role(Base):
  __tablename__ = "project_roles"
  __table_args__ = (
    sa.CheckConstraint("code IN ('developer','publisher')", name="ck_project_role"),
    {"schema": "projects"},
  )
  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  code: Mapped[str] = mapped_column(sa.String(32), unique=True)


class Member(Base):
  __tablename__ = "project_members"
  __table_args__ = (
    sa.UniqueConstraint("product_id", "user_id"),
    {"schema": "projects"},
  )
  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  product_id: Mapped[int] = mapped_column(sa.ForeignKey("catalog.products.id"))
  user_id: Mapped[int] = mapped_column(sa.ForeignKey("identity.users.id"), index=True)
  joined_at: Mapped[datetime] = mapped_column(
    sa.DateTime(timezone=True), server_default=sa.func.now()
  )
  roles: Mapped[list[Role]] = relationship(
    secondary=member_roles, lazy="selectin", order_by=Role.code
  )
