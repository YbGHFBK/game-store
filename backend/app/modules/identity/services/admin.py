from datetime import UTC, datetime

from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.errors import DomainError, Forbidden, NotFound
from app.core.security import hash_password
from app.db.transaction import transaction
from app.modules.identity.models.user import User
from app.modules.identity.repositories.refresh_token import RefreshTokenRepository
from app.modules.identity.repositories.user import UserRepository
from app.modules.identity.roles import UserRole
from app.modules.identity.schemas.user import UserCreate
from app.modules.identity.services.auth import UserAlreadyExistsError


def create_admin(session: Session, data: UserCreate) -> User:
  repository = UserRepository(session)

  try:
    user = repository.create(
      username=data.username,
      email=data.email,
      password_hash=hash_password(data.password.get_secret_value()),
    )

    user.role = UserRole.ADMIN
    session.flush()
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


def users(db: Session, offset: int, limit: int) -> list[User]:
  return UserRepository(db).page(offset, limit)


def detail(db: Session, user_id: int) -> User:
  user = UserRepository(db).get_by_id(user_id)
  if user is None:
    raise NotFound("User not found")
  return user


def set_active(db: Session, actor_id: int, user_id: int, active: bool) -> User:
  with transaction(db):
    repo = UserRepository(db)
    # Lock in a stable order and recheck the caller after any concurrent change.
    admins = repo.lock_active_admins()
    if actor_id not in admins:
      raise Forbidden("Active administrator required")
    target = repo.get_for_update(user_id)
    if target is None:
      raise NotFound("User not found")
    if not active and admins == {user_id}:
      raise DomainError("Cannot disable the last active administrator")
    target.is_active = active
    if not active:
      RefreshTokenRepository(db).revoke_all_for_user(
        user_id, revoked_at=datetime.now(UTC)
      )
    return target
