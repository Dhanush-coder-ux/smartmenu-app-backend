import uuid
from typing import Sequence

from sqlalchemy import select

from app.models.menu_item import MenuItem
from app.repositories.base import BaseRepository


class MenuItemRepository(BaseRepository[MenuItem]):
    model = MenuItem

    async def get_by_shop(
        self,
        shop_id: uuid.UUID,
        *,
        category_id: uuid.UUID | None = None,
        is_veg: bool | None = None,
        is_featured: bool | None = None,
        is_available: bool | None = None,
        search: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[Sequence[MenuItem], int]:
        filters = [MenuItem.shop_id == shop_id]

        if category_id is not None:
            filters.append(MenuItem.category_id == category_id)
        if is_veg is not None:
            filters.append(MenuItem.is_veg == is_veg)
        if is_featured is not None:
            filters.append(MenuItem.is_featured == is_featured)
        if is_available is not None:
            filters.append(MenuItem.is_available == is_available)
        if search:
            filters.append(MenuItem.name.ilike(f"%{search}%"))

        return await self.get_all(
            filters=filters,
            order_by=MenuItem.display_order,
            offset=offset,
            limit=limit,
        )

    async def get_shop_item(
        self, shop_id: uuid.UUID, item_id: uuid.UUID
    ) -> MenuItem | None:
        result = await self.session.execute(
            select(MenuItem).where(
                MenuItem.id == item_id,
                MenuItem.shop_id == shop_id,
            )
        )
        return result.scalar_one_or_none()
