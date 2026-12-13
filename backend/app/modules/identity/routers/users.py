from fastapi import APIRouter, HTTPException, Response, status

from app.api.dependencies import DbSession
from app.modules.identity.dependencies import CurrentUser
from app.modules.identity.schemas import PasswordChange
from app.modules.identity.schemas.user import UserRead, UserUpdate
from app.modules.identity.services.auth import UserAlreadyExistsError
from app.modules.identity.services.user import (
  IncorrectPasswordError,
  change_password,
  update_profile,
)

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserRead)
def get_profile(user: CurrentUser) -> UserRead:
  return UserRead.model_validate(user)


@router.patch("/me", response_model=UserRead)
def edit_profile(
  data: UserUpdate,
  user: CurrentUser,
  db: DbSession,
) -> UserRead:
  try:
    updated_user = update_profile(db, user, data)

  except UserAlreadyExistsError:
    raise HTTPException(
      status_code=status.HTTP_409_CONFLICT,
      detail="Username or email is already in use",
    ) from None

  return UserRead.model_validate(updated_user)


@router.post("/me/password", status_code=status.HTTP_204_NO_CONTENT)
def update_password(
  data: PasswordChange,
  user: CurrentUser,
  db: DbSession,
) -> Response:
  try:
    change_password(db, user.id, data)

  except IncorrectPasswordError:
    raise HTTPException(
      status_code=status.HTTP_400_BAD_REQUEST,
      detail="Current password is incorrect",
    ) from None

  return Response(status_code=status.HTTP_204_NO_CONTENT)
