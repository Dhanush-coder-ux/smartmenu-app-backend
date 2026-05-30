"""Shop settings and theme management."""
import uuid
from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_verified_user, get_db
from app.models.user import User
from app.schemas.base import BaseSchema, TimestampSchema, UUIDSchema
from app.services.shop_service import ShopService

router = APIRouter(prefix="/settings", tags=["Settings"])


class ThemeUpdate(BaseSchema):
    primary_color: str | None = Field(None, pattern=r"^#[0-9A-Fa-f]{6}$")
    secondary_color: str | None = Field(None, pattern=r"^#[0-9A-Fa-f]{6}$")
    font_family: str | None = Field(None, max_length=100)
    theme_name: str | None = Field(None, max_length=50)


class ThemeOut(UUIDSchema, TimestampSchema):
    shop_id: uuid.UUID
    primary_color: str
    secondary_color: str
    font_family: str
    theme_name: str


@router.get("/theme", response_model=ThemeOut)
async def get_theme(
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db),
):
    from app.models.shop_theme import ShopTheme
    from fastapi import HTTPException
    from sqlalchemy import select

    shop = await ShopService(db).get_owner_shop(current_user.id)
    result = await db.execute(select(ShopTheme).where(ShopTheme.shop_id == shop.id))
    theme = result.scalar_one_or_none()
    if not theme:
        raise HTTPException(status_code=404, detail="No theme configured yet")
    return ThemeOut.model_validate(theme)


@router.put("/theme", response_model=ThemeOut)
async def upsert_theme(
    data: ThemeUpdate,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db),
):
    from app.models.shop_theme import ShopTheme
    from sqlalchemy import select

    shop = await ShopService(db).get_owner_shop(current_user.id)
    result = await db.execute(select(ShopTheme).where(ShopTheme.shop_id == shop.id))
    theme = result.scalar_one_or_none()
    update_data = data.model_dump(exclude_none=True)

    if theme:
        for k, v in update_data.items():
            setattr(theme, k, v)
    else:
        theme = ShopTheme(shop_id=shop.id, **update_data)
        db.add(theme)

    await db.flush()
    await db.refresh(theme)
    return ThemeOut.model_validate(theme)
