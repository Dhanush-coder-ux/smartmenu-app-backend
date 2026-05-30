"""Notification processing tasks."""
from loguru import logger
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.notification_tasks.send_notification")
def send_notification(shop_id: str, title: str, message: str) -> None:
    import asyncio
    from app.db.session import AsyncSessionLocal
    from app.models.notification import Notification
    import uuid

    async def _create():
        async with AsyncSessionLocal() as session:
            n = Notification(
                shop_id=uuid.UUID(shop_id),
                title=title,
                message=message,
            )
            session.add(n)
            await session.commit()

    asyncio.run(_create())
    logger.info(f"Notification sent to shop {shop_id}: {title}")
