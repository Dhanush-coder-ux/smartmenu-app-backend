import uuid
from datetime import datetime

from pydantic import EmailStr

from app.models.user import UserRole
from app.schemas.base import BaseSchema, TimestampSchema, UUIDSchema


class UserBase(BaseSchema):
    full_name: str
    email: EmailStr


class UserOut(UUIDSchema, TimestampSchema):
    full_name: str
    email: str
    role: UserRole
    is_active: bool
    is_verified: bool


class UserUpdate(BaseSchema):
    full_name: str | None = None
