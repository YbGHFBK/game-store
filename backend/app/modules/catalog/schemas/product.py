from datetime import date
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import (
  BaseModel,
  ConfigDict,
  Field,
  StringConstraints,
  computed_field,
  field_validator,
  model_validator,
)

from app.modules.catalog.schemas.image import ImageRead
from app.modules.catalog.services.pricing import final_price as discounted_price
from app.modules.catalog.types import ProductStatus, ProductType

Name = Annotated[str, StringConstraints(min_length=1, max_length=200)]
Slug = Annotated[
  str, StringConstraints(max_length=150, pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
]
Price = Annotated[
  Decimal, Field(ge=0, max_digits=12, decimal_places=2, allow_inf_nan=False)
]
ReferenceId = Annotated[int, Field(gt=0, le=2**63 - 1)]
Size = Annotated[int, Field(gt=0, le=2**31 - 1)]


class Requirement(BaseModel):
  model_config = ConfigDict(
    extra="forbid", str_strip_whitespace=True, from_attributes=True
  )
  platform: str = Field(min_length=1, max_length=64)
  requirement_type: Literal["minimum", "recommended"]
  os: Name | None = None
  processor: Name | None = None
  graphics: Name | None = None
  memory_mb: Size | None = None
  storage_mb: Size | None = None
  additional_notes: str | None = None


class ProductFields(BaseModel):
  model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

  @field_validator("requirements", check_fields=False)
  @classmethod
  def unique_requirements(cls, items):
    if items:
      keys = {(row.platform.casefold(), row.requirement_type) for row in items}
      if len(keys) != len(items):
        raise ValueError("Duplicate requirement type for platform")
    return items

  developer_id: ReferenceId | None = None
  publisher_id: ReferenceId | None = None
  release_date: date | None = None
  age_rating: int | None = Field(default=None, ge=0, le=18)


class ProductCreate(ProductFields):
  title: Name
  slug: Slug
  product_type: ProductType
  description: str = ""
  price: Price = Decimal("0")
  discount_percent: int = Field(default=0, ge=0, le=100)
  category_ids: list[ReferenceId] = Field(default_factory=list)
  requirements: list[Requirement] = Field(default_factory=list)


class ProductUpdate(ProductFields):
  title: Name | None = None
  slug: Slug | None = None
  product_type: ProductType | None = None
  description: str | None = None
  price: Price | None = None
  discount_percent: int | None = Field(default=None, ge=0, le=100)
  category_ids: list[ReferenceId] | None = None
  requirements: list[Requirement] | None = None

  @model_validator(mode="after")
  def validate_changes(self) -> Self:
    if not self.model_fields_set:
      raise ValueError("Empty update")
    for key in self.model_fields_set - ProductFields.model_fields.keys():
      if getattr(self, key) is None:
        raise ValueError("Cannot clear required field")
    return self


class ProductRead(ProductCreate):
  model_config = ConfigDict(from_attributes=True)
  id: int

  @computed_field
  @property
  def final_price(self) -> Decimal:
    return discounted_price(self.price, self.discount_percent)

  images: list[ImageRead] = Field(default_factory=list)

  @model_validator(mode="after")
  def image_links(self) -> Self:
    public = getattr(self, "status", ProductStatus.PUBLISHED) == ProductStatus.PUBLISHED
    for image in self.images:
      image.url = f"/api/v1/products/{self.id}/images/{image.id}" if public else None
    return self


class ProjectRead(ProductRead):
  owner_user_id: int
  status: ProductStatus
  moderation_reason: str | None


class PublicProductRead(ProductRead):
  average_rating: Decimal | None = None
  review_count: int = 0
