import uuid

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.shop import Shop
from app.models.user import User
from app.repositories.shop_repository import ShopRepository
from app.schemas.shop import ShopCreate, ShopUpdate
from app.storage.azure_storage import AzureStorageService


class ShopService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = ShopRepository(db)
        self.storage = AzureStorageService()

    async def create_shop(self, owner: User, data: ShopCreate) -> Shop:
        # One shop per owner
        existing = await self.repo.get_by_owner(owner.id)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You already have a shop",
            )
        if await self.repo.slug_exists(data.slug):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Slug already taken",
            )
        return await self.repo.create(owner_id=owner.id, **data.model_dump())

    async def get_owner_shop(self, owner_id: uuid.UUID) -> Shop:
        shop = await self.repo.get_by_owner(owner_id)
        if not shop:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Shop not found",
            )
        return shop

    async def update_shop(self, shop: Shop, data: ShopUpdate) -> Shop:
        update_data = data.model_dump(exclude_none=True)
        return await self.repo.update(shop, **update_data)

    async def upload_logo(self, shop: Shop, file: UploadFile) -> Shop:
        content = await file.read()
        url = await self.storage.upload_image(
            content=content,
            filename=file.filename or "logo.jpg",
            folder="logos",
            content_type=file.content_type or "image/jpeg",
        )
        if shop.logo_url:
            await self.storage.delete_image(shop.logo_url)
        return await self.repo.update(shop, logo_url=url)

    async def upload_banner(self, shop: Shop, file: UploadFile) -> Shop:
        content = await file.read()
        url = await self.storage.upload_image(
            content=content,
            filename=file.filename or "banner.jpg",
            folder="banners",
            content_type=file.content_type or "image/jpeg",
        )
        if shop.banner_url:
            await self.storage.delete_image(shop.banner_url)
        return await self.repo.update(shop, banner_url=url)

    async def get_public_shop(self, slug: str) -> Shop:
        shop = await self.repo.get_by_slug(slug)
        if not shop or not shop.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Shop not found",
            )
        return shop
