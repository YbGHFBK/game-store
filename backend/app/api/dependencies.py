from typing import Annotated

from app.core.config import Settings, get_settings
from app.db.session import get_db
from fastapi import Depends
from sqlalchemy.orm import Session

SettingsDep = Annotated[Settings, Depends(get_settings)]
DbSession = Annotated[Session, Depends(get_db)]
