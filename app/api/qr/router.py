import uuid
from fastapi import APIRouter, Depends
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_verified_user, get_db
from app.models.user import User
from app.schemas.analytics import QRCodeOut
from app.services.qr_service import QRService
from app.services.shop_service import ShopService

router = APIRouter(prefix="/qr", tags=["QR Code"])


def _svc(db: AsyncSession = Depends(get_db)) -> QRService:
    return QRService(db)


async def _get_shop_id(
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db),
) -> uuid.UUID:
    shop = await ShopService(db).get_owner_shop(current_user.id)
    return shop.id


@router.post("/generate", response_model=QRCodeOut, status_code=201,
             summary="Generate or regenerate QR code for shop")
async def generate_qr(
    shop_id: uuid.UUID = Depends(_get_shop_id),
    svc: QRService = Depends(_svc),
):
    return await svc.generate(shop_id)


@router.get("", response_model=QRCodeOut, summary="Get current QR code info")
async def get_qr(
    shop_id: uuid.UUID = Depends(_get_shop_id),
    svc: QRService = Depends(_svc),
):
    return await svc.get_by_shop(shop_id)


@router.get("/download", summary="Redirect to QR image download URL")
async def download_qr(
    shop_id: uuid.UUID = Depends(_get_shop_id),
    svc: QRService = Depends(_svc),
):
    qr = await svc.get_by_shop(shop_id)
    if not qr.qr_image_url:
        from fastapi import HTTPException, status
        raise HTTPException(status_code=404, detail="QR image not available")
    return RedirectResponse(url=qr.qr_image_url)
