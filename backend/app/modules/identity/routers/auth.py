from typing import Annotated

from fastapi import (
  APIRouter,
  Cookie,
  Depends,
  Header,
  HTTPException,
  Request,
  Response,
  status,
)

from app.api.dependencies import DbSession, SettingsDep
from app.core.login_limit import check_login_limit
from app.core.security import create_access_token
from app.modules.identity.schemas.auth import AccessTokenResponse, LoginRequest
from app.modules.identity.schemas.user import UserCreate, UserRead
from app.modules.identity.services.auth import (
  InvalidCredentialsError,
  UserAlreadyExistsError,
  authenticate_user,
  register_user,
)
from app.modules.identity.services.sessions import (
  REFRESH_TOKEN_LIFETIME,
  InvalidRefreshTokenError,
  revoke_refresh_session,
  rotate_refresh_token,
  start_refresh_session,
)

router = APIRouter(prefix="/auth", tags=["auth"])

REFRESH_COOKIE = "refresh_token"
AUTH_COOKIE_PATH = "/api/v1/auth"

RefreshCookie = Annotated[str | None, Cookie(alias=REFRESH_COOKIE)]


def require_same_origin(request: Request) -> None:
  origin = request.headers.get("origin")
  if (
    origin is not None and origin != str(request.base_url).rstrip("/")
  ) or request.headers.get("sec-fetch-site") == "cross-site":
    raise HTTPException(403, "Cross-origin authentication denied")


def require_cookie_header(
  request: Request,
  value: Annotated[str | None, Header(alias="X-CSRF-Protection")] = None,
) -> None:
  require_same_origin(request)
  if value != "1":
    raise HTTPException(status_code=403, detail="CSRF protection header required")


def set_refresh_cookie(response: Response, raw_token: str, *, secure: bool) -> None:
  response.set_cookie(
    key=REFRESH_COOKIE,
    value=raw_token,
    max_age=int(REFRESH_TOKEN_LIFETIME.total_seconds()),
    path=AUTH_COOKIE_PATH,
    httponly=True,
    secure=secure,
    samesite="strict",
  )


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


@router.post(
  "/login",
  response_model=AccessTokenResponse,
  dependencies=[Depends(require_same_origin), Depends(check_login_limit)],
)
def login(
  data: LoginRequest, response: Response, db: DbSession, settings: SettingsDep
) -> AccessTokenResponse:
  try:
    user = authenticate_user(db, data.username, data.password.get_secret_value())
  except InvalidCredentialsError:
    raise HTTPException(
      status_code=status.HTTP_401_UNAUTHORIZED,
      detail="Invalid username or password",
      headers={"WWW-Authenticate": "Bearer"},
    ) from None

  access_token = create_access_token(user.id, settings.jwt_secret.get_secret_value())
  raw_token = start_refresh_session(db, user.id)
  set_refresh_cookie(response, raw_token, secure=settings.environment == "production")
  response.headers["Cache-Control"] = "no-store"
  return AccessTokenResponse(access_token=access_token)


@router.post(
  "/refresh",
  response_model=AccessTokenResponse,
  dependencies=[Depends(require_cookie_header)],
)
def refresh(
  response: Response,
  db: DbSession,
  settings: SettingsDep,
  refresh_cookie: RefreshCookie = None,
) -> AccessTokenResponse:
  if not refresh_cookie:
    raise HTTPException(status_code=401, detail="Invalid refresh token")

  try:
    user_id, replacement = rotate_refresh_token(db, refresh_cookie)
  except InvalidRefreshTokenError:
    raise HTTPException(status_code=401, detail="Invalid refresh token") from None

  access_token = create_access_token(user_id, settings.jwt_secret.get_secret_value())
  set_refresh_cookie(response, replacement, secure=settings.environment == "production")
  response.headers["Cache-Control"] = "no-store"
  return AccessTokenResponse(access_token=access_token)


@router.post(
  "/logout",
  status_code=status.HTTP_204_NO_CONTENT,
  dependencies=[Depends(require_cookie_header)],
)
def logout(
  db: DbSession,
  settings: SettingsDep,
  refresh_cookie: RefreshCookie = None,
) -> Response:
  if refresh_cookie:
    revoke_refresh_session(db, refresh_cookie)

  response = Response(status_code=status.HTTP_204_NO_CONTENT)
  response.delete_cookie(
    key=REFRESH_COOKIE,
    path=AUTH_COOKIE_PATH,
    httponly=True,
    secure=settings.environment == "production",
    samesite="strict",
  )
  response.headers["Cache-Control"] = "no-store"
  return response
