"""Store system requirements per platform"""

import sqlalchemy as sa
from alembic import op

revision = "eda3247c8ca1"
down_revision = "ab17690821ac"
branch_labels = None
depends_on = None


def upgrade():
  op.create_table(
    "system_requirements",
    sa.Column("id", sa.BigInteger, primary_key=True),
    sa.Column(
      "product_id",
      sa.BigInteger,
      sa.ForeignKey("catalog.products.id", ondelete="CASCADE"),
      nullable=False,
    ),
    sa.Column("platform", sa.String(64), nullable=False),
    sa.Column("requirement_type", sa.String(16), nullable=False),
    sa.Column("os", sa.String),
    sa.Column("processor", sa.String),
    sa.Column("graphics", sa.String),
    sa.Column("memory_mb", sa.Integer),
    sa.Column("storage_mb", sa.Integer),
    sa.Column("additional_notes", sa.String),
    sa.UniqueConstraint("product_id", "platform", "requirement_type"),
    sa.CheckConstraint(
      "requirement_type IN ('minimum','recommended')", name="ck_requirement_type"
    ),
    sa.CheckConstraint("memory_mb > 0 AND storage_mb > 0", name="ck_requirement_sizes"),
    schema="catalog",
  )


def downgrade():
  op.drop_table("system_requirements", schema="catalog")
