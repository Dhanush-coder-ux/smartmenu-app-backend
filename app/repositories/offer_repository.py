"""Offer repository."""
import uuid
from datetime import date
from typing import Sequence

from sqlalchemy import select

from app.models.offer import Offer
from app.repositories.base import BaseRepository


class OfferRepository(BaseRepository[Offer]):
    model = Offer

    async def get_by_shop(
        self,
        shop_id: uuid.UUID,
        *,
        active_only: bool = False,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[Sequence[Offer], int]:
        filters = [Offer.shop_id == shop_id]
        if active_only:
            today = date.today()
            filters += [
                Offer.is_active == True,
                Offer.start_date <= today,
                Offer.end_date >= today,
            ]
        return await self.get_all(filters=filters, offset=offset, limit=limit)

    async def get_shop_offer(
        self, shop_id: uuid.UUID, offer_id: uuid.UUID
    ) -> Offer | None:
        result = await self.session.execute(
            select(Offer).where(Offer.id == offer_id, Offer.shop_id == shop_id)
        )
        return result.scalar_one_or_none()
