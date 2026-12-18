from app.db.session import SessionLocal
from app.modules.catalog.repositories.product_embedding import (
  ProductEmbeddingRepository,
)
from app.modules.catalog.services.embeddings import (
  refresh_published_product,
)
from app.modules.catalog.services.encoding import (
  ENCODING_VERSION,
  EmbeddingUnavailable,
)
from app.modules.identity.models import user  # noqa: F401


def main() -> None:
  print(f"Encoding version: {ENCODING_VERSION}")

  with SessionLocal() as db:
    product_ids = ProductEmbeddingRepository(db).published_ids()

  print(f"Published products: {len(product_ids)}")

  updated = 0
  skipped = 0

  try:
    with SessionLocal() as db:
      for product_id in product_ids:
        changed = refresh_published_product(db, product_id)

        if changed:
          updated += 1
          print(f"Updated product {product_id}")
        else:
          skipped += 1

  except EmbeddingUnavailable as exc:
    raise SystemExit(f"Embedding refresh failed: {exc}") from None

  print(f"Updated: {updated}")
  print(f"Skipped: {skipped}")


if __name__ == "__main__":
  main()
