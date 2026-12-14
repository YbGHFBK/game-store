"""Project invitations and requested roles"""

import sqlalchemy as sa
from alembic import op

revision = "48ba155e36b8"
down_revision = "8cd2b74e3a65"
branch_labels = None
depends_on = None


def upgrade():
  op.create_table(
    "project_invitations",
    sa.Column("id", sa.BigInteger, primary_key=True),
    sa.Column(
      "product_id", sa.BigInteger, sa.ForeignKey("catalog.products.id"), nullable=False
    ),
    sa.Column(
      "invited_user_id", sa.Integer, sa.ForeignKey("identity.users.id"), nullable=False
    ),
    sa.Column(
      "invited_by", sa.Integer, sa.ForeignKey("identity.users.id"), nullable=False
    ),
    sa.Column("status", sa.String(16), nullable=False, server_default="pending"),
    sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column(
      "created_at",
      sa.DateTime(timezone=True),
      nullable=False,
      server_default=sa.func.now(),
    ),
    sa.Column("resolved_at", sa.DateTime(timezone=True)),
    sa.CheckConstraint(
      "status IN ('pending','accepted','declined','expired','revoked')",
      name="ck_invitation_status",
    ),
    sa.CheckConstraint("invited_user_id <> invited_by", name="ck_invitation_target"),
    schema="projects",
  )
  op.create_index(
    "ix_projects_project_invitations_invited_user_id",
    "project_invitations",
    ["invited_user_id"],
    schema="projects",
  )
  op.create_index(
    "uq_pending_invitation",
    "project_invitations",
    ["product_id", "invited_user_id"],
    schema="projects",
    unique=True,
    postgresql_where=sa.text("status = 'pending'"),
  )
  op.create_table(
    "project_invitation_roles",
    sa.Column(
      "invitation_id",
      sa.BigInteger,
      sa.ForeignKey("projects.project_invitations.id", ondelete="CASCADE"),
      primary_key=True,
    ),
    sa.Column(
      "role_id",
      sa.BigInteger,
      sa.ForeignKey("projects.project_roles.id"),
      primary_key=True,
    ),
    schema="projects",
  )


def downgrade():
  op.drop_table("project_invitation_roles", schema="projects")
  op.drop_table("project_invitations", schema="projects")
