from collections.abc import Iterator
from contextlib import contextmanager

from psycopg.errors import ForeignKeyViolation, UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.errors import DomainError


@contextmanager
def transaction(db: Session) -> Iterator[None]:
  """Finish the request transaction, which authentication may have started."""
  try:
    yield
    db.commit()
  except IntegrityError as exc:
    db.rollback()
    if isinstance(exc.orig, UniqueViolation):
      raise DomainError("Duplicate record") from exc
    if isinstance(exc.orig, ForeignKeyViolation):
      raise DomainError("Invalid or missing reference") from exc
    raise
  except Exception:
    db.rollback()
    raise
