from fastapi import APIRouter, HTTPException, status

from app.api.dependencies import DbSession, SettingsDep
from app.core.security import create_access_token
from app.modules.identity.schemas.auth import AccessTokenResponse, LoginRequest
from app.modules.identity.schemas.user import UserCreate, UserRead
from app.modules.identity.services.auth import (
  InvalidCredentialsError,
  UserAlreadyExistsError,
  authenticate_user,
  register_user,
)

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


@router.post("/login", response_model=AccessTokenResponse)
def login(
  data: LoginRequest, db: DbSession, settings: SettingsDep
) -> AccessTokenResponse:
  try:
    user = authenticate_user(db, data.username, data.password.get_secret_value())
  except InvalidCredentialsError:
    raise HTTPException(
      status_code=status.HTTP_401_UNAUTHORIZED,
      detail="Invalid username or password",
      headers={"WWW-Authenticate": "Bearer"},
    ) from None

  token = create_access_token(user.id, settings.jwt_secret.get_secret_value())
  return AccessTokenResponse(access_token=token)
