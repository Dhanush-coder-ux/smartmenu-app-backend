import uuid

from pydantic import Field, model_validator

from app.schemas.base import BaseSchema, TimestampSchema, UUIDSchema


class MenuItemCreate(BaseSchema):
    category_id: uuid.UUID | None = None
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    price: float = Field(gt=0)
    offer_price: float | None = Field(None, gt=0)
    spicy_level: int = Field(default=0, ge=0, le=3)
    preparation_time: int | None = Field(None, gt=0)
    calories: int | None = Field(None, ge=0)
    is_veg: bool = False
    is_available: bool = True
    is_featured: bool = False
    is_bestseller: bool = False
    display_order: int = 0

    @model_validator(mode="after")
    def compute_discount(self) -> "MenuItemCreate":
        if self.offer_price and self.price:
            if self.offer_price >= self.price:
                raise ValueError("offer_price must be less than price")
            self.discount_percentage = round((1 - self.offer_price / self.price) * 100, 2)
        return self

    discount_percentage: float | None = None


class MenuItemUpdate(BaseSchema):
    category_id: uuid.UUID | None = None
    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    price: float | None = Field(None, gt=0)
    offer_price: float | None = Field(None, gt=0)
    spicy_level: int | None = Field(None, ge=0, le=3)
    preparation_time: int | None = None
    calories: int | None = None
    is_veg: bool | None = None
    is_available: bool | None = None
    is_featured: bool | None = None
    is_bestseller: bool | None = None
    display_order: int | None = None


class MenuItemOut(UUIDSchema, TimestampSchema):
    shop_id: uuid.UUID
    category_id: uuid.UUID | None
    name: str
    description: str | None
    image_url: str | None
    price: float
    offer_price: float | None
    discount_percentage: float | None
    spicy_level: int
    preparation_time: int | None
    calories: int | None
    is_veg: bool
    is_available: bool
    is_featured: bool
    is_bestseller: bool
    display_order: int
