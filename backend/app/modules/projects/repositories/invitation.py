from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.modules.projects.models.invitation import Invitation


class InvitationRepository:
  def __init__(self, db: Session):
    self.db = db

  def add(self, item: Invitation) -> None:
    self.db.add(item)
    self.db.flush()

  def expire_pending(self, product_id: int, user_id: int, now: datetime) -> None:
    self.db.execute(
      update(Invitation)
      .where(
        Invitation.product_id == product_id,
        Invitation.invited_user_id == user_id,
        Invitation.status == "pending",
        Invitation.expires_at <= now,
      )
      .values(status="expired", resolved_at=Invitation.expires_at)
    )

  def listing(
    self, *, product_id: int | None = None, user_id: int | None = None
  ) -> list[Invitation]:
    stmt = select(Invitation).order_by(Invitation.id.desc())
    if product_id is not None:
      stmt = stmt.where(Invitation.product_id == product_id)
    elif user_id is not None:
      stmt = stmt.where(Invitation.invited_user_id == user_id)
    else:
      raise ValueError("Missing invitation scope")
    return list(self.db.scalars(stmt))

  def product_id(self, invitation_id: int) -> int | None:
    return self.db.scalar(
      select(Invitation.product_id).where(Invitation.id == invitation_id)
    )

  def lock(self, invitation_id: int) -> Invitation | None:
    return self.db.scalar(
      select(Invitation)
      .where(Invitation.id == invitation_id)
      .with_for_update()
      .execution_options(populate_existing=True)
    )
