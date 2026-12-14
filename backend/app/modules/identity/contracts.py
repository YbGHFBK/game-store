from sqlalchemy.orm import Session

from app.modules.identity.repositories.user import UserRepository


def active_account(db: Session, user_id: int) -> bool:
  user = UserRepository(db).get_by_id(user_id)
  return user is not None and user.is_active
