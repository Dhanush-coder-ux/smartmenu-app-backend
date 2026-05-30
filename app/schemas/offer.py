import uuid
from datetime import date

from pydantic import Field, model_validator

from app.schemas.base import BaseSchema, TimestampSchema, UUIDSchema


class OfferCreate(BaseSchema):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    discount_percentage: float = Field(gt=0, le=100)
    start_date: date
    end_date: date
    is_active: bool = True

    @model_validator(mode="after")
    def validate_dates(self) -> "OfferCreate":
        if self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self


class OfferUpdate(BaseSchema):
    title: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    discount_percentage: float | None = Field(None, gt=0, le=100)
    start_date: date | None = None
    end_date: date | None = None
    is_active: bool | None = None


class OfferOut(UUIDSchema, TimestampSchema):
    shop_id: uuid.UUID
    title: str
    description: str | None
    banner_url: str | None
    discount_percentage: float
    start_date: date
    end_date: date
    is_active: bool
    is_expired: bool = False

    @model_validator(mode="after")
    def set_expired(self) -> "OfferOut":
        from datetime import date as _date
        self.is_expired = self.end_date < _date.today()
        return self
