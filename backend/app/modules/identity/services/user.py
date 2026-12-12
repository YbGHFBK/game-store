from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.identity.models.user import User
from app.modules.identity.repositories.user import UserRepository
from app.modules.identity.schemas.user import UserUpdate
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
