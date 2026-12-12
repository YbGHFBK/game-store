from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.modules.identity.models.user import User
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
