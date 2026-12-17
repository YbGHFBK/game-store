from sqlalchemy.orm import Session

from app.modules.commerce.repositories import statistics
from app.modules.commerce.schemas.statistics import (
  DailySales,
  Period,
  ProductSales,
  TopQuery,
  Totals,
)
from app.modules.projects.contracts import require_sales_access


def summary(db: Session, period: Period) -> Totals:
  return statistics.summary(db, period)


def sales(db: Session, period: Period) -> list[DailySales]:
  return statistics.daily(db, period)


def top_products(db: Session, period: TopQuery) -> list[ProductSales]:
  return statistics.top(db, period)


def project_totals(
  db: Session, period: Period, product_id: int, user_id: int
) -> Totals:
  require_sales_access(db, product_id, user_id)
  return statistics.project_totals(db, period, product_id)
