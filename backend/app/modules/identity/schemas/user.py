from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, SecretStr

from app.modules.identity.roles import UserRole


class UserCreate(BaseModel):
  model_config = ConfigDict(extra="forbid")

  username: str = Field(min_length=1, max_length=64)
  email: str = Field(min_length=1, max_length=254)
  password: SecretStr = Field(min_length=1)


class UserRead(BaseModel):
  model_config = ConfigDict(from_attributes=True)

  id: int
  username: str
  email: str
  role: UserRole
  is_active: bool
  created_at: datetime
  updated_at: datetime
