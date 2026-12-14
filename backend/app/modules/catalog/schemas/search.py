from pydantic import BaseModel, ConfigDict, Field


class CatalogQuery(BaseModel):
  model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
  page: int = Field(default=1, ge=1, le=2147483647)
  limit: int = Field(default=20, ge=1, le=100)
