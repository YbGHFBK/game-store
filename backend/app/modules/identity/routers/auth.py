from fastapi import APIRouter, HTTPException, status

from app.api.dependencies import DbSession
from app.modules.identity.schemas.user import UserCreate, UserRead
from app.modules.identity.services.auth import UserAlreadyExistsError, register_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, db: DbSession) -> UserRead:
  try:
    user = register_user(db, data)
  except UserAlreadyExistsError:
    raise HTTPException(
      status_code=status.HTTP_409_CONFLICT,
      detail="Username or email is already in use",
    ) from None

  return UserRead.model_validate(user)
