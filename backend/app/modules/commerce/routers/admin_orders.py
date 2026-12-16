from typing import Literal

from fastapi import APIRouter, Query

from app.api.dependencies import DbSession
from app.modules.commerce.schemas.order import AdminOrderRead
from app.modules.commerce.services import order
from app.modules.identity.dependencies import AdminUser

router = APIRouter(tags=["Admin orders"])


@router.get("/admin/orders", response_model=list[AdminOrderRead])
def listing(
  db: DbSession,
  user: AdminUser,
  status: Literal["pending", "paid", "cancelled"] | None = None,
  offset: int = Query(0, ge=0, le=2147483647),
  limit: int = Query(50, ge=1, le=100),
):
  return order.admin_page(db, status, offset, limit)
