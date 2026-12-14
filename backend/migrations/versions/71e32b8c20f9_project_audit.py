"""Project access history"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "71e32b8c20f9"
down_revision = "48ba155e36b8"
branch_labels = None
depends_on = None


def upgrade():
  op.create_table(
    "project_audit_logs",
    sa.Column("id", sa.BigInteger, primary_key=True),
    sa.Column(
      "product_id", sa.BigInteger, sa.ForeignKey("catalog.products.id"), nullable=False
    ),
    sa.Column(
      "actor_user_id", sa.Integer, sa.ForeignKey("identity.users.id"), nullable=False
    ),
    sa.Column("action", sa.String(64), nullable=False),
    sa.Column("details", postgresql.JSONB(), nullable=False),
    sa.Column(
      "created_at",
      sa.DateTime(timezone=True),
      nullable=False,
      server_default=sa.func.now(),
    ),
    schema="projects",
  )
  op.create_index(
    "ix_audit_product_id", "project_audit_logs", ["product_id", "id"], schema="projects"
  )


def downgrade():
  op.drop_table("project_audit_logs", schema="projects")
