from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.projects.models.audit_log import AuditLog


def history(db: Session, product_id: int, offset: int, limit: int) -> list[AuditLog]:
  stmt = (
    select(AuditLog)
    .where(AuditLog.product_id == product_id)
    .order_by(AuditLog.id.desc())
  )
  return list(db.scalars(stmt.offset(offset).limit(limit)))
