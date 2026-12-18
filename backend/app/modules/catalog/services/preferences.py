from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.modules.catalog.repositories.review import ReviewRepository
from app.modules.catalog.repositories.wishlist import WishlistRepository
from app.modules.distribution.contracts import owned_products


@dataclass
class UserHistory:
  owned: set[int]
  wishlist: set[int]
  ratings: dict[int, int]


def load_history(
  db: Session,
  user_id: int,
  product_ids: list[int],
) -> UserHistory:
  return UserHistory(
    owned=owned_products(db, user_id, product_ids),
    wishlist=WishlistRepository(db).product_ids(user_id),
    ratings=ReviewRepository(db).user_ratings(user_id),
  )
