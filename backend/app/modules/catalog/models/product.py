from datetime import date
from decimal import Decimal

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, query_expression, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin
from app.modules.catalog.models.product_image import ProductImage
from app.modules.catalog.models.reference import Category
from app.modules.catalog.types import ProductStatus, ProductType


class Product(TimestampMixin, Base):
  __tablename__ = "products"
  __table_args__ = (
    sa.CheckConstraint(
      "price >= 0 AND price <> 'NaN'::numeric", name="ck_products_price"
    ),
    sa.CheckConstraint(
      "discount_percent BETWEEN 0 AND 100", name="ck_products_discount"
    ),
    sa.CheckConstraint("age_rating BETWEEN 0 AND 18", name="ck_products_age"),
    sa.CheckConstraint("slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name="ck_products_slug"),
    {"schema": "catalog"},
  )
  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  owner_user_id: Mapped[int] = mapped_column(
    sa.ForeignKey("identity.users.id"), index=True
  )
  title: Mapped[str] = mapped_column(sa.String(200))
  slug: Mapped[str] = mapped_column(sa.String(150), unique=True)
  description: Mapped[str] = mapped_column(sa.Text, server_default="")
  product_type: Mapped[ProductType] = mapped_column(
    sa.Enum(
      ProductType,
      values_callable=lambda items: [item.value for item in items],
      native_enum=False,
      create_constraint=True,
      name="ck_products_type",
    )
  )
  developer_id: Mapped[int | None] = mapped_column(
    sa.ForeignKey("catalog.developers.id")
  )
  publisher_id: Mapped[int | None] = mapped_column(
    sa.ForeignKey("catalog.publishers.id")
  )
  price: Mapped[Decimal] = mapped_column(sa.Numeric(12, 2), server_default="0")
  discount_percent: Mapped[int] = mapped_column(sa.SmallInteger, server_default="0")
  release_date: Mapped[date | None]
  age_rating: Mapped[int | None] = mapped_column(sa.SmallInteger)
  status: Mapped[ProductStatus] = mapped_column(
    sa.Enum(
      ProductStatus,
      values_callable=lambda items: [item.value for item in items],
      native_enum=False,
      create_constraint=True,
      name="ck_products_status",
    ),
    server_default="draft",
  )
  moderation_reason: Mapped[str | None] = mapped_column(sa.Text)

  requirements: Mapped[list["SystemRequirement"]] = relationship(
    cascade="all, delete-orphan", order_by="SystemRequirement.id", lazy="selectin"
  )
  average_rating: Mapped[Decimal | None] = query_expression()
  review_count: Mapped[int] = query_expression()
  images: Mapped[list[ProductImage]] = relationship(
    order_by=(ProductImage.sort_order, ProductImage.id), lazy="selectin"
  )
  categories: Mapped[list[Category]] = relationship(
    secondary="catalog.product_categories", order_by=Category.id, lazy="selectin"
  )

  @property
  def category_ids(self) -> list[int]:
    return [category.id for category in self.categories]


product_categories = sa.Table(
  "product_categories",
  Base.metadata,
  sa.Column(
    "product_id",
    sa.ForeignKey("catalog.products.id", ondelete="CASCADE"),
    primary_key=True,
  ),
  sa.Column("category_id", sa.ForeignKey("catalog.categories.id"), primary_key=True),
  schema="catalog",
)


class SystemRequirement(Base):
  __tablename__ = "system_requirements"
  __table_args__ = (
    sa.UniqueConstraint("product_id", "platform", "requirement_type"),
    sa.CheckConstraint(
      "requirement_type IN ('minimum','recommended')", name="ck_requirement_type"
    ),
    sa.CheckConstraint("memory_mb > 0 AND storage_mb > 0", name="ck_requirement_sizes"),
    {"schema": "catalog"},
  )
  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  product_id: Mapped[int] = mapped_column(
    sa.ForeignKey("catalog.products.id", ondelete="CASCADE")
  )
  platform: Mapped[str] = mapped_column(sa.String(64))
  requirement_type: Mapped[str] = mapped_column(sa.String(16))
  os: Mapped[str | None]
  processor: Mapped[str | None]
  graphics: Mapped[str | None]
  memory_mb: Mapped[int | None]
  storage_mb: Mapped[int | None]
  additional_notes: Mapped[str | None]
