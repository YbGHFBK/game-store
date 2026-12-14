from datetime import datetime

from pydantic import BaseModel, ConfigDict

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
