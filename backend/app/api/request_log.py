import json
import logging
from time import perf_counter
from uuid import uuid4

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.api.errors import error_response

logger = logging.getLogger("uvicorn.error.game_store")


class RequestLog:
  def __init__(self, app: ASGIApp):
    self.app = app

  async def __call__(self, scope: Scope, receive: Receive, send: Send):
    if scope["type"] != "http":
      return await self.app(scope, receive, send)
    started = perf_counter()
    request_id = uuid4().hex
    scope.setdefault("state", {})["request_id"] = request_id
    status = None
    failure = None

    async def respond(message: Message):
      nonlocal status
      if message["type"] == "http.response.start":
        status = message["status"]
        message.setdefault("headers", []).append((b"x-request-id", request_id.encode()))
      await send(message)

    try:
      await self.app(scope, receive, respond)
    except Exception as exc:
      failure = type(exc).__name__
      if status is not None:
        raise
      await error_response(500, "Internal server error")(scope, receive, respond)
    finally:
      # Log the route pattern only. URLs, headers, exceptions and bodies can contain secrets.
      event = dict(
        request_id=request_id,
        method=scope["method"],
        route=getattr(scope.get("route"), "path", "unmatched"),
        status=status,
        duration_ms=round((perf_counter() - started) * 1000, 2),
        failure=failure,
      )
      logger.log(logging.ERROR if failure else logging.INFO, json.dumps(event))
