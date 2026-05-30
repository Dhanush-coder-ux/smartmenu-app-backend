from __future__ import annotations

import uuid
from urllib.parse import urlparse

from loguru import logger

from app.core.config import settings

# Optional import — fails gracefully in test environments
try:
    from azure.storage.blob.aio import BlobServiceClient
    from azure.core.exceptions import ResourceNotFoundError
    _AZURE_AVAILABLE = True
except ImportError:
    _AZURE_AVAILABLE = False


class AzureStorageService:
    """Reusable async Azure Blob Storage service."""

    def __init__(self) -> None:
        self._client: "BlobServiceClient | None" = None

    def _get_client(self):
        if not _AZURE_AVAILABLE:
            raise RuntimeError("azure-storage-blob is not installed")
        if self._client is None:
            self._client = BlobServiceClient.from_connection_string(
                settings.AZURE_STORAGE_CONNECTION_STRING
            )
        return self._client

    def _blob_name(self, folder: str, filename: str) -> str:
        ext = filename.rsplit(".", 1)[-1] if "." in filename else "jpg"
        unique = uuid.uuid4().hex
        return f"{folder}/{unique}.{ext}"

    async def upload_image(
        self,
        *,
        content: bytes,
        filename: str,
        folder: str,
        content_type: str = "image/jpeg",
    ) -> str:
        """Upload bytes to Azure Blob Storage. Returns public URL."""
        client = self._get_client()
        blob_name = self._blob_name(folder, filename)
        async with client:
            container_client = client.get_container_client(settings.AZURE_CONTAINER_NAME)
            blob_client = container_client.get_blob_client(blob_name)
            await blob_client.upload_blob(
                content,
                overwrite=True,
                content_settings={"content_type": content_type},
            )

        if settings.AZURE_CDN_URL:
            return f"{settings.AZURE_CDN_URL}/{settings.AZURE_CONTAINER_NAME}/{blob_name}"
        return f"https://{settings.AZURE_STORAGE_ACCOUNT_NAME}.blob.core.windows.net/{settings.AZURE_CONTAINER_NAME}/{blob_name}"

    async def delete_image(self, url: str) -> None:
        """Delete blob by URL (best-effort)."""
        try:
            parsed = urlparse(url)
            # Extract blob name from path: /<container>/<blob_name>
            parts = parsed.path.lstrip("/").split("/", 1)
            if len(parts) < 2:
                return
            blob_name = parts[1]

            client = self._get_client()
            async with client:
                blob_client = client.get_blob_client(
                    container=settings.AZURE_CONTAINER_NAME, blob=blob_name
                )
                await blob_client.delete_blob()
        except Exception as exc:
            logger.warning(f"Failed to delete blob {url}: {exc}")

    async def generate_signed_url(self, blob_name: str, expiry_hours: int = 1) -> str:
        """Generate a short-lived SAS URL for private blobs."""
        from datetime import UTC, datetime, timedelta
        from azure.storage.blob import generate_blob_sas, BlobSasPermissions

        expiry = datetime.now(UTC) + timedelta(hours=expiry_hours)
        sas = generate_blob_sas(
            account_name=settings.AZURE_STORAGE_ACCOUNT_NAME,
            container_name=settings.AZURE_CONTAINER_NAME,
            blob_name=blob_name,
            account_key=settings.AZURE_STORAGE_ACCOUNT_KEY,
            permission=BlobSasPermissions(read=True),
            expiry=expiry,
        )
        return f"https://{settings.AZURE_STORAGE_ACCOUNT_NAME}.blob.core.windows.net/{settings.AZURE_CONTAINER_NAME}/{blob_name}?{sas}"
