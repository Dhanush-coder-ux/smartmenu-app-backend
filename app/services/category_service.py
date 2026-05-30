import uuid

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.category import Category
from app.repositories.category_repository import CategoryRepository
from app.schemas.category import CategoryCreate, CategoryUpdate
from app.storage.azure_storage import AzureStorageService


class CategoryService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = CategoryRepository(db)
        self.storage = AzureStorageService()

    async def create(self, shop_id: uuid.UUID, data: CategoryCreate) -> Category:
        return await self.repo.create(shop_id=shop_id, **data.model_dump())

    async def list(
        self,
        shop_id: uuid.UUID,
        *,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ):
        offset = (page - 1) * page_size
        items, total = await self.repo.get_by_shop(
            shop_id, search=search, offset=offset, limit=page_size
        )
        return items, total

    async def get_or_404(self, shop_id: uuid.UUID, category_id: uuid.UUID) -> Category:
        cat = await self.repo.get_shop_category(shop_id, category_id)
        if not cat:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
        return cat

    async def update(
        self, shop_id: uuid.UUID, category_id: uuid.UUID, data: CategoryUpdate
    ) -> Category:
        cat = await self.get_or_404(shop_id, category_id)
        update_data = data.model_dump(exclude_none=True)
        return await self.repo.update(cat, **update_data)

    async def delete(self, shop_id: uuid.UUID, category_id: uuid.UUID) -> None:
        cat = await self.get_or_404(shop_id, category_id)
        if cat.image_url:
            await self.storage.delete_image(cat.image_url)
        await self.repo.delete(cat)

    async def upload_image(
        self, shop_id: uuid.UUID, category_id: uuid.UUID, file: UploadFile
    ) -> Category:
        cat = await self.get_or_404(shop_id, category_id)
        content = await file.read()
        url = await self.storage.upload_image(
            content=content,
            filename=file.filename or "category.jpg",
            folder="categories",
            content_type=file.content_type or "image/jpeg",
        )
        if cat.image_url:
            await self.storage.delete_image(cat.image_url)
        return await self.repo.update(cat, image_url=url)
