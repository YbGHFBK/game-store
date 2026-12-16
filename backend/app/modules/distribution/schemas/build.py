from datetime import datetime

from pydantic import BaseModel, ConfigDict, StrictBool


class BuildRead(BaseModel):
  model_config = ConfigDict(from_attributes=True)
  id: int
  product_id: int
  version: str
  platform: str
  file_name: str
  file_size: int
  checksum_sha256: str
  is_active: bool
  created_at: datetime


class Activation(BaseModel):
  model_config = ConfigDict(extra="forbid")
  is_active: StrictBool
