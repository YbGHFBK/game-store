from sqlalchemy.orm import Session

from app.api.errors import Forbidden
from app.modules.catalog.contracts import read_project
from app.modules.projects.repositories.membership import MembershipRepository
from app.modules.projects.types import PermissionCode


def effective_permissions(
  db: Session, product_id: int, user_id: int, *, lock: bool = False
) -> set[PermissionCode]:
  project = read_project(db, product_id, lock=lock)
  member = MembershipRepository(db).get(product_id, user_id)
  if member is None:
    raise Forbidden("Project membership required")
  if project.owner_user_id == user_id:
    return set(PermissionCode)
  codes = {PermissionCode(p.code) for role in member.roles for p in role.permissions}
  codes.update(PermissionCode(p.code) for p in member.grants)
  # Never delegate team management, even through a misconfigured role.
  codes.discard(PermissionCode.MANAGE_MEMBERS)
  return codes


def require_owner(db: Session, product_id: int, user_id: int) -> None:
  if PermissionCode.MANAGE_MEMBERS not in effective_permissions(
    db, product_id, user_id, lock=True
  ):
    raise Forbidden("Only the owner can manage the team")


def check_fields(fields: set[str], permissions: set[PermissionCode]) -> None:
  required = {
    "price": PermissionCode.MANAGE_PRICES,
    "discount_percent": PermissionCode.MANAGE_DISCOUNTS,
    "requirements": PermissionCode.EDIT_REQUIREMENTS,
  }
  if any(
    required.get(key, PermissionCode.EDIT_METADATA) not in permissions for key in fields
  ):
    raise Forbidden("Insufficient permissions for product fields")
