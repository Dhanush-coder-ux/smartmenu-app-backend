import uuid

from sqlalchemy import select

from app.models.shop import Shop
from app.repositories.base import BaseRepository


class ShopRepository(BaseRepository[Shop]):
    model = Shop

    async def get_by_slug(self, slug: str) -> Shop | None:
        result = await self.session.execute(select(Shop).where(Shop.slug == slug))
        return result.scalar_one_or_none()

    async def get_by_owner(self, owner_id: uuid.UUID) -> Shop | None:
        result = await self.session.execute(
            select(Shop).where(Shop.owner_id == owner_id)
        )
        return result.scalar_one_or_none()

    async def slug_exists(self, slug: str) -> bool:
        return await self.get_by_slug(slug) is not None

    async def get_all_active(self, *, offset: int = 0, limit: int = 20):
        return await self.get_all(filters=[Shop.is_active == True], offset=offset, limit=limit)
