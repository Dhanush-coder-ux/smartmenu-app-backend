from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ─── Password ──────────────────────────────────────────────────────────────


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


# ─── Tokens ────────────────────────────────────────────────────────────────


def _create_token(data: dict[str, Any], expires_delta: timedelta, token_type: str) -> str:
    payload = data.copy()
    now = datetime.now(UTC)
    payload.update(
        {
            "iat": now,
            "exp": now + expires_delta,
            "type": token_type,
            "jti": secrets.token_urlsafe(16),
        }
    )
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_access_token(subject: str, extra: dict[str, Any] | None = None) -> str:
    data = {"sub": subject}
    if extra:
        data.update(extra)
    return _create_token(
        data,
        timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        "access",
    )


def create_refresh_token(subject: str) -> str:
    return _create_token(
        {"sub": subject},
        timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        "refresh",
    )


def create_email_verification_token(email: str) -> str:
    return _create_token(
        {"sub": email, "purpose": "email_verification"},
        timedelta(hours=24),
        "email_verification",
    )


def create_password_reset_token(email: str) -> str:
    return _create_token(
        {"sub": email, "purpose": "password_reset"},
        timedelta(hours=1),
        "password_reset",
    )


def decode_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT. Raises JWTError on failure."""
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])


def get_token_jti(token: str) -> str | None:
    try:
        payload = decode_token(token)
        return payload.get("jti")
    except JWTError:
        return None
