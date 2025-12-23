from fastapi import APIRouter
from app.api.v1.endpoints import mess, shops, users, auth
# from app.api.v1.endpoints import reviews

api_router = APIRouter()
api_router.include_router(auth.router, tags=["login"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(mess.router, prefix="/mess", tags=["mess"])
api_router.include_router(shops.router, prefix="/shops", tags=["shops"])
