"""QR generation Celery task."""
from loguru import logger
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.qr_tasks.regenerate_qr")
def regenerate_qr(shop_id: str) -> None:
    import asyncio
    from app.db.session import AsyncSessionLocal
    from app.services.qr_service import QRService
    import uuid

    async def _regen():
        async with AsyncSessionLocal() as session:
            svc = QRService(session)
            await svc.generate(uuid.UUID(shop_id))
            await session.commit()

    asyncio.run(_regen())
    logger.info(f"Regenerated QR for shop {shop_id}")
