import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.mixins import TimestampMixin
from app.modules.identity.roles import UserRole


class User(TimestampMixin, Base):
  __tablename__ = "users"
  __table_args__ = (
    sa.CheckConstraint("role IN ('user', 'admin')", name="ck_users_role"),
    {"schema": "identity"},
  )

  id: Mapped[int] = mapped_column(primary_key=True)
  username: Mapped[str] = mapped_column(sa.String(64), unique=True, nullable=False)
  email: Mapped[str] = mapped_column(sa.String(254), unique=True, nullable=False)
  password_hash: Mapped[str] = mapped_column(sa.Text, nullable=False)
  role: Mapped[UserRole] = mapped_column(
    sa.Enum(
      UserRole,
      native_enum=False,
      values_callable=lambda roles: [role.value for role in roles],
      validate_strings=True,
    ),
    server_default=sa.text("'user'"),
    nullable=False,
  )
  is_active: Mapped[bool] = mapped_column(
    sa.Boolean,
    server_default=sa.true(),
    nullable=False,
  )
