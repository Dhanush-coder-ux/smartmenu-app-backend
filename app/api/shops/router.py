import uuid
from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_verified_user, get_db
from app.models.user import User
from app.schemas.shop import ShopCreate, ShopOut, ShopPublicOut, ShopUpdate
from app.services.shop_service import ShopService

router = APIRouter(prefix="/shop", tags=["Shop"])


def _svc(db: AsyncSession = Depends(get_db)) -> ShopService:
    return ShopService(db)


@router.post("", response_model=ShopOut, status_code=201,
             summary="Create a shop (one per user)")
async def create_shop(
    data: ShopCreate,
    current_user: User = Depends(get_current_verified_user),
    svc: ShopService = Depends(_svc),
):
    return await svc.create_shop(current_user, data)


@router.get("/profile", response_model=ShopOut, summary="Get my shop profile")
async def get_my_shop(
    current_user: User = Depends(get_current_verified_user),
    svc: ShopService = Depends(_svc),
):
    return await svc.get_owner_shop(current_user.id)


@router.put("/profile", response_model=ShopOut, summary="Update shop profile")
async def update_shop(
    data: ShopUpdate,
    current_user: User = Depends(get_current_verified_user),
    svc: ShopService = Depends(_svc),
):
    shop = await svc.get_owner_shop(current_user.id)
    return await svc.update_shop(shop, data)


@router.post("/logo", response_model=ShopOut, summary="Upload shop logo")
async def upload_logo(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_verified_user),
    svc: ShopService = Depends(_svc),
):
    shop = await svc.get_owner_shop(current_user.id)
    return await svc.upload_logo(shop, file)


@router.post("/banner", response_model=ShopOut, summary="Upload shop banner")
async def upload_banner(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_verified_user),
    svc: ShopService = Depends(_svc),
):
    shop = await svc.get_owner_shop(current_user.id)
    return await svc.upload_banner(shop, file)


@router.get("/public/{slug}", response_model=ShopPublicOut, summary="Public shop info by slug")
async def get_public_shop(slug: str, svc: ShopService = Depends(_svc)):
    return await svc.get_public_shop(slug)
