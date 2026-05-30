import re
import uuid

from pydantic import Field, field_validator

from app.schemas.base import BaseSchema, TimestampSchema, UUIDSchema


class ShopCreate(BaseSchema):
    shop_name: str = Field(min_length=2, max_length=255)
    slug: str = Field(min_length=2, max_length=100)
    description: str | None = None
    address: str | None = None
    phone: str | None = None
    whatsapp: str | None = None
    opening_time: str | None = None
    closing_time: str | None = None

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, v: str) -> str:
        if not re.match(r"^[a-z0-9-]+$", v):
            raise ValueError("Slug must be lowercase alphanumeric with hyphens only")
        return v


class ShopUpdate(BaseSchema):
    shop_name: str | None = Field(None, min_length=2, max_length=255)
    description: str | None = None
    address: str | None = None
    phone: str | None = None
    whatsapp: str | None = None
    opening_time: str | None = None
    closing_time: str | None = None


class ShopOut(UUIDSchema, TimestampSchema):
    owner_id: uuid.UUID
    shop_name: str
    slug: str
    description: str | None
    logo_url: str | None
    banner_url: str | None
    address: str | None
    phone: str | None
    whatsapp: str | None
    opening_time: str | None
    closing_time: str | None
    is_active: bool


class ShopPublicOut(BaseSchema):
    """Minimal shop data for public menu pages."""
    shop_name: str
    slug: str
    description: str | None
    logo_url: str | None
    banner_url: str | None
    address: str | None
    phone: str | None
    whatsapp: str | None
    opening_time: str | None
    closing_time: str | None
