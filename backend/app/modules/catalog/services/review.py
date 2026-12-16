from sqlalchemy.orm import Session

from app.api.errors import Forbidden
from app.modules.distribution.contracts import has_entitlement


def require_purchase(db: Session, user_id: int, product_id: int) -> None:
  if not has_entitlement(db, user_id, product_id):
    raise Forbidden("A license is required to review this product")
