import uuid
from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_verified_user, get_db
from app.models.user import User
from app.schemas.base import PaginatedResponse
from app.schemas.category import CategoryCreate, CategoryOut, CategoryUpdate
from app.services.category_service import CategoryService
from app.services.shop_service import ShopService

router = APIRouter(prefix="/categories", tags=["Categories"])


def _svc(db: AsyncSession = Depends(get_db)) -> CategoryService:
    return CategoryService(db)


async def _get_shop_id(
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db),
) -> uuid.UUID:
    shop = await ShopService(db).get_owner_shop(current_user.id)
    return shop.id


@router.post("", response_model=CategoryOut, status_code=201)
async def create_category(
    data: CategoryCreate,
    shop_id: uuid.UUID = Depends(_get_shop_id),
    svc: CategoryService = Depends(_svc),
):
    return await svc.create(shop_id, data)


@router.get("", summary="List categories with pagination")
async def list_categories(
    search: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    shop_id: uuid.UUID = Depends(_get_shop_id),
    svc: CategoryService = Depends(_svc),
):
    items, total = await svc.list(shop_id, search=search, page=page, page_size=page_size)
    return {"total": total, "page": page, "page_size": page_size, "items": [CategoryOut.model_validate(i) for i in items]}


@router.get("/{category_id}", response_model=CategoryOut)
async def get_category(
    category_id: uuid.UUID,
    shop_id: uuid.UUID = Depends(_get_shop_id),
    svc: CategoryService = Depends(_svc),
):
    return await svc.get_or_404(shop_id, category_id)


@router.put("/{category_id}", response_model=CategoryOut)
async def update_category(
    category_id: uuid.UUID,
    data: CategoryUpdate,
    shop_id: uuid.UUID = Depends(_get_shop_id),
    svc: CategoryService = Depends(_svc),
):
    return await svc.update(shop_id, category_id, data)


@router.delete("/{category_id}", status_code=204)
async def delete_category(
    category_id: uuid.UUID,
    shop_id: uuid.UUID = Depends(_get_shop_id),
    svc: CategoryService = Depends(_svc),
):
    await svc.delete(shop_id, category_id)


@router.post("/{category_id}/image", response_model=CategoryOut)
async def upload_category_image(
    category_id: uuid.UUID,
    file: UploadFile = File(...),
    shop_id: uuid.UUID = Depends(_get_shop_id),
    svc: CategoryService = Depends(_svc),
):
    return await svc.upload_image(shop_id, category_id, file)
