import uuid

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.menu_item import MenuItem
from app.repositories.menu_item_repository import MenuItemRepository
from app.schemas.menu_item import MenuItemCreate, MenuItemUpdate
from app.storage.azure_storage import AzureStorageService


class MenuItemService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = MenuItemRepository(db)
        self.storage = AzureStorageService()

    async def create(self, shop_id: uuid.UUID, data: MenuItemCreate) -> MenuItem:
        return await self.repo.create(shop_id=shop_id, **data.model_dump())

    async def list(
        self,
        shop_id: uuid.UUID,
        *,
        category_id: uuid.UUID | None = None,
        is_veg: bool | None = None,
        is_featured: bool | None = None,
        is_available: bool | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ):
        offset = (page - 1) * page_size
        return await self.repo.get_by_shop(
            shop_id,
            category_id=category_id,
            is_veg=is_veg,
            is_featured=is_featured,
            is_available=is_available,
            search=search,
            offset=offset,
            limit=page_size,
        )

    async def get_or_404(self, shop_id: uuid.UUID, item_id: uuid.UUID) -> MenuItem:
        item = await self.repo.get_shop_item(shop_id, item_id)
        if not item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")
        return item

    async def update(
        self, shop_id: uuid.UUID, item_id: uuid.UUID, data: MenuItemUpdate
    ) -> MenuItem:
        item = await self.get_or_404(shop_id, item_id)
        update_data = data.model_dump(exclude_none=True)

        # Recompute discount
        price = update_data.get("price", item.price)
        offer_price = update_data.get("offer_price", item.offer_price)
        if offer_price and price:
            update_data["discount_percentage"] = round((1 - offer_price / price) * 100, 2)

        return await self.repo.update(item, **update_data)

    async def delete(self, shop_id: uuid.UUID, item_id: uuid.UUID) -> None:
        item = await self.get_or_404(shop_id, item_id)
        if item.image_url:
            await self.storage.delete_image(item.image_url)
        await self.repo.delete(item)

    async def upload_image(
        self, shop_id: uuid.UUID, item_id: uuid.UUID, file: UploadFile
    ) -> MenuItem:
        item = await self.get_or_404(shop_id, item_id)
        content = await file.read()
        url = await self.storage.upload_image(
            content=content,
            filename=file.filename or "item.jpg",
            folder="menu-items",
            content_type=file.content_type or "image/jpeg",
        )
        if item.image_url:
            await self.storage.delete_image(item.image_url)
        return await self.repo.update(item, image_url=url)
