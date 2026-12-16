from fastapi import APIRouter, Query

from app.api.dependencies import DbSession
from app.modules.identity.dependencies import AdminUser
from app.modules.identity.schemas.user import AccountState, UserRead
from app.modules.identity.services import admin

router = APIRouter(prefix="/admin/users", tags=["Admin users"])


@router.get("", response_model=list[UserRead])
def listing(
  db: DbSession,
  user: AdminUser,
  offset: int = Query(0, ge=0, le=2147483647),
  limit: int = Query(50, ge=1, le=100),
):
  return admin.users(db, offset, limit)


@router.get("/{user_id}", response_model=UserRead)
def detail(user_id: int, db: DbSession, user: AdminUser):
  return admin.detail(db, user_id)


@router.patch("/{user_id}", response_model=UserRead)
def change_state(user_id: int, data: AccountState, db: DbSession, user: AdminUser):
  return admin.set_active(db, user.id, user_id, data.is_active)
