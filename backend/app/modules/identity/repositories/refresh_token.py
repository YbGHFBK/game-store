from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.modules.identity.models.refresh_token import RefreshToken


class RefreshTokenRepository:
  def __init__(self, session: Session) -> None:
    self.session = session

  def create(
    self,
    *,
    user_id: int,
    token_hash: str,
    expires_at: datetime,
  ) -> RefreshToken:
    token = RefreshToken(user_id=user_id, token_hash=token_hash, expires_at=expires_at)
    self.session.add(token)
    self.session.flush()
    return token

  def get_for_update(self, token_hash: str) -> RefreshToken | None:
    statement = (
      select(RefreshToken)
      .where(RefreshToken.token_hash == token_hash)
      .with_for_update()
      .execution_options(populate_existing=True)
    )
    return self.session.execute(statement).scalar_one_or_none()

  def revoke(self, token: RefreshToken, *, revoked_at: datetime) -> None:
    token.revoked_at = revoked_at
    self.session.flush()

  def revoke_all_for_user(
    self,
    user_id: int,
    *,
    revoked_at: datetime,
  ) -> None:
    statement = (
      update(RefreshToken)
      .where(
        RefreshToken.user_id == user_id,
        RefreshToken.revoked_at.is_(None),
      )
      .values(revoked_at=revoked_at)
    )

    self.session.execute(statement)

  def get_user_id(self, token_hash: str) -> int | None:
    statement = select(RefreshToken.user_id).where(
      RefreshToken.token_hash == token_hash
    )

    return self.session.execute(statement).scalar_one_or_none()
