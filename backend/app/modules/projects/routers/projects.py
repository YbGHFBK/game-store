from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.api.dependencies import DbSession
from app.modules.catalog.schemas.product import (
  ProductCreate,
  ProductUpdate,
  ProjectRead,
)
from app.modules.identity.dependencies import AdminUser, CurrentUser
from app.modules.identity.roles import UserRole
from app.modules.projects.dependencies import require_project_permission
from app.modules.projects.schemas.membership import AuditRead, OwnershipTransfer
from app.modules.projects.services import projects
from app.modules.projects.services.audit import list_events
from app.modules.projects.services.authorization import effective_permissions
from app.modules.projects.services.membership import leave_project
from app.modules.projects.services.ownership import transfer
from app.modules.projects.types import PermissionCode

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post("", status_code=201)
def create(data: ProductCreate, db: DbSession, user: CurrentUser) -> ProjectRead:
  return projects.create_project(db, user.id, data)


admin_router = APIRouter(prefix="/admin/products", tags=["Admin products"])


@admin_router.post("", status_code=201)
def create_admin_product(
  data: ProductCreate, db: DbSession, user: AdminUser
) -> ProjectRead:
  return projects.create_project(db, user.id, data)


@router.get("")
def my_projects(
  db: DbSession,
  user: CurrentUser,
  offset: int = Query(0, ge=0),
  limit: int = Query(50, ge=1, le=100),
) -> list[ProjectRead]:
  return projects.list_projects(db, user.id, offset, limit)


@router.get("/{product_id}")
def project_detail(product_id: int, db: DbSession, user: CurrentUser) -> ProjectRead:
  return projects.detail(db, product_id, user.id, admin=user.role == UserRole.ADMIN)


@router.patch("/{product_id}")
def update_project(
  product_id: int,
  data: ProductUpdate,
  db: DbSession,
  permissions: Annotated[set[PermissionCode], Depends(require_project_permission())],
) -> ProjectRead:
  return projects.update_project(db, product_id, data, permissions)


@router.get("/{product_id}/permissions/me")
def my_permissions(
  product_id: int, db: DbSession, user: CurrentUser
) -> dict[str, list[PermissionCode]]:
  return {"permissions": sorted(effective_permissions(db, product_id, user.id))}


@router.post("/{product_id}/transfer-ownership", status_code=204)
def transfer_ownership(
  product_id: int, data: OwnershipTransfer, db: DbSession, user: CurrentUser
) -> Response:
  transfer(db, product_id, user.id, data.new_owner_user_id)
  return Response(status_code=204)


@router.post("/{product_id}/leave", status_code=204)
def leave(product_id: int, db: DbSession, user: CurrentUser) -> Response:
  leave_project(db, product_id, user.id)
  return Response(status_code=204)


@router.get("/{product_id}/audit-logs", response_model=list[AuditRead])
def audit_logs(
  product_id: int,
  user: CurrentUser,
  db: DbSession,
  page: int = Query(1, ge=1, le=2147483647),
  limit: int = Query(50, ge=1, le=100),
):
  return list_events(
    db, product_id, user.id, admin=user.role == UserRole.ADMIN, page=page, limit=limit
  )
