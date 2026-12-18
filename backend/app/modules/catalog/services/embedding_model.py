from functools import lru_cache
from typing import TYPE_CHECKING

from app.core.config import get_settings

if TYPE_CHECKING:
  from sentence_transformers import SentenceTransformer


MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
MODEL_REVISION = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
MODEL_VERSION = f"{MODEL_NAME}@{MODEL_REVISION}"

EMBEDDING_DIMENSION = 384


def load_model(*, local_files_only: bool) -> "SentenceTransformer":
  from sentence_transformers import SentenceTransformer

  settings = get_settings()

  return SentenceTransformer(
    MODEL_NAME,
    revision=MODEL_REVISION,
    device="cpu",
    cache_folder=str(settings.embedding_cache_dir),
    local_files_only=local_files_only,
    trust_remote_code=False,
  )


@lru_cache(maxsize=1)
def get_embedding_model() -> "SentenceTransformer":
  return load_model(local_files_only=True)
