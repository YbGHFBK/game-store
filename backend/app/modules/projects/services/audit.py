from sqlalchemy.orm import Session

from app.api.errors import Forbidden
from app.modules.catalog.contracts import read_project
from app.modules.projects.models.audit_log import AuditLog
from app.modules.projects.repositories.audit import history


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


def list_events(
  db: Session, product_id: int, user_id: int, *, admin: bool, page: int, limit: int
) -> list[AuditLog]:
  project = read_project(db, product_id)
  if not admin and project.owner_user_id != user_id:
    raise Forbidden("Owner or administrator required")
  return history(db, product_id, (page - 1) * limit, limit)
