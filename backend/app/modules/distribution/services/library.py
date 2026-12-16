from sqlalchemy.orm import Session

from app.modules.catalog.contracts import get_offers
from app.modules.distribution.repositories.library import LibraryRepository
from app.modules.distribution.schemas.library import LibraryEntry


def library(db: Session, user_id: int, offset: int, limit: int) -> list[LibraryEntry]:
  entries = LibraryRepository(db).page(user_id, offset, limit)
  offers = get_offers(db, [entry.product_id for entry in entries])
  return [
    LibraryEntry(
      product_id=e.product_id,
      title=offers[e.product_id].title,
      acquired_at=e.acquired_at,
    )
    for e in entries
  ]
