import uuid

from sqlalchemy import select

from app.models.qr_code import QRCode
from app.repositories.base import BaseRepository


class QRCodeRepository(BaseRepository[QRCode]):
    model = QRCode

    async def get_by_shop(self, shop_id: uuid.UUID) -> QRCode | None:
        result = await self.session.execute(
            select(QRCode).where(QRCode.shop_id == shop_id)
        )
        return result.scalar_one_or_none()

    async def increment_scans(self, shop_id: uuid.UUID) -> None:
        qr = await self.get_by_shop(shop_id)
        if qr:
            qr.total_scans += 1
            await self.session.flush()
