from sqlalchemy.orm import Session

from app.modules.distribution.models.download_log import DownloadLog


def record_request(db: Session, user_id: int, file_id: int) -> None:
  """A request was authorized. The client may still interrupt the transfer."""
  db.add(DownloadLog(user_id=user_id, product_file_id=file_id))
