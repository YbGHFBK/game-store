from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, SecretStr, StringConstraints


class LoginRequest(BaseModel):
  model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

  username: Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)
  ]
  password: SecretStr


class AccessTokenResponse(BaseModel):
  access_token: str
  token_type: Literal["bearer"] = "bearer"
