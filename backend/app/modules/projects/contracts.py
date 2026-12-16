from sqlalchemy.orm import Session

from app.api.errors import Forbidden
from app.modules.projects.services.authorization import effective_permissions
from app.modules.projects.types import PermissionCode


def require_build_access(
  db: Session, product_id: int, user_id: int, *, manage: bool = False
) -> None:
  code = PermissionCode.MANAGE_VERSIONS if manage else PermissionCode.UPLOAD_BUILDS
  if code not in effective_permissions(db, product_id, user_id, lock=True):
    raise Forbidden("Missing build permission")


def require_sales_access(db: Session, product_id: int, user_id: int) -> None:
  if PermissionCode.VIEW_SALES not in effective_permissions(db, product_id, user_id):
    raise Forbidden("Project sales permission required")
