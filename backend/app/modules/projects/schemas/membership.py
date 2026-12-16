from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.projects.types import PermissionCode, RoleCode


class MemberRead(BaseModel):
  user_id: int
  joined_at: datetime
  is_owner: bool
  roles: list[RoleCode]
  permissions: list[PermissionCode]


class RoleUpdate(BaseModel):
  model_config = ConfigDict(extra="forbid")
  roles: set[RoleCode]


class PermissionUpdate(BaseModel):
  model_config = ConfigDict(extra="forbid")
  permissions: set[PermissionCode]


class OwnershipTransfer(BaseModel):
  model_config = ConfigDict(extra="forbid")
  new_owner_user_id: int = Field(gt=0, le=2147483647)


class AuditRead(BaseModel):
  model_config = ConfigDict(from_attributes=True)
  id: int
  product_id: int
  actor_user_id: int
  action: str
  details: dict
  created_at: datetime
