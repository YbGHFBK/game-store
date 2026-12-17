from datetime import datetime
from typing import Annotated, Self

from pydantic import (
  BaseModel,
  ConfigDict,
  EmailStr,
  Field,
  SecretStr,
  StrictBool,
  StringConstraints,
  model_validator,
)

from app.modules.identity.roles import UserRole


class UserCreate(BaseModel):
  model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

  username: Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)
  ]
  email: EmailStr = Field(max_length=254)
  password: SecretStr = Field(min_length=8, max_length=128)


class UserRead(BaseModel):
  model_config = ConfigDict(from_attributes=True)

  id: int
  username: str
  email: str
  role: UserRole
  is_active: bool
  created_at: datetime
  updated_at: datetime


class UserUpdate(BaseModel):
  model_config = ConfigDict(
    extra="forbid",
    hide_input_in_errors=True,
  )

  username: (
    Annotated[
      str,
      StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=64,
      ),
    ]
    | None
  ) = None

  email: EmailStr | None = Field(default=None, max_length=254)

  @model_validator(mode="after")
  def validate_changes(self) -> Self:
    if not self.model_fields_set:
      raise ValueError("At least one field is required")

    if "username" in self.model_fields_set and self.username is None:
      raise ValueError("Username cannot be null")

    if "email" in self.model_fields_set and self.email is None:
      raise ValueError("Email cannot be null")

    return self


class PasswordChange(BaseModel):
  model_config = ConfigDict(
    extra="forbid",
    hide_input_in_errors=True,
  )

  current_password: SecretStr
  new_password: SecretStr = Field(min_length=8, max_length=128)


class AccountState(BaseModel):
  model_config = ConfigDict(extra="forbid")
  is_active: StrictBool
