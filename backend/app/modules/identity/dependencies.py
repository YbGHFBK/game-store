from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.dependencies import DbSession, SettingsDep
from app.core.security import InvalidAccessTokenError, read_access_token
from app.modules.identity.models.user import User
from app.modules.identity.repositories.user import UserRepository
from app.modules.identity.roles import UserRole

bearer = HTTPBearer(auto_error=False)
BearerCredentials = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]


def get_current_user(
  credentials: BearerCredentials,
  db: DbSession,
  settings: SettingsDep,
) -> User:
  unauthorized = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Invalid or expired access token",
    headers={"WWW-Authenticate": "Bearer"},
  )

  if credentials is None:
    raise unauthorized

  try:
    user_id = read_access_token(
      credentials.credentials, settings.jwt_secret.get_secret_value()
    )
  except InvalidAccessTokenError:
    raise unauthorized from None

  user = UserRepository(db).get_by_id(user_id)
  if user is None or not user.is_active:
    raise unauthorized

  return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> User:
  if user.role != UserRole.ADMIN:
    raise HTTPException(
      status_code=status.HTTP_403_FORBIDDEN,
      detail="Administrator privileges required",
    )

  return user


AdminUser = Annotated[User, Depends(require_admin)]
