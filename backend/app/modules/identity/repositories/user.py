from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.identity.models.user import User
from app.modules.identity.roles import UserRole


class UserRepository:
  def __init__(self, session: Session) -> None:
    self.session = session

  def get_by_id(self, user_id: int) -> User | None:
    return self.session.get(User, user_id)

  def get_by_email(self, email: str) -> User | None:
    statement = select(User).where(User.email == email)
    return self.session.execute(statement).scalar_one_or_none()

  def get_by_username(self, username: str) -> User | None:
    statement = select(User).where(User.username == username)
    return self.session.execute(statement).scalar_one_or_none()

  def create(self, *, username: str, email: str, password_hash: str) -> User:
    user = User(
      username=username,
      email=email,
      password_hash=password_hash,
    )
    self.session.add(user)
    self.session.flush()
    return user

  def update_profile(
    self,
    user: User,
    *,
    username: str | None = None,
    email: str | None = None,
  ) -> User:
    if username is not None:
      user.username = username

    if email is not None:
      user.email = email

    self.session.flush()
    return user

  def get_for_update(self, user_id: int) -> User | None:
    statement = (
      select(User)
      .where(User.id == user_id)
      .with_for_update()
      .execution_options(populate_existing=True)
    )

    return self.session.execute(statement).scalar_one_or_none()

  def update_password(self, user: User, password_hash: str) -> None:
    user.password_hash = password_hash
    self.session.flush()

  def page(self, offset: int, limit: int) -> list[User]:
    return list(
      self.session.scalars(select(User).order_by(User.id).offset(offset).limit(limit))
    )

  def lock_active_admins(self) -> set[int]:
    stmt = (
      select(User.id)
      .where(User.role == UserRole.ADMIN, User.is_active)
      .order_by(User.id)
      .with_for_update()
    )
    return set(self.session.scalars(stmt))
