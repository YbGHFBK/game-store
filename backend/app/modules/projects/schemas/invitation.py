from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.projects.types import RoleCode


class InvitationCreate(BaseModel):
  model_config = ConfigDict(extra="forbid")
  invited_user_id: int = Field(gt=0, le=2**31 - 1)
  roles: set[RoleCode] = Field(default_factory=set)


class InvitationRead(BaseModel):
  id: int
  product_id: int
  invited_user_id: int
  invited_by: int
  roles: list[RoleCode]
  status: str
  created_at: datetime
  expires_at: datetime
  resolved_at: datetime | None
