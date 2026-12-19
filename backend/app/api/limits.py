import re

from fastapi import HTTPException
from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.api.errors import error_response
from app.core.config import get_settings
from app.modules.catalog.services.image_storage import MAX_BYTES

UPLOAD = re.compile(r"/api/v1/(?:projects|admin/products)/[0-9]+/(files|images)/?")
FORM_OVERHEAD = 64 * 1024


class BodyLimit:
  def __init__(self, app: ASGIApp):
    self.app = app

  async def __call__(self, scope: Scope, receive: Receive, send: Send):
    if scope["type"] != "http":
      return await self.app(scope, receive, send)

    settings = get_settings()
    headers = Headers(scope=scope)
    limit = settings.max_request_bytes
    route = UPLOAD.fullmatch(scope["path"])
    if (
      route
      and scope["method"] == "POST"
      and headers.get("content-type", "").split(";")[0].strip().lower()
      == "multipart/form-data"
    ):
      limit = (
        settings.max_build_bytes if route[1] == "files" else MAX_BYTES
      ) + FORM_OVERHEAD

    lengths = headers.getlist("content-length")
    if lengths:
      raw = lengths[0]
      if len(lengths) != 1 or not re.fullmatch("[0-9]{1,20}", raw):
        return await error_response(400, "Invalid Content-Length")(scope, receive, send)
      if int(raw) > limit:
        return await error_response(413, "Request too large")(scope, receive, send)

    size = 0

    async def limited_receive() -> Message:
      nonlocal size
      message = await receive()
      size += len(message.get("body", b""))
      if size > limit:
        raise HTTPException(413, "Request too large")
      return message

    await self.app(scope, limited_receive, send)
