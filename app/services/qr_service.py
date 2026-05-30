from __future__ import annotations

import io
import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.qr_code import QRCode
from app.repositories.qr_code_repository import QRCodeRepository
from app.repositories.shop_repository import ShopRepository
from app.storage.azure_storage import AzureStorageService


class QRService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.qr_repo = QRCodeRepository(db)
        self.shop_repo = ShopRepository(db)
        self.storage = AzureStorageService()

    def _generate_qr_bytes(self, url: str) -> bytes:
        """Generate QR PNG bytes using qrcode + Pillow."""
        import qrcode
        from qrcode.image.styledpil import StyledPilImage
        from qrcode.image.styles.moduledrawers import RoundedModuleDrawer

        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=10,
            border=4,
        )
        qr.add_data(url)
        qr.make(fit=True)
        img = qr.make_image(
            image_factory=StyledPilImage,
            module_drawer=RoundedModuleDrawer(),
        )
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()

    async def generate(self, shop_id: uuid.UUID) -> QRCode:
        shop = await self.shop_repo.get_by_id(shop_id)
        if not shop:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shop not found")

        menu_url = f"{settings.MENU_BASE_URL}/menu/{shop.slug}"
        png_bytes = self._generate_qr_bytes(menu_url)

        # Upload to Azure
        qr_url = await self.storage.upload_image(
            content=png_bytes,
            filename=f"{shop.slug}_qr.png",
            folder="qr",
            content_type="image/png",
        )

        # Upsert QR record
        existing = await self.qr_repo.get_by_shop(shop_id)
        if existing:
            if existing.qr_image_url:
                await self.storage.delete_image(existing.qr_image_url)
            qr = await self.qr_repo.update(existing, qr_image_url=qr_url, menu_url=menu_url)
        else:
            qr = await self.qr_repo.create(
                shop_id=shop_id, qr_image_url=qr_url, menu_url=menu_url
            )
        return qr

    async def get_by_shop(self, shop_id: uuid.UUID) -> QRCode:
        qr = await self.qr_repo.get_by_shop(shop_id)
        if not qr:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="QR not generated yet")
        return qr
