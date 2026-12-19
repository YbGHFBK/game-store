"""add catalog and order indexes

Revision ID: 6dc447e10859
Revises: 559204b4c2d8
Create Date: 2026-12-18 16:44:32.549958

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "6dc447e10859"
down_revision: Union[str, Sequence[str], None] = "559204b4c2d8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
  """Upgrade schema."""
  op.create_index(
    "ix_products_status_id",
    "products",
    ["status", "id"],
    unique=False,
    schema="catalog",
  )
  op.create_index(
    "ix_order_items_product_id",
    "order_items",
    ["product_id"],
    unique=False,
    schema="commerce",
  )
  op.create_index(
    "ix_orders_user_id_id", "orders", ["user_id", "id"], unique=False, schema="commerce"
  )


def downgrade() -> None:
  """Downgrade schema."""
  op.drop_index("ix_orders_user_id_id", table_name="orders", schema="commerce")
  op.drop_index(
    "ix_order_items_product_id", table_name="order_items", schema="commerce"
  )
  op.drop_index("ix_products_status_id", table_name="products", schema="catalog")
