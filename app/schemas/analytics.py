"""QR Code Pydantic schemas."""
import uuid

from app.schemas.base import BaseSchema, TimestampSchema, UUIDSchema


class QRCodeOut(UUIDSchema, TimestampSchema):
    shop_id: uuid.UUID
    qr_image_url: str | None
    menu_url: str
    total_scans: int


class AnalyticsDashboard(BaseSchema):
    total_scans: int
    unique_visitors: int
    scans_today: int
    scans_this_week: int
    scans_this_month: int
    top_devices: list[dict]
    top_browsers: list[dict]


class TopItemsOut(BaseSchema):
    item_name: str
    view_count: int


class ScanTrendOut(BaseSchema):
    date: str
    scans: int
