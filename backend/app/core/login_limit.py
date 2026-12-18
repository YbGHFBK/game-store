from collections import OrderedDict, deque
from math import ceil
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request


class LoginLimiter:
  """Single-process sliding window; use a shared limiter before scaling workers."""

  def __init__(self, attempts: int = 10, window: int = 60):
    self.attempts = attempts
    self.window = window
    self.clients: OrderedDict[str, deque[float]] = OrderedDict()
    self.lock = Lock()

  def retry_after(self, host: str) -> int:
    with self.lock:
      now = monotonic()
      cutoff = now - self.window
      while self.clients and next(iter(self.clients.values()))[-1] <= cutoff:
        self.clients.popitem(last=False)
      if host not in self.clients and len(self.clients) >= 10000:
        return self.window
      times = self.clients.setdefault(host, deque())
      while times and times[0] <= cutoff:
        times.popleft()
      if len(times) >= self.attempts:
        return ceil(times[0] - cutoff)
      times.append(now)
      self.clients.move_to_end(host)
      return 0


login_limiter = LoginLimiter()


def check_login_limit(request: Request) -> None:
  delay = login_limiter.retry_after(
    request.client.host if request.client else "unknown"
  )
  if delay:
    raise HTTPException(
      429, "Too many login attempts", headers={"Retry-After": str(delay)}
    )
