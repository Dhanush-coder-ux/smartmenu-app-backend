from enum import StrEnum
from functools import wraps
from typing import Callable

from fastapi import Depends, HTTPException, status

from app.core.dependencies import get_current_active_user
from app.models.user import User, UserRole


class Permission(StrEnum):
    # Shop management
    MANAGE_OWN_SHOP = "manage_own_shop"
    MANAGE_OWN_MENU = "manage_own_menu"
    MANAGE_OWN_CATEGORIES = "manage_own_categories"
    MANAGE_OWN_OFFERS = "manage_own_offers"
    GENERATE_QR = "generate_qr"
    VIEW_OWN_ANALYTICS = "view_own_analytics"
    MANAGE_OWN_SETTINGS = "manage_own_settings"

    # Admin
    MANAGE_ALL_SHOPS = "manage_all_shops"
    SUSPEND_SHOPS = "suspend_shops"
    DELETE_SHOPS = "delete_shops"
    VIEW_GLOBAL_ANALYTICS = "view_global_analytics"
    MANAGE_USERS = "manage_users"


ROLE_PERMISSIONS: dict[UserRole, set[Permission]] = {
    UserRole.SHOP_OWNER: {
        Permission.MANAGE_OWN_SHOP,
        Permission.MANAGE_OWN_MENU,
        Permission.MANAGE_OWN_CATEGORIES,
        Permission.MANAGE_OWN_OFFERS,
        Permission.GENERATE_QR,
        Permission.VIEW_OWN_ANALYTICS,
        Permission.MANAGE_OWN_SETTINGS,
    },
    UserRole.ADMIN: set(Permission),  # all permissions
}


def has_permission(user: User, permission: Permission) -> bool:
    return permission in ROLE_PERMISSIONS.get(user.role, set())


def require_permissions(*permissions: Permission) -> Callable:
    """FastAPI dependency factory that enforces required permissions."""

    async def _check(current_user: User = Depends(get_current_active_user)) -> User:
        for perm in permissions:
            if not has_permission(current_user, perm):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission denied: {perm}",
                )
        return current_user

    return _check


def require_role(*roles: UserRole) -> Callable:
    """FastAPI dependency factory that enforces required roles."""

    async def _check(current_user: User = Depends(get_current_active_user)) -> User:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient role",
            )
        return current_user

    return _check


# Convenience pre-built dependencies
require_shop_owner = require_role(UserRole.SHOP_OWNER, UserRole.ADMIN)
require_admin = require_role(UserRole.ADMIN)
