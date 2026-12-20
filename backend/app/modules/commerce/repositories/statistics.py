from decimal import Decimal

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.modules.commerce.models.order import Order, OrderItem
from app.modules.commerce.models.payment import Payment
from app.modules.commerce.schemas.statistics import (
  DailySales,
  Period,
  ProductSales,
  TopQuery,
  Totals,
)


def paid(period: Period):
  conditions = [
    Order.currency == period.currency,
    Order.status == "paid",
    Payment.status == "succeeded",
  ]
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
    currency=period.currency,
    revenue=amount if amount is not None else Decimal("0.00"),
    order_count=count,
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
    DailySales(currency=period.currency, day=d, revenue=amount, order_count=count)
    for d, amount, count in db.execute(stmt)
  ]


def top(db: Session, period: TopQuery) -> list[ProductSales]:
  stmt = text("""
 SELECT i.product_id, count(*) AS units, sum(i.final_price) AS revenue
 FROM commerce.order_items AS i
 JOIN commerce.orders AS o ON o.id=i.order_id AND o.status='paid'
 JOIN commerce.payments AS p ON p.order_id=o.id AND p.status='succeeded'
 WHERE o.currency = :currency AND p.completed_at >= coalesce(CAST(:start AS timestamptz), '-infinity'::timestamptz)
 AND p.completed_at < coalesce(CAST(:end AS timestamptz), 'infinity'::timestamptz)
 GROUP BY i.product_id
 ORDER BY units DESC, revenue DESC, i.product_id
 LIMIT :limit
 """)
  return [
    ProductSales(currency=period.currency, **row)
    for row in db.execute(stmt, period.model_dump()).mappings()
  ]


def project_totals(db: Session, period: Period, product_id: int) -> Totals:
  # Only this project's order lines may contribute to its revenue.
  stmt = (
    select(func.sum(OrderItem.final_price), func.count())
    .select_from(OrderItem)
    .join(Order, Order.id == OrderItem.order_id)
    .join(Payment, Payment.order_id == Order.id)
    .where(OrderItem.product_id == product_id, *paid(period))
  )
  amount, count = db.execute(stmt).one()
  return Totals(
    currency=period.currency,
    revenue=amount if amount is not None else Decimal("0.00"),
    order_count=count,
  )
