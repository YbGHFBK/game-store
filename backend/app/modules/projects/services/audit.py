from sqlalchemy.orm import Session

from app.modules.projects.models.audit_log import AuditLog


def record(
  db: Session, product_id: int, actor_id: int, action: str, target_id: int, **details
) -> None:
  """Add an event to the caller's transaction without storing account credentials."""
  db.add(
    AuditLog(
      product_id=product_id,
      actor_user_id=actor_id,
      action=action,
      details={"target_user_id": target_id, **details},
    )
  )
