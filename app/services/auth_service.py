from __future__ import annotations

import uuid

import redis.asyncio as aioredis
from fastapi import HTTPException, status
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    create_email_verification_token,
    create_password_reset_token,
    create_refresh_token,
    decode_token,
    get_token_jti,
    hash_password,
    verify_password,
)
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.auth import RegisterRequest, TokenResponse
from app.workers.email_tasks import send_verification_email_task, send_password_reset_email_task


class AuthService:
    def __init__(self, db: AsyncSession, redis: aioredis.Redis) -> None:
        self.db = db
        self.redis = redis
        self.user_repo = UserRepository(db)

    async def register(self, data: RegisterRequest) -> User:
        if await self.user_repo.email_exists(data.email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already registered",
            )
        user = await self.user_repo.create(
            full_name=data.full_name,
            email=data.email.lower(),
            password_hash=hash_password(data.password),
            role=UserRole.SHOP_OWNER,
        )
        # Send verification email async
        token = create_email_verification_token(user.email)
        send_verification_email_task.delay(user.email, user.full_name, token)
        return user

    async def login(self, email: str, password: str) -> TokenResponse:
        user = await self.user_repo.get_by_email(email.lower())
        if not user or not verify_password(password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account deactivated",
            )
        extra = {"role": user.role}
        return TokenResponse(
            access_token=create_access_token(str(user.id), extra=extra),
            refresh_token=create_refresh_token(str(user.id)),
        )

    async def refresh_tokens(self, refresh_token: str) -> TokenResponse:
        try:
            payload = decode_token(refresh_token)
            if payload.get("type") != "refresh":
                raise ValueError
            user_id = payload["sub"]
            jti = payload.get("jti")
        except (JWTError, ValueError, KeyError):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token",
            )

        # Check blacklist
        if jti and await self.redis.get(f"blacklist:{jti}"):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has been revoked",
            )

        user = await self.user_repo.get_by_id(uuid.UUID(user_id))
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive",
            )

        # Blacklist old refresh token
        if jti:
            from app.core.config import settings
            expire = settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400
            await self.redis.setex(f"blacklist:{jti}", expire, "1")

        extra = {"role": user.role}
        return TokenResponse(
            access_token=create_access_token(str(user.id), extra=extra),
            refresh_token=create_refresh_token(str(user.id)),
        )

    async def logout(self, access_token: str, refresh_token: str | None = None) -> None:
        from app.core.config import settings

        # Blacklist access token JTI
        if jti := get_token_jti(access_token):
            expire = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
            await self.redis.setex(f"blacklist:{jti}", expire, "1")

        # Blacklist refresh token JTI
        if refresh_token:
            if jti := get_token_jti(refresh_token):
                expire = settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400
                await self.redis.setex(f"blacklist:{jti}", expire, "1")

    async def verify_email(self, token: str) -> None:
        try:
            payload = decode_token(token)
            if payload.get("type") != "email_verification":
                raise ValueError
            email: str = payload["sub"]
        except (JWTError, ValueError, KeyError):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired verification token",
            )
        user = await self.user_repo.get_by_email(email)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        if user.is_verified:
            return  # idempotent
        await self.user_repo.update(user, is_verified=True)

    async def forgot_password(self, email: str) -> None:
        user = await self.user_repo.get_by_email(email.lower())
        if not user:
            return  # Don't reveal email existence
        token = create_password_reset_token(user.email)
        send_password_reset_email_task.delay(user.email, user.full_name, token)

    async def reset_password(self, token: str, new_password: str) -> None:
        try:
            payload = decode_token(token)
            if payload.get("type") != "password_reset":
                raise ValueError
            email: str = payload["sub"]
        except (JWTError, ValueError, KeyError):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired reset token",
            )
        user = await self.user_repo.get_by_email(email)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        await self.user_repo.update(user, password_hash=hash_password(new_password))
