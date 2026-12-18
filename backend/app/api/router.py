from fastapi import APIRouter

from app.modules.catalog.routers.admin_products import router as admin_products_router
from app.modules.catalog.routers.admin_references import (
  router as admin_references_router,
)
from app.modules.catalog.routers.images import router as images_router
from app.modules.catalog.routers.moderation import router as moderation_router
from app.modules.catalog.routers.products import router as products_router
from app.modules.catalog.routers.recommendations import (
  router as recommendations_router,
)
from app.modules.catalog.routers.references import (
  router as references_router,
)
from app.modules.catalog.routers.reviews import router as reviews_router
from app.modules.catalog.routers.wishlist import router as wishlist_router
from app.modules.commerce.routers.admin_orders import router as admin_orders_router
from app.modules.commerce.routers.cart import router as cart_router
from app.modules.commerce.routers.orders import router as orders_router
from app.modules.commerce.routers.payments import router as payments_router
from app.modules.commerce.routers.project_statistics import (
  router as project_statistics_router,
)
from app.modules.commerce.routers.statistics import router as statistics_router
from app.modules.distribution.routers.builds import router as builds_router
from app.modules.distribution.routers.downloads import router as downloads_router
from app.modules.distribution.routers.library import router as library_router
from app.modules.identity.routers.admin_users import router as admin_users_router
from app.modules.identity.routers.auth import router as auth_router
from app.modules.identity.routers.users import router as users_router
from app.modules.projects.routers.invitations import router as invitations_router
from app.modules.projects.routers.members import router as members_router
from app.modules.projects.routers.projects import admin_router as admin_creation_router
from app.modules.projects.routers.projects import router as projects_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(references_router)
api_router.include_router(admin_references_router)

api_router.include_router(admin_products_router)

api_router.include_router(projects_router)
api_router.include_router(admin_creation_router)

api_router.include_router(invitations_router)

api_router.include_router(members_router)

api_router.include_router(moderation_router)

api_router.include_router(products_router)

api_router.include_router(images_router)

api_router.include_router(cart_router)

api_router.include_router(orders_router)

api_router.include_router(library_router)

api_router.include_router(payments_router)

api_router.include_router(builds_router)

api_router.include_router(downloads_router)

api_router.include_router(wishlist_router)

api_router.include_router(reviews_router)

api_router.include_router(recommendations_router)

api_router.include_router(statistics_router)

api_router.include_router(project_statistics_router)

api_router.include_router(admin_users_router)

api_router.include_router(admin_orders_router)
