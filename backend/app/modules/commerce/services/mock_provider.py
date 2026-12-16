from datetime import datetime, timezone
from typing import Literal

from app.modules.commerce.models.payment import Payment

MockMethod = Literal["mock", "mock_decline"]


def charge(payment: Payment) -> None:
  """Deterministic local simulation. No external side effects."""
  payment.status = "succeeded" if payment.payment_method == "mock" else "failed"
  payment.completed_at = datetime.now(timezone.utc)
