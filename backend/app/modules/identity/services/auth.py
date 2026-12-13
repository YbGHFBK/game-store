import secrets

from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.modules.identity.models.user import User
from app.modules.identity.repositories.user import UserRepository
from app.modules.identity.schemas.user import UserCreate


class UserAlreadyExistsError(Exception):
  pass


def register_user(session: Session, data: UserCreate) -> User:
  users = UserRepository(session)

  if users.get_by_username(data.username) or users.get_by_email(data.email):
    raise UserAlreadyExistsError

  password_hash = hash_password(data.password.get_secret_value())

  try:
    user = users.create(
      username=data.username, email=data.email, password_hash=password_hash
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

  return user


_DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(32))


class InvalidCredentialsError(Exception):
  pass


def authenticate_user(session: Session, username: str, password: str) -> User:
  user = UserRepository(session).get_by_username(username)
  stored_hash = user.password_hash if user is not None else _DUMMY_PASSWORD_HASH
  password_matches = verify_password(password, stored_hash)

  if user is None or not password_matches or not user.is_active:
    raise InvalidCredentialsError

  if user is None or not password_matches or not user.is_active:
    raise InvalidCredentialsError

  locked_user = UserRepository(session).get_for_update(user.id)

  if (
    locked_user is None
    or not locked_user.is_active
    or locked_user.password_hash != stored_hash
  ):
    raise InvalidCredentialsError

  return locked_user
