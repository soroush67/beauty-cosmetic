import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.middleware.sessions import SessionMiddleware
from sqladmin import Admin

from app.core.config import settings
from app.core.database import engine, AsyncSessionLocal, Base
from app.core.redis_client import get_redis, close_redis
from app.api.v1.router import api_router
from app.admin.views import (
    AdminAuth, UserAdmin, ProviderAdmin, BookingAdmin,
    ReviewAdmin, GiftCardAdmin, MembershipPlanAdmin,
    StaffAdmin, AuditLogAdmin, B2BListingAdmin,
)

logging.basicConfig(
    level=logging.DEBUG if settings.APP_DEBUG else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting GlowBook API...")
    await _ensure_admin_user()
    await get_redis()
    logger.info("GlowBook API ready.")
    yield
    await close_redis()
    await engine.dispose()
    logger.info("GlowBook API shutdown complete.")


async def _ensure_admin_user():
    from app.models.user import User, UserRole
    from app.core.security import hash_password
    from sqlalchemy import select

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User).where(User.email == settings.FIRST_ADMIN_EMAIL))
        if not result.scalar_one_or_none():
            admin = User(
                email=settings.FIRST_ADMIN_EMAIL,
                full_name="System Administrator",
                password_hash=hash_password(settings.FIRST_ADMIN_PASSWORD),
                role=UserRole.ADMIN,
                is_active=True,
                is_verified=True,
            )
            db.add(admin)
            await db.commit()
            logger.info(f"Admin user created: {settings.FIRST_ADMIN_EMAIL}")


app = FastAPI(
    title="GlowBook API",
    description="Beauty & Wellness Marketplace — Production API",
    version="1.0.0",
    docs_url="/api/docs" if settings.APP_DEBUG else None,
    redoc_url="/api/redoc" if settings.APP_DEBUG else None,
    openapi_url="/api/openapi.json" if settings.APP_DEBUG else None,
    lifespan=lifespan,
)

# ===== Middleware =====
app.add_middleware(SessionMiddleware, secret_key=settings.ADMIN_SECRET_KEY, max_age=86400)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration = time.perf_counter() - start

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-Process-Time"] = f"{duration:.4f}"
    if settings.APP_ENV == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


# ===== Admin Panel =====
admin = Admin(
    app,
    engine=engine,
    title="GlowBook Admin",
    base_url="/admin",
    authentication_backend=AdminAuth(secret_key=settings.ADMIN_SECRET_KEY),
)
admin.add_view(UserAdmin)
admin.add_view(ProviderAdmin)
admin.add_view(BookingAdmin)
admin.add_view(ReviewAdmin)
admin.add_view(GiftCardAdmin)
admin.add_view(MembershipPlanAdmin)
admin.add_view(StaffAdmin)
admin.add_view(AuditLogAdmin)
admin.add_view(B2BListingAdmin)

# ===== Routes =====
app.include_router(api_router)


@app.get("/health", tags=["Health"])
async def health():
    try:
        async with AsyncSessionLocal() as db:
            await db.execute(text("SELECT 1"))
        redis = await get_redis()
        await redis.ping()
        return {"status": "healthy", "db": "ok", "redis": "ok"}
    except Exception as e:
        return JSONResponse(status_code=503, content={"status": "unhealthy", "error": str(e)})


@app.exception_handler(404)
async def not_found(request: Request, exc):
    return JSONResponse(status_code=404, content={"detail": "یافت نشد"})


@app.exception_handler(500)
async def server_error(request: Request, exc):
    logger.exception("Unhandled server error")
    return JSONResponse(status_code=500, content={"detail": "خطای داخلی سرور"})
