from datetime import datetime, timezone
from urllib.parse import quote, unquote

from azure.core.exceptions import ResourceNotFoundError
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient, ContentSettings
from pydantic import BaseModel


class StoredDocument(BaseModel):
    id: str
    filename: str
    size: int
    uploaded_at: datetime


class DocumentStorage:
    def __init__(self, account_url: str, container: str) -> None:
        service = BlobServiceClient(account_url, credential=DefaultAzureCredential())
        self._container = service.get_container_client(container)

    def upload(self, doc_id: str, filename: str, data: bytes) -> StoredDocument:
        self._container.upload_blob(
            name=f"{doc_id}.pdf",
            data=data,
            metadata={"filename": quote(filename)},
            content_settings=ContentSettings(content_type="application/pdf"),
        )
        return StoredDocument(
            id=doc_id,
            filename=filename,
            size=len(data),
            uploaded_at=datetime.now(timezone.utc),
        )

    def list_documents(self) -> list[StoredDocument]:
        return [
            StoredDocument(
                id=blob.name.removesuffix(".pdf"),
                filename=unquote(blob.metadata.get("filename", blob.name)),
                size=blob.size,
                uploaded_at=blob.last_modified,
            )
            for blob in self._container.list_blobs(include=["metadata"])
        ]

    def download(self, doc_id: str) -> bytes | None:
        try:
            return self._container.download_blob(f"{doc_id}.pdf").readall()
        except ResourceNotFoundError:
            return None
