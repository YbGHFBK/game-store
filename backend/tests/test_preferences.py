import numpy as np
import pytest

from app.modules.catalog.services.preferences import (
  UserHistory,
  build_profiles,
  interaction_weight,
  preference_vector,
)
from app.modules.catalog.services.similarity import cosine_similarity
from app.modules.catalog.types import ProductType


def unit_vector(index: int) -> list[float]:
  vector = np.zeros(384, dtype=np.float32)
  vector[index] = 1.0

  return vector.tolist()


@pytest.mark.parametrize(
  ("owned", "wishlist", "rating", "expected"),
  [
    (False, False, None, 0),
    (False, True, None, 1),
    (True, False, None, 3),
    (True, True, None, 3),
    (True, True, 5, 5),
    (True, False, 4, 4),
    (True, True, 3, 0),
    (True, True, 2, 0),
    (True, True, 1, 0),
  ],
)
def test_interaction_weight(owned, wishlist, rating, expected):
  history = UserHistory(
    owned={1} if owned else set(),
    wishlist={1} if wishlist else set(),
    ratings={1: rating} if rating is not None else {},
  )

  assert interaction_weight(1, history) == expected


def test_weighted_preference_vector():
  first = unit_vector(0)
  second = unit_vector(1)

  profile = preference_vector(
    [
      (5, first),
      (1, second),
    ]
  )

  assert profile is not None
  assert len(profile) == 384

  assert profile[0] == pytest.approx(5 / 6)
  assert profile[1] == pytest.approx(1 / 6)

  assert cosine_similarity(profile, first) == pytest.approx(5 / np.sqrt(26))

  assert cosine_similarity(profile, second) == pytest.approx(1 / np.sqrt(26))


def test_empty_preference_vector():
  assert preference_vector([]) is None


def test_zero_preference_vector():
  first = unit_vector(0)
  second = [-value for value in first]

  profile = preference_vector(
    [
      (1, first),
      (1, second),
    ]
  )

  assert profile is None


@pytest.mark.parametrize("weight", [0, -1])
def test_invalid_preference_weight(weight):
  with pytest.raises(ValueError):
    preference_vector(
      [
        (weight, unit_vector(0)),
      ]
    )


def test_separate_product_profiles():
  history = UserHistory(
    owned={1, 2},
    wishlist=set(),
    ratings={1: 5, 2: 4},
  )

  vectors = {
    1: unit_vector(0),
    2: unit_vector(1),
  }

  types = {
    1: ProductType.GAME,
    2: ProductType.SOFTWARE,
  }

  result = build_profiles(history, vectors, types)

  assert result[ProductType.GAME] == pytest.approx(unit_vector(0))
  assert result[ProductType.SOFTWARE] == pytest.approx(unit_vector(1))


def test_low_rating_excludes_purchase():
  history = UserHistory(
    owned={1},
    wishlist={1},
    ratings={1: 2},
  )

  result = build_profiles(
    history,
    {1: unit_vector(0)},
    {1: ProductType.GAME},
  )

  assert result[ProductType.GAME] is None


def test_missing_vector_is_ignored():
  history = UserHistory(
    owned={1},
    wishlist=set(),
    ratings={},
  )

  result = build_profiles(
    history,
    {},
    {1: ProductType.GAME},
  )

  assert result[ProductType.GAME] is None


def test_product_is_counted_once():
  history = UserHistory(
    owned={1},
    wishlist={1, 2},
    ratings={1: 5},
  )

  result = build_profiles(
    history,
    {
      1: unit_vector(0),
      2: unit_vector(1),
    },
    {
      1: ProductType.GAME,
      2: ProductType.GAME,
    },
  )

  profile = result[ProductType.GAME]

  assert profile is not None
  assert profile[0] == pytest.approx(5 / 6)
  assert profile[1] == pytest.approx(1 / 6)
