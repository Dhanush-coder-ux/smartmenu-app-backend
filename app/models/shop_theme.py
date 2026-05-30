"""ShopTheme ORM model."""
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.shop import Shop


class ShopTheme(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "shop_themes"

    shop_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("shops.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    primary_color: Mapped[str] = mapped_column(String(7), default="#FF6B35", nullable=False)
    secondary_color: Mapped[str] = mapped_column(String(7), default="#2C3E50", nullable=False)
    font_family: Mapped[str] = mapped_column(String(100), default="Inter", nullable=False)
    theme_name: Mapped[str] = mapped_column(String(50), default="default", nullable=False)

    shop: Mapped["Shop"] = relationship("Shop", back_populates="theme")
