import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text, Time
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.category import Category
    from app.models.menu_item import MenuItem
    from app.models.offer import Offer
    from app.models.qr_code import QRCode
    from app.models.analytics import Analytics
    from app.models.shop_theme import ShopTheme
    from app.models.subscription import Subscription
    from app.models.notification import Notification


class Shop(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "shops"

    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    shop_name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    logo_url: Mapped[str | None] = mapped_column(String(512))
    banner_url: Mapped[str | None] = mapped_column(String(512))
    address: Mapped[str | None] = mapped_column(Text)
    phone: Mapped[str | None] = mapped_column(String(20))
    whatsapp: Mapped[str | None] = mapped_column(String(20))
    opening_time: Mapped[str | None] = mapped_column(String(10))
    closing_time: Mapped[str | None] = mapped_column(String(10))
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)

    # Relationships
    owner: Mapped["User"] = relationship("User", back_populates="shops")
    categories: Mapped[list["Category"]] = relationship("Category", back_populates="shop", cascade="all, delete-orphan")
    menu_items: Mapped[list["MenuItem"]] = relationship("MenuItem", back_populates="shop", cascade="all, delete-orphan")
    offers: Mapped[list["Offer"]] = relationship("Offer", back_populates="shop", cascade="all, delete-orphan")
    qr_codes: Mapped[list["QRCode"]] = relationship("QRCode", back_populates="shop", cascade="all, delete-orphan")
    analytics: Mapped[list["Analytics"]] = relationship("Analytics", back_populates="shop", cascade="all, delete-orphan")
    theme: Mapped["ShopTheme | None"] = relationship("ShopTheme", back_populates="shop", uselist=False, cascade="all, delete-orphan")
    subscription: Mapped["Subscription | None"] = relationship("Subscription", back_populates="shop", uselist=False, cascade="all, delete-orphan")
    notifications: Mapped[list["Notification"]] = relationship("Notification", back_populates="shop", cascade="all, delete-orphan")
