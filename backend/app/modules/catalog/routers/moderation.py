from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from app.api.dependencies import DbSession
from app.modules.catalog.schemas.product import ProjectRead
from app.modules.catalog.services.moderation import moderate
from app.modules.catalog.services.product import archive_product
from app.modules.catalog.types import ProductStatus
from app.modules.identity.dependencies import require_admin
from app.modules.projects.dependencies import require_project_permission
from app.modules.projects.types import PermissionCode

router = APIRouter(tags=["Product moderation"])


class Rejection(BaseModel):
  model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
  reason: str = Field(min_length=1, max_length=2000)


@router.post(
  "/projects/{product_id}/submit-review",
  dependencies=[Depends(require_project_permission(PermissionCode.SUBMIT_REVIEW))],
)
def submit(product_id: int, db: DbSession) -> ProjectRead:
  return moderate(db, product_id, ProductStatus.PENDING_REVIEW)


@router.post(
  "/projects/{product_id}/archive",
  dependencies=[Depends(require_project_permission(PermissionCode.MANAGE_MEMBERS))],
  response_model=ProjectRead,
)
def archive_project(product_id: int, db: DbSession):
  return archive_product(db, product_id)


@router.post(
  "/admin/products/{product_id}/publish", dependencies=[Depends(require_admin)]
)
def publish(product_id: int, db: DbSession) -> ProjectRead:
  return moderate(db, product_id, ProductStatus.PUBLISHED)


@router.post(
  "/admin/products/{product_id}/reject", dependencies=[Depends(require_admin)]
)
def reject(product_id: int, data: Rejection, db: DbSession) -> ProjectRead:
  return moderate(db, product_id, ProductStatus.REJECTED, data.reason)
