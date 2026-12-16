from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.commerce.services.mock_provider import MockMethod


class PaymentRequest(BaseModel):
  model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
  idempotency_key: str = Field(
    min_length=1, max_length=128, pattern=r"^[a-zA-Z0-9._:-]+$"
  )
  payment_method: MockMethod = "mock"


class PaymentRead(BaseModel):
  model_config = ConfigDict(from_attributes=True)
  id: int
  order_id: int
  transaction_id: UUID
  amount: Decimal
  status: str
  payment_method: str
  created_at: datetime
  completed_at: datetime | None
