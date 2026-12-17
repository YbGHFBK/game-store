import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.mixins import TimestampMixin


class Review(TimestampMixin, Base):
  __tablename__ = "reviews"
  __table_args__ = (
    sa.UniqueConstraint("user_id", "product_id"),
    sa.CheckConstraint("rating BETWEEN 1 AND 5", name="ck_review_rating"),
    {"schema": "catalog"},
  )
  id: Mapped[int] = mapped_column(sa.BigInteger, primary_key=True)
  user_id: Mapped[int] = mapped_column(sa.ForeignKey("identity.users.id"))
  product_id: Mapped[int] = mapped_column(
    sa.ForeignKey("catalog.products.id"), index=True
  )
  rating: Mapped[int] = mapped_column(sa.SmallInteger)
  content: Mapped[str] = mapped_column(sa.Text)
  is_visible: Mapped[bool] = mapped_column(server_default=sa.true())
