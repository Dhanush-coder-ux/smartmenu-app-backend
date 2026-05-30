"""
SQLAlchemy ORM models — import ALL models here so Alembic can auto-detect them.
"""

from app.models.analytics import Analytics
from app.models.audit_log import AuditLog
from app.models.category import Category
from app.models.menu_item import MenuItem
from app.models.notification import Notification
from app.models.offer import Offer
from app.models.qr_code import QRCode
from app.models.shop import Shop
from app.models.shop_theme import ShopTheme
from app.models.subscription import Subscription
from app.models.user import User

__all__ = [
    "User",
    "Shop",
    "Category",
    "MenuItem",
    "Offer",
    "QRCode",
    "Analytics",
    "ShopTheme",
    "Subscription",
    "Notification",
    "AuditLog",
]
