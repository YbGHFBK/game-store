import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.modules.identity.repositories.refresh_token import RefreshTokenRepository
from app.modules.identity.repositories.user import UserRepository

REFRESH_TOKEN_LIFETIME = timedelta(days=14)


class InvalidRefreshTokenError(Exception):
  pass


def hash_refresh_token(raw_token: str) -> str:
  return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def issue_refresh_token(session: Session, user_id: int) -> str:
  raw_token = secrets.token_urlsafe(32)
  RefreshTokenRepository(session).create(
    user_id=user_id,
    token_hash=hash_refresh_token(raw_token),
    expires_at=datetime.now(UTC) + REFRESH_TOKEN_LIFETIME,
  )

  return raw_token


def rotate_refresh_token(session: Session, raw_token: str) -> tuple[int, str]:
  tokens = RefreshTokenRepository(session)
  users = UserRepository(session)

  try:
    token_hash = hash_refresh_token(raw_token)
    user_id = tokens.get_user_id(token_hash)

    if user_id is None:
      raise InvalidRefreshTokenError

    user = users.get_for_update(user_id)

    if user is None or not user.is_active:
      raise InvalidRefreshTokenError

    current = tokens.get_for_update(token_hash)
    now = datetime.now(UTC)

    if current is None or current.revoked_at is not None or current.expires_at <= now:
      raise InvalidRefreshTokenError

    tokens.revoke(current, revoked_at=now)
    replacement = issue_refresh_token(session, user_id)

    session.commit()

  except Exception:
    session.rollback()
    raise

  return user_id, replacement


def start_refresh_session(session: Session, user_id: int) -> str:
  try:
    raw_token = issue_refresh_token(session, user_id)
    session.commit()
  except Exception:
    session.rollback()
    raise

  return raw_token


def revoke_refresh_session(session: Session, raw_token: str) -> None:
  tokens = RefreshTokenRepository(session)
  try:
    current = tokens.get_for_update(hash_refresh_token(raw_token))
    if current is not None and current.revoked_at is None:
      tokens.revoke(current, revoked_at=datetime.now(UTC))
    session.commit()
  except Exception:
    session.rollback()
    raise
