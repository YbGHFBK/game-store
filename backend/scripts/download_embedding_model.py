from app.modules.catalog.services.embedding_model import (
  EMBEDDING_DIMENSION,
  MODEL_VERSION,
  load_model,
)


def main() -> None:
  print(f"Downloading embedding model: {MODEL_VERSION}")

  model = load_model(local_files_only=False)

  dimension = model.get_sentence_embedding_dimension()

  if dimension != EMBEDDING_DIMENSION:
    raise RuntimeError(f"Expected dimension {EMBEDDING_DIMENSION}, got {dimension}")

  print("Embedding model is ready.")
  print(f"Embedding dimension: {dimension}")


if __name__ == "__main__":
  main()
