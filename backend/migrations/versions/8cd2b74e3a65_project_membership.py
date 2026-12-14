"""Project membership and permission presets"""

import sqlalchemy as sa
from alembic import op

revision = "8cd2b74e3a65"
down_revision = "eda3247c8ca1"
branch_labels = None
depends_on = None


def upgrade():
  op.create_table(
    "project_members",
    sa.Column("id", sa.BigInteger, primary_key=True),
    sa.Column(
      "product_id", sa.BigInteger, sa.ForeignKey("catalog.products.id"), nullable=False
    ),
    sa.Column(
      "user_id", sa.Integer, sa.ForeignKey("identity.users.id"), nullable=False
    ),
    sa.Column(
      "joined_at",
      sa.DateTime(timezone=True),
      nullable=False,
      server_default=sa.func.now(),
    ),
    sa.UniqueConstraint("product_id", "user_id"),
    schema="projects",
  )
  op.create_index(
    "ix_projects_project_members_user_id",
    "project_members",
    ["user_id"],
    schema="projects",
  )
  roles = op.create_table(
    "project_roles",
    sa.Column("id", sa.BigInteger, primary_key=True),
    sa.Column("code", sa.String(32), nullable=False, unique=True),
    sa.CheckConstraint("code IN ('developer','publisher')", name="ck_project_role"),
    schema="projects",
  )
  permissions = op.create_table(
    "project_permissions",
    sa.Column("id", sa.BigInteger, primary_key=True),
    sa.Column("code", sa.String(64), nullable=False, unique=True),
    schema="projects",
  )
  for suffix, target in [("roles", "role"), ("permissions", "permission")]:
    op.create_table(
      "project_member_" + suffix,
      sa.Column(
        "member_id",
        sa.BigInteger,
        sa.ForeignKey("projects.project_members.id", ondelete="CASCADE"),
        primary_key=True,
      ),
      sa.Column(
        target + "_id",
        sa.BigInteger,
        sa.ForeignKey("projects.project_" + suffix + ".id"),
        primary_key=True,
      ),
      schema="projects",
    )
  mapping = op.create_table(
    "project_role_permissions",
    sa.Column(
      "role_id",
      sa.BigInteger,
      sa.ForeignKey("projects.project_roles.id"),
      primary_key=True,
    ),
    sa.Column(
      "permission_id",
      sa.BigInteger,
      sa.ForeignKey("projects.project_permissions.id"),
      primary_key=True,
    ),
    schema="projects",
  )
  codes = [
    "edit_metadata",
    "manage_images",
    "edit_requirements",
    "upload_builds",
    "manage_versions",
    "manage_prices",
    "manage_discounts",
    "view_sales",
    "submit_review",
    "manage_members",
  ]
  op.bulk_insert(roles, [{"code": "developer"}, {"code": "publisher"}])
  op.bulk_insert(permissions, [{"code": code} for code in codes])
  for role, preset in {
    "developer": codes[:5],
    "publisher": codes[:2] + codes[5:9],
  }.items():
    op.execute(
      mapping.insert().from_select(
        ["role_id", "permission_id"],
        sa.select(roles.c.id, permissions.c.id)
        .select_from(roles.join(permissions, sa.true()))
        .where(roles.c.code == role, permissions.c.code.in_(preset)),
      )
    )


def downgrade():
  for table in (
    "project_role_permissions",
    "project_member_permissions",
    "project_member_roles",
    "project_permissions",
    "project_roles",
    "project_members",
  ):
    op.drop_table(table, schema="projects")
