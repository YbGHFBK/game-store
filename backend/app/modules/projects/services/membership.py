from sqlalchemy.orm import Session

from app.api.errors import Forbidden
from app.modules.catalog.contracts import read_project
from app.modules.projects.models.membership import Member
from app.modules.projects.repositories.membership import MembershipRepository
from app.modules.projects.schemas.membership import MemberRead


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
