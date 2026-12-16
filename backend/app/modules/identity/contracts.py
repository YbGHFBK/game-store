from sqlalchemy.orm import Session

from app.api.errors import Forbidden
from app.modules.identity.repositories.user import UserRepository


def active_account(db: Session, user_id: int) -> bool:
  user = UserRepository(db).get_by_id(user_id)
  return user is not None and user.is_active


def lock_account(db: Session, user_id: int) -> None:
  """Serialize commerce writes even if the user has no cart yet."""
  user = UserRepository(db).get_for_update(user_id)
  if user is None or not user.is_active:
    raise Forbidden("Active account required")
