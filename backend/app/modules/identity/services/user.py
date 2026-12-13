from datetime import UTC, datetime

from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.modules.identity.models.user import User
from app.modules.identity.repositories.refresh_token import RefreshTokenRepository
from app.modules.identity.repositories.user import UserRepository
from app.modules.identity.schemas.user import PasswordChange, UserUpdate
from app.modules.identity.services.auth import UserAlreadyExistsError


def update_profile(
  session: Session,
  user: User,
  data: UserUpdate,
) -> User:
  users = UserRepository(session)

  try:
    updated_user = users.update_profile(
      user,
      username=data.username,
      email=data.email,
    )

    session.commit()

  except IntegrityError as exc:
    session.rollback()

    if isinstance(exc.orig, UniqueViolation) and exc.orig.diag.constraint_name in {
      "users_username_key",
      "users_email_key",
    }:
      raise UserAlreadyExistsError from exc

    raise

  return updated_user


class IncorrectPasswordError(Exception):
  pass


def change_password(
  session: Session,
  user_id: int,
  data: PasswordChange,
) -> None:
  users = UserRepository(session)

  try:
    user = users.get_for_update(user_id)

    if user is None or not user.is_active:
      raise IncorrectPasswordError

    if not verify_password(
      data.current_password.get_secret_value(),
      user.password_hash,
    ):
      raise IncorrectPasswordError

    new_hash = hash_password(data.new_password.get_secret_value())

    users.update_password(user, new_hash)

    tokens = RefreshTokenRepository(session)
    tokens.revoke_all_for_user(
      user.id,
      revoked_at=datetime.now(UTC),
    )

    session.commit()

  except Exception:
    session.rollback()
    raise
