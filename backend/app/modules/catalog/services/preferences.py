from dataclasses import dataclass

import numpy as np
from sqlalchemy.orm import Session

from app.modules.catalog.repositories.review import ReviewRepository
from app.modules.catalog.repositories.wishlist import WishlistRepository
from app.modules.catalog.services.encoding import normalize_vector
from app.modules.catalog.types import ProductType
from app.modules.distribution.contracts import owned_products

WISHLIST_WEIGHT = 1
PURCHASE_WEIGHT = 3
MIN_POSITIVE_RATING = 4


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


def interaction_weight(
  product_id: int,
  history: UserHistory,
) -> int:
  rating = history.ratings.get(product_id)

  if rating is not None:
    return rating if rating >= MIN_POSITIVE_RATING else 0

  if product_id in history.owned:
    return PURCHASE_WEIGHT

  if product_id in history.wishlist:
    return WISHLIST_WEIGHT

  return 0


def preference_vector(
  weighted_vectors: list[tuple[int, list[float]]],
) -> list[float] | None:
  if not weighted_vectors:
    return None

  weights = np.asarray(
    [weight for weight, _ in weighted_vectors],
    dtype=np.float64,
  )

  if np.any(weights <= 0):
    raise ValueError("Preference weights must be positive")

  vectors = np.stack(
    [
      normalize_vector(np.asarray(vector, dtype=np.float32))
      for _, vector in weighted_vectors
    ]
  )

  profile = np.average(
    vectors,
    axis=0,
    weights=weights,
  )

  norm = np.linalg.norm(profile)

  if not np.isfinite(norm) or norm <= 1e-8:
    return None

  return profile.tolist()


def build_profiles(
  history: UserHistory,
  vectors: dict[int, list[float]],
  product_types: dict[int, ProductType],
) -> dict[ProductType, list[float] | None]:
  grouped: dict[
    ProductType,
    list[tuple[int, list[float]]],
  ] = {product_type: [] for product_type in ProductType}

  interacted_ids = history.owned | history.wishlist | set(history.ratings)

  for product_id in sorted(interacted_ids):
    vector = vectors.get(product_id)
    product_type = product_types.get(product_id)

    if vector is None or product_type is None:
      continue

    weight = interaction_weight(product_id, history)

    if weight == 0:
      continue

    grouped[product_type].append((weight, vector))

  return {
    product_type: preference_vector(items) for product_type, items in grouped.items()
  }
