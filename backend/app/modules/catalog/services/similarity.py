import numpy as np

TEXT_WEIGHT = 0.6
CATEGORY_WEIGHT = 0.3
PLATFORM_WEIGHT = 0.1


def cosine_similarity(
  first: list[float],
  second: list[float],
) -> float:
  a = np.asarray(first, dtype=np.float64)
  b = np.asarray(second, dtype=np.float64)

  if a.ndim != 1 or b.ndim != 1:
    raise ValueError("Expected one-dimensional vectors")

  if a.shape != b.shape or a.size == 0:
    raise ValueError("Invalid vector dimensions")

  if not np.all(np.isfinite(a)) or not np.all(np.isfinite(b)):
    raise ValueError("Invalid vector values")

  norm_a = np.linalg.norm(a)
  norm_b = np.linalg.norm(b)

  if (
    not np.isfinite(norm_a)
    or not np.isfinite(norm_b)
    or norm_a <= 1e-8
    or norm_b <= 1e-8
  ):
    raise ValueError("Invalid vector norm")

  similarity = np.dot(a / norm_a, b / norm_b)

  return float(np.clip(similarity, -1.0, 1.0))


def jaccard_index[T](
  first: set[T],
  second: set[T],
) -> float | None:
  union = first | second

  if not union:
    return None

  intersection = first & second

  return len(intersection) / len(union)


def weighted_similarity(
  cosine: float,
  category_similarity: float | None,
  platform_similarity: float | None,
) -> float:
  criteria = [
    (TEXT_WEIGHT, (1.0 + cosine) / 2.0),
    (CATEGORY_WEIGHT, category_similarity),
    (PLATFORM_WEIGHT, platform_similarity),
  ]

  total = 0.0
  total_weight = 0.0

  for weight, value in criteria:
    if value is None:
      continue

    if not 0.0 <= value <= 1.0:
      raise ValueError("Invalid similarity value")

    total += weight * value
    total_weight += weight

  return float(np.clip(total / total_weight, 0.0, 1.0))
