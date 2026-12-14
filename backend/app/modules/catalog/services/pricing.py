from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def money(amount: Decimal) -> Decimal:
  """Round non-negative ruble amounts once, at the end of the calculation."""
  if not amount.is_finite() or amount < 0:
    raise ValueError("Invalid monetary amount")
  return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def final_price(price: Decimal, discount_percent: int) -> Decimal:
  if not 0 <= discount_percent <= 100:
    raise ValueError("Discount outside 0..100")
  if price < 0:
    raise ValueError("Negative price")
  return money(price * (100 - discount_percent) / 100)
