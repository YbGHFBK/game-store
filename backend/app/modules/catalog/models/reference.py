import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Developer(Base):
  __tablename__ = "developers"
  __table_args__ = {"schema": "catalog"}

  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  name: Mapped[str] = mapped_column(sa.String(150), unique=True, nullable=False)
  description: Mapped[str | None] = mapped_column(sa.Text)
  website: Mapped[str | None] = mapped_column(sa.String(2048))


class Publisher(Base):
  __tablename__ = "publishers"
  __table_args__ = {"schema": "catalog"}

  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  name: Mapped[str] = mapped_column(sa.String(150), unique=True, nullable=False)
  description: Mapped[str | None] = mapped_column(sa.Text)
  website: Mapped[str | None] = mapped_column(sa.String(2048))


class Category(Base):
  __tablename__ = "categories"
  __table_args__ = {"schema": "catalog"}

  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  name: Mapped[str] = mapped_column(sa.String(100), unique=True, nullable=False)
  slug: Mapped[str] = mapped_column(sa.String(100), unique=True, nullable=False)
  description: Mapped[str | None] = mapped_column(sa.Text)
