"""Image cleanup tasks."""
from loguru import logger
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.image_tasks.delete_orphaned_image")
def delete_orphaned_image(url: str) -> None:
    """Delete an image from Azure Blob Storage (deferred)."""
    import asyncio
    from app.storage.azure_storage import AzureStorageService

    async def _delete():
        svc = AzureStorageService()
        await svc.delete_image(url)

    asyncio.run(_delete())
    logger.info(f"Deleted orphaned image: {url}")
