from datetime import datetime

from pydantic import BaseModel

from app.modules.projects.types import PermissionCode, RoleCode


class MemberRead(BaseModel):
  user_id: int
  joined_at: datetime
  is_owner: bool
  roles: list[RoleCode]
  permissions: list[PermissionCode]
