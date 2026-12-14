from enum import StrEnum


class ProductType(StrEnum):
  GAME = "game"
  SOFTWARE = "software"


class ProductStatus(StrEnum):
  DRAFT = "draft"
  PENDING_REVIEW = "pending_review"
  REJECTED = "rejected"
  PUBLISHED = "published"
  ARCHIVED = "archived"
