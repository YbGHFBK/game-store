from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def money(amount: Decimal) -> Decimal:
  """Round non-negative ruble amounts once, at the end of the calculation."""
  if not amount.is_finite() or amount < 0:
    raise ValueError("Invalid monetary amount")
  return amount.quantize(CENT, rounding=ROUND_HALF_UP)
