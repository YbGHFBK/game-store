from typing import Literal

from pydantic import BaseModel, ConfigDict

ImageType = Literal["cover", "screenshot"]


class ImageRead(BaseModel):
  model_config = ConfigDict(from_attributes=True)
  id: int
  image_type: ImageType
  sort_order: int
  url: str | None = None
