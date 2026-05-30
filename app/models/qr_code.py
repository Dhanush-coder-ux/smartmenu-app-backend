import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.shop import Shop


class QRCode(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "qr_codes"

    shop_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("shops.id", ondelete="CASCADE"), nullable=False, index=True, unique=True
    )
    qr_image_url: Mapped[str | None] = mapped_column(String(512))
    menu_url: Mapped[str] = mapped_column(String(512), nullable=False)
    total_scans: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    shop: Mapped["Shop"] = relationship("Shop", back_populates="qr_codes")
