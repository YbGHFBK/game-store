"""Link products to categories"""

import sqlalchemy as sa
from alembic import op

revision = "ab17690821ac"
down_revision = "7aa836ec8390"
branch_labels = None
depends_on = None


def upgrade():
  op.create_table(
    "product_categories",
    sa.Column(
      "product_id",
      sa.BigInteger,
      sa.ForeignKey("catalog.products.id", ondelete="CASCADE"),
      primary_key=True,
    ),
    sa.Column(
      "category_id",
      sa.BigInteger,
      sa.ForeignKey("catalog.categories.id"),
      primary_key=True,
    ),
    schema="catalog",
  )


def downgrade():
  op.drop_table("product_categories", schema="catalog")
