"""
SmartMenuQR — FastAPI Application Entry Point
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.api.admin.router import router as admin_router
from app.api.analytics.router import router as analytics_router
from app.api.auth.router import router as auth_router
from app.api.categories.router import router as categories_router
from app.api.menu_items.router import router as menu_items_router
from app.api.offers.router import router as offers_router
from app.api.public.router import router as public_router
from app.api.qr.router import router as qr_router
from app.api.settings.router import router as settings_router
from app.api.shops.router import router as shops_router
from app.core.config import settings
from app.db.session import engine
from app.middleware.middleware import (
    AnalyticsMiddleware,
    RateLimitMiddleware,
    RequestLoggingMiddleware,
    SecurityHeadersMiddleware,
)

# ─── Logging ─────────────────────────────────────────────────────────────────

logger.add(
    "logs/app.log",
    rotation="10 MB",
    retention="7 days",
    compression="zip",
    enqueue=True,
    level="INFO",
)


# ─── Lifespan ─────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"🚀 Starting {settings.APP_NAME} v{settings.APP_VERSION} [{settings.ENVIRONMENT}]")
    yield
    logger.info("👋 Shutting down...")
    await engine.dispose()


# ─── App factory ──────────────────────────────────────────────────────────────

def create_app() -> FastAPI:
    app = FastAPI(
        title="SmartMenuQR API",
        description=(
            "Production-ready multi-tenant QR digital menu backend. "
            "Built with FastAPI, PostgreSQL, Redis, Celery, and Azure Blob Storage."
        ),
        version=settings.APP_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # ── CORS ────────────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Custom middleware (applied in reverse order) ─────────────────────────
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(AnalyticsMiddleware)
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(RequestLoggingMiddleware)

    # ── Routers ─────────────────────────────────────────────────────────────
    api_prefix = "/api/v1"
    app.include_router(auth_router, prefix=api_prefix)
    app.include_router(shops_router, prefix=api_prefix)
    app.include_router(categories_router, prefix=api_prefix)
    app.include_router(menu_items_router, prefix=api_prefix)
    app.include_router(offers_router, prefix=api_prefix)
    app.include_router(qr_router, prefix=api_prefix)
    app.include_router(analytics_router, prefix=api_prefix)
    app.include_router(settings_router, prefix=api_prefix)
    app.include_router(admin_router, prefix=api_prefix)
    app.include_router(public_router, prefix=api_prefix)

    # ── Health check ────────────────────────────────────────────────────────
    @app.get("/health", tags=["Health"], summary="Health check")
    async def health():
        return {"status": "ok", "app": settings.APP_NAME, "version": settings.APP_VERSION}

    @app.get("/", include_in_schema=False)
    async def root():
        return {"message": f"Welcome to {settings.APP_NAME} API. Docs at /docs"}

    return app


app = create_app()
