"""Admin-only routes."""
import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db
from app.core.permissions import require_admin
from app.models.user import User
from app.repositories.shop_repository import ShopRepository
from app.repositories.user_repository import UserRepository
from app.schemas.shop import ShopOut
from app.schemas.user import UserOut

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/shops", summary="List all shops")
async def list_all_shops(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    repo = ShopRepository(db)
    offset = (page - 1) * page_size
    items, total = await repo.get_all(offset=offset, limit=page_size)
    return {"total": total, "page": page, "page_size": page_size,
            "items": [ShopOut.model_validate(i) for i in items]}


@router.put("/shops/{shop_id}/suspend", response_model=ShopOut,
            summary="Suspend a shop")
async def suspend_shop(
    shop_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    from fastapi import HTTPException
    repo = ShopRepository(db)
    shop = await repo.get_by_id(shop_id)
    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")
    shop = await repo.update(shop, is_active=False)
    return ShopOut.model_validate(shop)


@router.put("/shops/{shop_id}/activate", response_model=ShopOut,
            summary="Activate a suspended shop")
async def activate_shop(
    shop_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    from fastapi import HTTPException
    repo = ShopRepository(db)
    shop = await repo.get_by_id(shop_id)
    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")
    shop = await repo.update(shop, is_active=True)
    return ShopOut.model_validate(shop)


@router.delete("/shops/{shop_id}", status_code=204, summary="Hard delete a shop")
async def delete_shop(
    shop_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    from fastapi import HTTPException
    repo = ShopRepository(db)
    shop = await repo.get_by_id(shop_id)
    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")
    await repo.delete(shop)


@router.get("/users", summary="List all users")
async def list_all_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    repo = UserRepository(db)
    offset = (page - 1) * page_size
    items, total = await repo.get_all(offset=offset, limit=page_size)
    return {"total": total, "page": page, "page_size": page_size,
            "items": [UserOut.model_validate(u) for u in items]}


@router.put("/users/{user_id}/deactivate", response_model=UserOut)
async def deactivate_user(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    from fastapi import HTTPException
    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user = await repo.update(user, is_active=False)
    return UserOut.model_validate(user)
