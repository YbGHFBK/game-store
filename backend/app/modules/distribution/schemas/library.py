from datetime import datetime

from pydantic import BaseModel


class LibraryEntry(BaseModel):
  product_id: int
  title: str
  acquired_at: datetime


class Ownership(BaseModel):
  product_id: int
  owned: bool
