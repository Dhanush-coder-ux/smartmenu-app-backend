"""Category Pydantic schemas."""
import uuid

from pydantic import Field

from app.schemas.base import BaseSchema, TimestampSchema, UUIDSchema


class CategoryCreate(BaseSchema):
    name: str = Field(min_length=1, max_length=100)
    display_order: int = 0


class CategoryUpdate(BaseSchema):
    name: str | None = Field(None, min_length=1, max_length=100)
    display_order: int | None = None


class CategoryOut(UUIDSchema, TimestampSchema):
    shop_id: uuid.UUID
    name: str
    image_url: str | None
    display_order: int
