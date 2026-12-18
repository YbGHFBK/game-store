import hashlib

import numpy as np

from app.api.errors import DomainError
from app.modules.catalog.services.embedding_model import (
  EMBEDDING_DIMENSION,
  MODEL_VERSION,
  get_embedding_model,
)

ENCODING_VERSION = f"{MODEL_VERSION}:mean-v1"


class EmbeddingUnavailable(DomainError):
  status = 503


def product_text(title: str, description: str) -> str:
  return f"{title.strip()}\n{description.strip()}".strip()


def text_hash(text: str) -> str:
  return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize_vector(vector: np.ndarray) -> np.ndarray:
  vector = np.asarray(vector, dtype=np.float32)

  if vector.shape != (EMBEDDING_DIMENSION,):
    raise EmbeddingUnavailable("Invalid embedding dimension")

  if not np.all(np.isfinite(vector)):
    raise EmbeddingUnavailable("Invalid embedding values")

  norm = np.linalg.norm(vector)

  if not np.isfinite(norm) or norm <= 1e-8:
    raise EmbeddingUnavailable("Invalid embedding norm")

  return vector / norm


def split_text(text: str, tokenizer, max_length: int) -> list[str]:
  tokens = tokenizer.encode(
    text,
    add_special_tokens=True,
    truncation=False,
    verbose=False,
  )

  if len(tokens) <= max_length:
    return [text]

  if len(text) <= 1:
    raise EmbeddingUnavailable("Cannot split embedding input")

  middle = len(text) // 2

  boundary = text.rfind(" ", len(text) // 4, middle + 1)

  if boundary <= 0:
    boundary = middle

  left = text[:boundary].strip()
  right = text[boundary:].strip()

  if not left or not right:
    raise EmbeddingUnavailable("Cannot split embedding input")

  return split_text(left, tokenizer, max_length) + split_text(
    right, tokenizer, max_length
  )


def encode_text(text: str) -> list[float]:
  text = text.strip()

  if not text:
    raise ValueError("Text cannot be empty")

  try:
    model = get_embedding_model()

    chunks = split_text(
      text,
      model.tokenizer,
      model.max_seq_length,
    )

    vectors = model.encode(
      chunks,
      normalize_embeddings=True,
      convert_to_numpy=True,
      show_progress_bar=False,
    )

  except (OSError, RuntimeError, ValueError, ImportError) as exc:
    raise EmbeddingUnavailable("Embedding model unavailable") from exc

  vectors = np.asarray(vectors, dtype=np.float32)

  if vectors.shape != (len(chunks), EMBEDDING_DIMENSION):
    raise EmbeddingUnavailable("Invalid embedding matrix")

  normalized = np.stack([normalize_vector(vector) for vector in vectors])

  average = np.mean(normalized, axis=0)

  return normalize_vector(average).tolist()


def encode_product(title: str, description: str) -> list[float]:
  return encode_text(product_text(title, description))


def encode_query(query: str) -> list[float]:
  return encode_text(query)
