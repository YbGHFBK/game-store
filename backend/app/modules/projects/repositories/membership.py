from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.projects.models.membership import Member, Permission, Role
from app.modules.projects.types import PermissionCode, RoleCode


class MembershipRepository:
  def __init__(self, db: Session):
    self.db = db

  def get(self, product_id: int, user_id: int) -> Member | None:
    return self.db.scalar(
      select(Member)
      .where(Member.product_id == product_id, Member.user_id == user_id)
      .execution_options(populate_existing=True)
    )

  def add(
    self, product_id: int, user_id: int, roles: list[Role] | None = None
  ) -> Member:
    member = Member(product_id=product_id, user_id=user_id, roles=roles or [])
    self.db.add(member)
    self.db.flush()
    return member

  def roles(self, codes: set[RoleCode]) -> list[Role]:
    return list(
      self.db.scalars(select(Role).where(Role.code.in_(codes)).order_by(Role.code))
    )

  def project_ids(self, user_id: int, offset: int, limit: int) -> list[int]:
    stmt = (
      select(Member.product_id)
      .where(Member.user_id == user_id)
      .order_by(Member.product_id)
      .offset(offset)
      .limit(limit)
    )
    return list(self.db.scalars(stmt))

  def members(self, product_id: int) -> list[Member]:
    return list(
      self.db.scalars(
        select(Member).where(Member.product_id == product_id).order_by(Member.user_id)
      )
    )

  def remove(self, member: Member) -> None:
    self.db.delete(member)

  def permissions(self, codes: set[PermissionCode]) -> list[Permission]:
    stmt = (
      select(Permission).where(Permission.code.in_(codes)).order_by(Permission.code)
    )
    return list(self.db.scalars(stmt))
