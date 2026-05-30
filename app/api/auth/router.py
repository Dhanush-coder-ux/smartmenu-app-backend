from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

import redis.asyncio as aioredis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_active_user, get_db, get_redis
from app.models.user import User
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RefreshTokenRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    VerifyEmailRequest,
)
from app.schemas.user import UserOut
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])
bearer = HTTPBearer(auto_error=False)


def _get_svc(
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis),
) -> AuthService:
    return AuthService(db, redis)


@router.post("/register", response_model=UserOut, status_code=201,
             summary="Register a new shop owner")
async def register(data: RegisterRequest, svc: AuthService = Depends(_get_svc)):
    return await svc.register(data)


@router.post("/login", response_model=TokenResponse,
             summary="Login and get JWT tokens")
async def login(data: LoginRequest, svc: AuthService = Depends(_get_svc)):
    return await svc.login(data.email, data.password)


@router.post("/refresh", response_model=TokenResponse,
             summary="Rotate refresh token")
async def refresh_token(data: RefreshTokenRequest, svc: AuthService = Depends(_get_svc)):
    return await svc.refresh_tokens(data.refresh_token)


@router.post("/logout", response_model=MessageResponse,
             summary="Revoke access and refresh tokens")
async def logout(
    data: RefreshTokenRequest,
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    svc: AuthService = Depends(_get_svc),
):
    access_token = credentials.credentials if credentials else ""
    await svc.logout(access_token, data.refresh_token)
    return MessageResponse(message="Logged out successfully")


@router.post("/verify-email", response_model=MessageResponse)
async def verify_email(data: VerifyEmailRequest, svc: AuthService = Depends(_get_svc)):
    await svc.verify_email(data.token)
    return MessageResponse(message="Email verified successfully")


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(data: ForgotPasswordRequest, svc: AuthService = Depends(_get_svc)):
    await svc.forgot_password(data.email)
    return MessageResponse(message="If that email exists, a reset link has been sent")


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(data: ResetPasswordRequest, svc: AuthService = Depends(_get_svc)):
    await svc.reset_password(data.token, data.new_password)
    return MessageResponse(message="Password reset successfully")


@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_active_user)):
    return current_user
