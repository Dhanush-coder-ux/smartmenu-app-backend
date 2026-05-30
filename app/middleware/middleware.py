"""
Custom middleware stack for SmartMenuQR.
"""
from __future__ import annotations

import time
import uuid
from typing import Callable

import redis.asyncio as aioredis
from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings


# ─── Request Logging ──────────────────────────────────────────────────────────

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        start = time.perf_counter()

        logger.info(
            f"→ {request.method} {request.url.path} | id={request_id} | ip={request.client.host if request.client else 'unknown'}"
        )

        try:
            response = await call_next(request)
        except Exception as exc:
            logger.exception(f"Unhandled exception on {request.method} {request.url.path}: {exc}")
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={"detail": "Internal server error"},
            )

        elapsed = (time.perf_counter() - start) * 1000
        logger.info(
            f"← {request.method} {request.url.path} | {response.status_code} | {elapsed:.1f}ms | id={request_id}"
        )
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time"] = f"{elapsed:.1f}ms"
        return response


# ─── Rate Limiting ────────────────────────────────────────────────────────────

class RateLimitMiddleware(BaseHTTPMiddleware):
    """Sliding-window rate limiter backed by Redis."""

    def __init__(self, app, redis_url: str = settings.REDIS_URL) -> None:
        super().__init__(app)
        self._redis_url = redis_url
        self._redis: aioredis.Redis | None = None

    async def _get_redis(self) -> aioredis.Redis:
        if self._redis is None:
            self._redis = aioredis.from_url(self._redis_url, decode_responses=True)
        return self._redis

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if request.url.path in ("/health", "/"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        key = f"rate_limit:{client_ip}:{int(time.time() // 60)}"

        try:
            redis = await self._get_redis()
            current = await redis.incr(key)
            if current == 1:
                await redis.expire(key, 60)

            limit = settings.RATE_LIMIT_PER_MINUTE
            if current > limit:
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={"detail": "Rate limit exceeded. Try again in a minute."},
                    headers={"Retry-After": "60", "X-RateLimit-Limit": str(limit)},
                )
        except Exception:
            pass

        return await call_next(request)


# ─── Security Headers ─────────────────────────────────────────────────────────

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        if settings.ENVIRONMENT == "production":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response


# ─── Analytics Tracking ───────────────────────────────────────────────────────

class AnalyticsMiddleware(BaseHTTPMiddleware):
    """Passively track public menu scans."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)

        if (
            request.url.path.startswith("/public/menu/")
            and response.status_code == 200
        ):
            slug = request.url.path.split("/public/menu/")[-1].split("/")[0]
            if slug:
                ua = request.headers.get("User-Agent", "")
                device_type = _detect_device(ua)
                browser = _detect_browser(ua)
                client_ip = request.client.host if request.client else "unknown"
                request.state.analytics_payload = {
                    "slug": slug,
                    "visitor_ip": client_ip,
                    "device_type": device_type,
                    "browser": browser,
                }

        return response


def _detect_device(ua: str) -> str:
    ua_lower = ua.lower()
    if any(k in ua_lower for k in ("iphone", "android", "mobile")):
        return "mobile"
    if "tablet" in ua_lower or "ipad" in ua_lower:
        return "tablet"
    return "desktop"


def _detect_browser(ua: str) -> str:
    ua_lower = ua.lower()
    if "chrome" in ua_lower and "edg" not in ua_lower:
        return "Chrome"
    if "firefox" in ua_lower:
        return "Firefox"
    if "safari" in ua_lower and "chrome" not in ua_lower:
        return "Safari"
    if "edg" in ua_lower:
        return "Edge"
    return "Other"
