from datetime import datetime
from typing import Annotated

from pydantic import (
  BaseModel,
  ConfigDict,
  EmailStr,
  Field,
  SecretStr,
  StringConstraints,
)

from app.modules.identity.roles import UserRole


class UserCreate(BaseModel):
  model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

  username: Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)
  ]
  email: EmailStr = Field(max_length=254)
  password: SecretStr = Field(min_length=15, max_length=128)


class UserRead(BaseModel):
  model_config = ConfigDict(from_attributes=True)

  id: int
  username: str
  email: str
  role: UserRole
  is_active: bool
  created_at: datetime
  updated_at: datetime
