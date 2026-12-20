"""Populate an empty development database in one transaction."""

import os
from contextlib import ExitStack
from decimal import Decimal
from getpass import getpass
from io import BytesIO
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import engine
from app.modules.catalog.models.product import Product, SystemRequirement
from app.modules.catalog.models.product_image import ProductImage
from app.modules.catalog.models.reference import Category, Developer
from app.modules.catalog.schemas.review import ReviewCreate
from app.modules.catalog.services import image_storage, review, wishlist
from app.modules.catalog.services.embeddings import refresh_embedding
from app.modules.catalog.services.moderation import validate_card
from app.modules.commerce.services import cart, order, payment
from app.modules.distribution.models.product_file import ProductFile
from app.modules.distribution.services.storage import store
from app.modules.identity.models.user import User
from app.modules.projects.models.membership import Member

PRODUCTS = [
  (
    "River Town",
    "Стратегии",
    "Строительство города у реки. Развивайте районы и транспорт.",
    "32.99",
    "#135f74",
  ),
  (
    "Island Architect",
    "Стратегии",
    "Стройте портовый город и управляйте экономикой острова.",
    "25.99",
    "#385535",
  ),
  (
    "Polar Circuit",
    "Гонки",
    "Зимние автомобильные гонки на ледяных трассах.",
    "17.99",
    "#34558b",
  ),
  ("Night Sprint", "Гонки", "Уличные гонки по ночному городу.", "12.99", "#88315c"),
  (
    "Light Lab",
    "Графика",
    "Редактор фотографий с коррекцией освещения и цвета.",
    "21.99",
    "#834522",
  ),
  (
    "Pixel Desk",
    "Графика",
    "Программа для рисования и создания пиксельной графики.",
    0,
    "#503790",
  ),
]


def media(db: Session, stack: ExitStack, product: Product, color: str) -> None:
  settings = get_settings()
  cover = Image.new("RGB", (920, 430), color)
  ImageDraw.Draw(cover).text(
    (460, 215), product.title, anchor="mm", font=ImageFont.load_default(size=66)
  )
  buf = BytesIO()
  cover.save(buf, "PNG")
  path = image_storage.store(settings.storage_root, buf.getvalue(), "png")

  def rollback_cover(exc_type, exc, traceback):
    if exc_type is not None:
      path.unlink(missing_ok=True)

  stack.push(rollback_cover)
  db.add(
    ProductImage(
      product_id=product.id, file_path=path.name, image_type="cover", sort_order=0
    )
  )
  archive = BytesIO()
  with ZipFile(archive, "w") as out:
    out.writestr(
      "README.txt", f"{product.title} — демонстрационный архив Game Store.\n"
    )
  archive.seek(0)
  key, size, digest = stack.enter_context(
    store(settings.storage_root, archive, settings.max_build_bytes)
  )
  db.add(
    ProductFile(
      product_id=product.id,
      version="1.0",
      platform="windows",
      file_name=product.slug + ".zip",
      file_path=key,
      file_size=size,
      checksum_sha256=digest,
      is_active=True,
    )
  )


def populate(db: Session, stack: ExitStack, password: str) -> None:
  owner, buyer = [
    User(
      username=name, email=f"{name}@example.com", password_hash=hash_password(password)
    )
    for name in ("demo_owner", "demo_buyer")
  ]
  studio = Developer(name="Demo Studio")
  db.add_all([owner, buyer, studio])
  db.flush()
  categories = {}
  ids = []
  for title, genre, description, price, color in PRODUCTS:
    if genre not in categories:
      categories[genre] = Category(name=genre, slug=f"demo-{len(categories)}")
    item = Product(
      title=title,
      description=description,
      slug="demo-" + title.lower().replace(" ", "-"),
      product_type="software" if genre == "Графика" else "game",
      status="published",
      developer_id=studio.id,
      owner_user_id=owner.id,
      price=Decimal(price),
      discount_percent=20 if title == "Island Architect" else 0,
      categories=[categories[genre]],
      requirements=[
        SystemRequirement(
          platform="windows", requirement_type="minimum", os="Windows 10"
        )
      ],
    )
    validate_card(item)
    db.add(item)
    db.flush()
    db.add(Member(product_id=item.id, user_id=owner.id))
    ids.append(item.id)
    media(db, stack, item, color)
    refresh_embedding(db, item)

  uid = buyer.id
  db.commit()
  for pid in (ids[0], ids[4]):
    cart.add(db, uid, pid)
  purchase = order.checkout(db, uid, "demo-order")
  payment.pay(db, uid, purchase.id, "demo-payment")
  review.create(
    db,
    uid,
    ids[0],
    ReviewCreate(rating=5, content="Удобная схема городского транспорта."),
  )
  review.create(
    db, uid, ids[4], ReviewCreate(rating=4, content="Понравилась коррекция цвета.")
  )
  for pid in (ids[1], ids[5]):
    wishlist.add(db, uid, pid)


def main() -> None:
  if get_settings().environment == "production":
    raise SystemExit("Demo data is disabled in production.")
  # Service commits release savepoints. Only the outer transaction persists the seed.
  with ExitStack() as stack:
    with (
      engine.begin() as conn,
      Session(bind=conn, join_transaction_mode="create_savepoint") as db,
    ):
      conn.execute(text("SELECT pg_advisory_xact_lock(49001)"))
      if db.scalar(select(User.id).limit(1)) or db.scalar(select(Product.id).limit(1)):
        print("Database already populated. No changes.")
        return
      password = os.environ.get("DEMO_PASSWORD") or getpass("Demo password: ")
      if not 8 <= len(password) <= 128:
        raise SystemExit("Use 8 to 128 characters.")
      populate(db, stack, password)
  print("Created demo_owner, demo_buyer and six products.")


if __name__ == "__main__":
  main()
