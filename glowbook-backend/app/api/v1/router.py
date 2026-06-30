from fastapi import APIRouter
from app.api.v1 import auth, providers, bookings, reviews, admin

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router)
api_router.include_router(providers.router)
api_router.include_router(bookings.router)
api_router.include_router(reviews.router)
api_router.include_router(admin.router)
