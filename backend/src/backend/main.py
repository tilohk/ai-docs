from functools import lru_cache
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, HTTPException, UploadFile, status

from backend.config import get_settings
from backend.extraction import Chunk, chunk_pages, extract_pages
from backend.storage import DocumentStorage, StoredDocument

MAX_UPLOAD_BYTES = 10 * 1024 * 1024

app = FastAPI()


@lru_cache
def get_storage() -> DocumentStorage:
    settings = get_settings()
    return DocumentStorage(settings.storage_account_url, settings.storage_container)


StorageDep = Annotated[DocumentStorage, Depends(get_storage)]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/documents", status_code=status.HTTP_201_CREATED)
def upload_document(file: UploadFile, storage: StorageDep) -> StoredDocument:
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "File larger than 10 MB")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only PDF files are accepted"
        )
    return storage.upload(str(uuid4()), file.filename or "document.pdf", data)


@app.get("/documents")
def list_documents(storage: StorageDep) -> list[StoredDocument]:
    return storage.list_documents()


@app.get("/documents/{doc_id}/chunks")
def get_chunks(doc_id: UUID, storage: StorageDep) -> list[Chunk]:
    data = storage.download(str(doc_id))
    if data is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    chunks = chunk_pages(extract_pages(data))
    if not chunks:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "No extractable text (scanned PDF?)"
        )
    return chunks
