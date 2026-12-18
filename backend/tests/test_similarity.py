import math

import pytest

from app.modules.catalog.services.similarity import (
  cosine_similarity,
  jaccard_index,
  weighted_similarity,
)


@pytest.mark.parametrize(
  ("first", "second", "expected"),
  [
    ([1, 0], [1, 0], 1.0),
    ([1, 0], [0, 1], 0.0),
    ([1, 0], [-1, 0], -1.0),
    ([3, 4], [6, 8], 1.0),
    ([1, 0], [1, 1], 1 / math.sqrt(2)),
    ([1, 2, 3], [2, 3, 4], 20 / math.sqrt(406)),
  ],
)
def test_cosine_similarity(first, second, expected):
  result = cosine_similarity(first, second)

  assert result == pytest.approx(expected)


@pytest.mark.parametrize(
  ("first", "second"),
  [
    ([], []),
    ([1, 2], [1, 2, 3]),
    ([0, 0], [1, 0]),
    ([1, 0], [0, 0]),
    ([float("nan"), 1], [1, 0]),
    ([1, float("inf")], [1, 0]),
    ([[1, 2]], [[1, 2]]),
  ],
)
def test_invalid_cosine_vectors(first, second):
  with pytest.raises(ValueError):
    cosine_similarity(first, second)


def test_cosine_symmetry():
  first = [1, 2, 3]
  second = [3, 2, 1]

  assert cosine_similarity(first, second) == pytest.approx(
    cosine_similarity(second, first)
  )


@pytest.mark.parametrize(
  ("first", "second", "expected"),
  [
    ({1, 2, 3}, {2, 3, 4}, 0.5),
    ({1, 2}, {1, 2}, 1.0),
    ({1, 2}, {3, 4}, 0.0),
    (set(), {1}, 0.0),
    ({1}, set(), 0.0),
    ({"windows", "linux"}, {"windows"}, 0.5),
  ],
)
def test_jaccard_index(first, second, expected):
  assert jaccard_index(first, second) == pytest.approx(expected)


def test_empty_jaccard():
  assert jaccard_index(set(), set()) is None


@pytest.mark.parametrize(
  ("cosine", "categories", "platforms", "expected"),
  [
    (0.8, 0.5, 0.5, 0.74),
    (0.8, 0.5, None, 0.69 / 0.9),
    (0.8, None, 0.5, 0.59 / 0.7),
    (0.8, None, None, 0.9),
    (0.8, 0.0, None, 0.6),
    (1.0, 1.0, 1.0, 1.0),
    (-1.0, 0.0, 0.0, 0.0),
    (0.0, None, None, 0.5),
  ],
)
def test_weighted_similarity(
  cosine,
  categories,
  platforms,
  expected,
):
  result = weighted_similarity(
    cosine,
    categories,
    platforms,
  )

  assert result == pytest.approx(expected)


def test_invalid_weighted_similarity():
  with pytest.raises(ValueError):
    weighted_similarity(1.5, 0.5, 0.5)
