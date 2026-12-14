from fastapi import APIRouter, Response

from app.api.dependencies import DbSession
from app.modules.identity.dependencies import CurrentUser
from app.modules.projects.schemas.membership import (
  MemberRead,
  PermissionUpdate,
  RoleUpdate,
)
from app.modules.projects.services import membership

router = APIRouter(prefix="/projects/{product_id}/members", tags=["Project team"])


@router.get("")
def members(product_id: int, db: DbSession, user: CurrentUser) -> list[MemberRead]:
  return membership.list_members(db, product_id, user.id)


@router.patch("/{user_id}/roles")
def roles(
  product_id: int, user_id: int, data: RoleUpdate, db: DbSession, user: CurrentUser
) -> MemberRead:
  return membership.replace_roles(db, product_id, user.id, user_id, data.roles)


@router.delete("/{user_id}", status_code=204)
def remove(product_id: int, user_id: int, db: DbSession, user: CurrentUser) -> Response:
  membership.remove_member(db, product_id, user.id, user_id)
  return Response(status_code=204)


@router.patch("/{user_id}/permissions")
def update_permissions(
  product_id: int,
  user_id: int,
  data: PermissionUpdate,
  db: DbSession,
  user: CurrentUser,
) -> MemberRead:
  return membership.replace_permissions(
    db, product_id, user.id, user_id, data.permissions
  )
