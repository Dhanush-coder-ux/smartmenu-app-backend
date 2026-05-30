import uuid

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.offer import Offer
from app.repositories.offer_repository import OfferRepository
from app.schemas.offer import OfferCreate, OfferUpdate
from app.storage.azure_storage import AzureStorageService


class OfferService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = OfferRepository(db)
        self.storage = AzureStorageService()

    async def create(self, shop_id: uuid.UUID, data: OfferCreate) -> Offer:
        return await self.repo.create(shop_id=shop_id, **data.model_dump())

    async def list(
        self,
        shop_id: uuid.UUID,
        *,
        active_only: bool = False,
        page: int = 1,
        page_size: int = 20,
    ):
        offset = (page - 1) * page_size
        return await self.repo.get_by_shop(
            shop_id, active_only=active_only, offset=offset, limit=page_size
        )

    async def get_or_404(self, shop_id: uuid.UUID, offer_id: uuid.UUID) -> Offer:
        offer = await self.repo.get_shop_offer(shop_id, offer_id)
        if not offer:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Offer not found")
        return offer

    async def update(
        self, shop_id: uuid.UUID, offer_id: uuid.UUID, data: OfferUpdate
    ) -> Offer:
        offer = await self.get_or_404(shop_id, offer_id)
        return await self.repo.update(offer, **data.model_dump(exclude_none=True))

    async def delete(self, shop_id: uuid.UUID, offer_id: uuid.UUID) -> None:
        offer = await self.get_or_404(shop_id, offer_id)
        if offer.banner_url:
            await self.storage.delete_image(offer.banner_url)
        await self.repo.delete(offer)

    async def upload_banner(
        self, shop_id: uuid.UUID, offer_id: uuid.UUID, file: UploadFile
    ) -> Offer:
        offer = await self.get_or_404(shop_id, offer_id)
        content = await file.read()
        url = await self.storage.upload_image(
            content=content,
            filename=file.filename or "offer.jpg",
            folder="offers",
            content_type=file.content_type or "image/jpeg",
        )
        if offer.banner_url:
            await self.storage.delete_image(offer.banner_url)
        return await self.repo.update(offer, banner_url=url)
