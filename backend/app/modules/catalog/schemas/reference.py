from typing import Annotated

from pydantic import (
  BaseModel,
  ConfigDict,
  Field,
  HttpUrl,
  StringConstraints,
)

CompanyName = Annotated[
  str,
  StringConstraints(
    strip_whitespace=True,
    min_length=1,
    max_length=150,
  ),
]

CategoryName = Annotated[
  str,
  StringConstraints(
    strip_whitespace=True,
    min_length=1,
    max_length=100,
  ),
]

CategorySlug = Annotated[
  str,
  StringConstraints(
    strip_whitespace=True,
    min_length=1,
    max_length=100,
    pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
  ),
]

Description = Annotated[
  str,
  StringConstraints(
    strip_whitespace=True,
    min_length=1,
    max_length=5000,
  ),
]


class CompanyWrite(BaseModel):
  model_config = ConfigDict(extra="forbid")

  name: CompanyName
  description: Description | None = None
  website: HttpUrl | None = Field(default=None, max_length=2048)


class CompanyRead(CompanyWrite):
  model_config = ConfigDict(from_attributes=True)

  id: int


class CategoryWrite(BaseModel):
  model_config = ConfigDict(extra="forbid")

  name: CategoryName
  slug: CategorySlug
  description: Description | None = None


class CategoryRead(CategoryWrite):
  model_config = ConfigDict(from_attributes=True)

  id: int
