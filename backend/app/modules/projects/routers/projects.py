from fastapi import APIRouter, Query

from app.api.dependencies import DbSession
from app.modules.catalog.schemas.product import ProductCreate, ProjectRead
from app.modules.identity.dependencies import AdminUser, CurrentUser
from app.modules.identity.roles import UserRole
from app.modules.projects.services import projects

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
