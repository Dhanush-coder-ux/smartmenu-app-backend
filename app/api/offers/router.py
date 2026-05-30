import uuid
from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_verified_user, get_db
from app.models.user import User
from app.schemas.offer import OfferCreate, OfferOut, OfferUpdate
from app.services.offer_service import OfferService
from app.services.shop_service import ShopService

router = APIRouter(prefix="/offers", tags=["Offers"])


def _svc(db: AsyncSession = Depends(get_db)) -> OfferService:
    return OfferService(db)


async def _get_shop_id(
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db),
) -> uuid.UUID:
    shop = await ShopService(db).get_owner_shop(current_user.id)
    return shop.id


@router.post("", response_model=OfferOut, status_code=201)
async def create_offer(
    data: OfferCreate,
    shop_id: uuid.UUID = Depends(_get_shop_id),
    svc: OfferService = Depends(_svc),
):
    return await svc.create(shop_id, data)


@router.get("", summary="List offers")
async def list_offers(
    active_only: bool = Query(False),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    shop_id: uuid.UUID = Depends(_get_shop_id),
    svc: OfferService = Depends(_svc),
):
    items, total = await svc.list(shop_id, active_only=active_only, page=page, page_size=page_size)
    return {"total": total, "page": page, "page_size": page_size,
            "items": [OfferOut.model_validate(i) for i in items]}


@router.put("/{offer_id}", response_model=OfferOut)
async def update_offer(
    offer_id: uuid.UUID,
    data: OfferUpdate,
    shop_id: uuid.UUID = Depends(_get_shop_id),
    svc: OfferService = Depends(_svc),
):
    return await svc.update(shop_id, offer_id, data)


@router.delete("/{offer_id}", status_code=204)
async def delete_offer(
    offer_id: uuid.UUID,
    shop_id: uuid.UUID = Depends(_get_shop_id),
    svc: OfferService = Depends(_svc),
):
    await svc.delete(shop_id, offer_id)


@router.post("/{offer_id}/banner", response_model=OfferOut)
async def upload_offer_banner(
    offer_id: uuid.UUID,
    file: UploadFile = File(...),
    shop_id: uuid.UUID = Depends(_get_shop_id),
    svc: OfferService = Depends(_svc),
):
    return await svc.upload_banner(shop_id, offer_id, file)
