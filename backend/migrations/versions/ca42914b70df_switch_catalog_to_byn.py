"""Use BYN for current offers, retaining original order snapshots."""

from alembic import op

revision = "ca42914b70df"
down_revision = "6dc447e10859"
branch_labels = None
depends_on = None


def set_currency(default: str, constraint: str) -> None:
  op.drop_constraint("ck_orders_currency", "orders", schema="commerce", type_="check")
  op.alter_column("orders", "currency", schema="commerce", server_default=default)
  op.create_check_constraint(
    "ck_orders_currency", "orders", constraint, schema="commerce"
  )


def upgrade() -> None:
  # NBRB 2026-12-20: 100 RUB = 3.6622 BYN. Round the base price only.
  set_currency("BYN", "currency IN ('BYN','RUB')")
  op.execute("""
    UPDATE catalog.products
    SET price = greatest(0.99, round(price * 0.036622 + 0.01) - 0.01)
    WHERE price > 0
  """)


def downgrade() -> None:
  # Retail rounding is lossy. Never silently relabel BYN amounts as RUB.
  op.execute("""
    DO $$
    BEGIN
      IF EXISTS (SELECT FROM catalog.products WHERE price > 0)
         OR EXISTS (SELECT FROM commerce.orders WHERE currency = 'BYN') THEN
        RAISE EXCEPTION 'Restore the pre-BYN backup to recover original RUB prices';
      END IF;
    END $$;
  """)
  set_currency("RUB", "currency='RUB'")
