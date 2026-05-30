import uuid
from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_verified_user, get_db
from app.models.user import User
from app.schemas.menu_item import MenuItemCreate, MenuItemOut, MenuItemUpdate
from app.services.menu_item_service import MenuItemService
from app.services.shop_service import ShopService

router = APIRouter(prefix="/menu-items", tags=["Menu Items"])


def _svc(db: AsyncSession = Depends(get_db)) -> MenuItemService:
    return MenuItemService(db)


async def _get_shop_id(
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db),
) -> uuid.UUID:
    shop = await ShopService(db).get_owner_shop(current_user.id)
    return shop.id


@router.post("", response_model=MenuItemOut, status_code=201)
async def create_item(
    data: MenuItemCreate,
    shop_id: uuid.UUID = Depends(_get_shop_id),
    svc: MenuItemService = Depends(_svc),
):
    return await svc.create(shop_id, data)


@router.get("", summary="List menu items with filters")
async def list_items(
    category_id: uuid.UUID | None = Query(None),
    is_veg: bool | None = Query(None),
    is_featured: bool | None = Query(None),
    is_available: bool | None = Query(None),
    search: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    shop_id: uuid.UUID = Depends(_get_shop_id),
    svc: MenuItemService = Depends(_svc),
):
    items, total = await svc.list(
        shop_id,
        category_id=category_id,
        is_veg=is_veg,
        is_featured=is_featured,
        is_available=is_available,
        search=search,
        page=page,
        page_size=page_size,
    )
    return {"total": total, "page": page, "page_size": page_size,
            "items": [MenuItemOut.model_validate(i) for i in items]}


@router.get("/{item_id}", response_model=MenuItemOut)
async def get_item(
    item_id: uuid.UUID,
    shop_id: uuid.UUID = Depends(_get_shop_id),
    svc: MenuItemService = Depends(_svc),
):
    return await svc.get_or_404(shop_id, item_id)


@router.put("/{item_id}", response_model=MenuItemOut)
async def update_item(
    item_id: uuid.UUID,
    data: MenuItemUpdate,
    shop_id: uuid.UUID = Depends(_get_shop_id),
    svc: MenuItemService = Depends(_svc),
):
    return await svc.update(shop_id, item_id, data)


@router.delete("/{item_id}", status_code=204)
async def delete_item(
    item_id: uuid.UUID,
    shop_id: uuid.UUID = Depends(_get_shop_id),
    svc: MenuItemService = Depends(_svc),
):
    await svc.delete(shop_id, item_id)


@router.post("/{item_id}/image", response_model=MenuItemOut)
async def upload_item_image(
    item_id: uuid.UUID,
    file: UploadFile = File(...),
    shop_id: uuid.UUID = Depends(_get_shop_id),
    svc: MenuItemService = Depends(_svc),
):
    return await svc.upload_image(shop_id, item_id, file)
