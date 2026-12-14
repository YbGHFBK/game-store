"""Catalog images"""

import sqlalchemy as sa
from alembic import op

revision = "284a96ae2877"
down_revision = "71e32b8c20f9"
branch_labels = None
depends_on = None


def upgrade():
  op.create_table(
    "product_images",
    sa.Column("id", sa.BigInteger, primary_key=True),
    sa.Column(
      "product_id", sa.BigInteger, sa.ForeignKey("catalog.products.id"), nullable=False
    ),
    sa.Column("file_path", sa.String(64), nullable=False, unique=True),
    sa.Column("image_type", sa.String(16), nullable=False),
    sa.Column("sort_order", sa.Integer, server_default="0", nullable=False),
    sa.Column(
      "created_at",
      sa.DateTime(timezone=True),
      server_default=sa.func.now(),
      nullable=False,
    ),
    sa.CheckConstraint(
      "image_type IN ('cover','screenshot')", name="ck_product_image_type"
    ),
    sa.CheckConstraint("sort_order>=0", name="ck_image_order"),
    schema="catalog",
  )
  op.create_index(
    "ix_catalog_product_images_product_id",
    "product_images",
    ["product_id"],
    schema="catalog",
  )


def downgrade():
  op.drop_table("product_images", schema="catalog")
