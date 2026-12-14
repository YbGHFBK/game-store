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


role_permissions = sa.Table(
  "project_role_permissions",
  Base.metadata,
  sa.Column("role_id", sa.ForeignKey("projects.project_roles.id"), primary_key=True),
  sa.Column(
    "permission_id", sa.ForeignKey("projects.project_permissions.id"), primary_key=True
  ),
  schema="projects",
)


class Permission(Base):
  __tablename__ = "project_permissions"
  __table_args__ = {"schema": "projects"}
  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  code: Mapped[str] = mapped_column(sa.String(64), unique=True)


class Role(Base):
  permissions: Mapped[list[Permission]] = relationship(
    secondary=role_permissions, lazy="selectin"
  )
  __tablename__ = "project_roles"
  __table_args__ = (
    sa.CheckConstraint("code IN ('developer','publisher')", name="ck_project_role"),
    {"schema": "projects"},
  )
  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  code: Mapped[str] = mapped_column(sa.String(32), unique=True)


member_permissions = sa.Table(
  "project_member_permissions",
  Base.metadata,
  sa.Column(
    "member_id",
    sa.ForeignKey("projects.project_members.id", ondelete="CASCADE"),
    primary_key=True,
  ),
  sa.Column(
    "permission_id", sa.ForeignKey("projects.project_permissions.id"), primary_key=True
  ),
  schema="projects",
)


class Member(Base):
  grants: Mapped[list[Permission]] = relationship(
    secondary=member_permissions, lazy="selectin", order_by=Permission.code
  )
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
