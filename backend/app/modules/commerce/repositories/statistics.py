from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.commerce.models.order import Order
from app.modules.commerce.models.payment import Payment
from app.modules.commerce.schemas.statistics import DailySales, Period, Totals


def paid(period: Period):
  conditions = [Order.status == "paid", Payment.status == "succeeded"]
  if period.start:
    conditions.append(Payment.completed_at >= period.start)
  if period.end:
    conditions.append(Payment.completed_at < period.end)
  return conditions


def summary(db: Session, period: Period) -> Totals:
  # Aggregate payments before any joins to individual items.
  stmt = (
    select(func.sum(Payment.amount), func.count())
    .join(Order, Order.id == Payment.order_id)
    .where(*paid(period))
  )
  amount, count = db.execute(stmt).one()
  return Totals(
    revenue=amount if amount is not None else Decimal("0.00"), order_count=count
  )


def daily(db: Session, period: Period) -> list[DailySales]:
  day = func.date(func.timezone("UTC", Payment.completed_at))
  stmt = (
    select(day, func.sum(Payment.amount), func.count())
    .join(Order, Order.id == Payment.order_id)
    .where(*paid(period))
    .group_by(day)
    .order_by(day)
  )
  return [
    DailySales(day=d, revenue=amount, order_count=count)
    for d, amount, count in db.execute(stmt)
  ]
