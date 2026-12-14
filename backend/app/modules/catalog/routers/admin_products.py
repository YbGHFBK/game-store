from fastapi import APIRouter, Depends, Query

from app.api.dependencies import DbSession
from app.modules.catalog.schemas.product import ProductUpdate, ProjectRead
from app.modules.catalog.services.product import (
  admin_update,
  archive_product,
  get_product,
  list_products,
)
from app.modules.catalog.types import ProductStatus
from app.modules.identity.dependencies import require_admin

router = APIRouter(
  prefix="/admin/products",
  tags=["Admin products"],
  dependencies=[Depends(require_admin)],
)


@router.get("", response_model=list[ProjectRead])
def products(
  db: DbSession,
  status: ProductStatus | None = None,
  offset: int = Query(0, ge=0),
  limit: int = Query(50, ge=1, le=100),
):
  return list_products(db, status, offset, limit)


@router.get("/{product_id}", response_model=ProjectRead)
def product(product_id: int, db: DbSession):
  return get_product(db, product_id)


@router.patch("/{product_id}", response_model=ProjectRead)
def update(product_id: int, data: ProductUpdate, db: DbSession):
  return admin_update(db, product_id, data)


@router.post("/{product_id}/archive", response_model=ProjectRead)
def archive(product_id: int, db: DbSession):
  return archive_product(db, product_id)
