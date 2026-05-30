import uuid
from typing import Sequence

from sqlalchemy import select

from app.models.category import Category
from app.repositories.base import BaseRepository


class CategoryRepository(BaseRepository[Category]):
    model = Category

    async def get_by_shop(
        self,
        shop_id: uuid.UUID,
        *,
        search: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[Sequence[Category], int]:
        filters = [Category.shop_id == shop_id]
        if search:
            filters.append(Category.name.ilike(f"%{search}%"))
        return await self.get_all(
            filters=filters,
            order_by=Category.display_order,
            offset=offset,
            limit=limit,
        )

    async def get_shop_category(
        self, shop_id: uuid.UUID, category_id: uuid.UUID
    ) -> Category | None:
        result = await self.session.execute(
            select(Category).where(
                Category.id == category_id,
                Category.shop_id == shop_id,
            )
        )
        return result.scalar_one_or_none()
