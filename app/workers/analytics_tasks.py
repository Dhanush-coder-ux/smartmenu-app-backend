"""Analytics Celery tasks."""
from loguru import logger
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.analytics_tasks.aggregate_daily_analytics")
def aggregate_daily_analytics() -> None:
    """Runs hourly: aggregate raw analytics to summary tables (placeholder)."""
    logger.info("Aggregating daily analytics...")
    # TODO: Implement aggregation logic with async DB session via sync wrapper


@celery_app.task(name="app.workers.analytics_tasks.track_scan")
def track_scan(shop_id: str, visitor_ip: str, device_type: str, browser: str) -> None:
    """Record a QR scan asynchronously."""
    import asyncio
    from app.db.session import AsyncSessionLocal
    from app.models.analytics import Analytics

    async def _insert():
        async with AsyncSessionLocal() as session:
            entry = Analytics(
                shop_id=shop_id,
                visitor_ip=visitor_ip,
                device_type=device_type,
                browser=browser,
            )
            session.add(entry)
            await session.commit()

    asyncio.run(_insert())
