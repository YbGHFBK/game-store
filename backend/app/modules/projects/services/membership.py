from sqlalchemy.orm import Session

from app.api.errors import Forbidden, NotFound
from app.db.transaction import transaction
from app.modules.catalog.contracts import read_project
from app.modules.projects.models.membership import Member
from app.modules.projects.repositories.membership import MembershipRepository
from app.modules.projects.schemas.membership import MemberRead
from app.modules.projects.services.audit import record
from app.modules.projects.services.authorization import require_owner
from app.modules.projects.types import PermissionCode, RoleCode


def describe(member: Member, owner_id: int) -> MemberRead:
  return MemberRead(
    user_id=member.user_id,
    joined_at=member.joined_at,
    is_owner=member.user_id == owner_id,
    roles=sorted(r.code for r in member.roles),
    permissions=sorted(p.code for p in member.grants),
  )


def list_members(db: Session, product_id: int, actor_id: int) -> list[MemberRead]:
  project = read_project(db, product_id)
  members = MembershipRepository(db).members(product_id)
  if not any(member.user_id == actor_id for member in members):
    raise Forbidden("Project membership required")
  return [describe(member, project.owner_user_id) for member in members]


def managed_member(db: Session, product_id: int, actor_id: int, user_id: int) -> Member:
  require_owner(db, product_id, actor_id)
  if actor_id == user_id:
    raise Forbidden("Cannot modify the owner")
  member = MembershipRepository(db).get(product_id, user_id)
  if member is None:
    raise NotFound("Member not found")
  return member


def replace_roles(
  db: Session, product_id: int, actor_id: int, user_id: int, codes: set[RoleCode]
) -> MemberRead:
  with transaction(db):
    member = managed_member(db, product_id, actor_id, user_id)
    roles = MembershipRepository(db).roles(codes)
    if len(roles) != len(codes):
      raise NotFound("Role not found")
    record(
      db,
      product_id,
      actor_id,
      "roles.replaced",
      user_id,
      before=sorted(r.code for r in member.roles),
      after=sorted(codes),
    )
    member.roles = roles
    return describe(member, actor_id)


def remove_member(db: Session, product_id: int, actor_id: int, user_id: int) -> None:
  with transaction(db):
    member = managed_member(db, product_id, actor_id, user_id)
    MembershipRepository(db).remove(member)
    record(db, product_id, actor_id, "member.removed", user_id)


def replace_permissions(
  db: Session, product_id: int, actor_id: int, user_id: int, codes: set[PermissionCode]
) -> MemberRead:
  with transaction(db):
    member = managed_member(db, product_id, actor_id, user_id)
    if PermissionCode.MANAGE_MEMBERS in codes:
      raise Forbidden("Team management cannot be delegated")
    grants = MembershipRepository(db).permissions(codes)
    if len(grants) != len(codes):
      raise NotFound("Permission not found")
    record(
      db,
      product_id,
      actor_id,
      "permissions.replaced",
      user_id,
      before=sorted(p.code for p in member.grants),
      after=sorted(codes),
    )
    member.grants = grants
    return describe(member, actor_id)


def leave_project(db: Session, product_id: int, user_id: int) -> None:
  with transaction(db):
    project = read_project(db, product_id, lock=True)
    if project.owner_user_id == user_id:
      raise Forbidden("Transfer ownership before leaving")
    repo = MembershipRepository(db)
    member = repo.get(product_id, user_id)
    if member is None:
      raise NotFound("Member not found")
    repo.remove(member)
    record(db, product_id, user_id, "member.left", user_id)
