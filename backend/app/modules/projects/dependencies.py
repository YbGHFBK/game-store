from app.api.dependencies import DbSession
from app.api.errors import Forbidden
from app.modules.identity.dependencies import CurrentUser
from app.modules.projects.services.authorization import effective_permissions
from app.modules.projects.types import PermissionCode


def require_project_permission(code: PermissionCode | None = None):
  def check(product_id: int, db: DbSession, user: CurrentUser) -> set[PermissionCode]:
    permissions = effective_permissions(db, product_id, user.id, lock=True)
    if code is not None and code not in permissions:
      raise Forbidden("Missing project permission")
    return permissions

  return check
