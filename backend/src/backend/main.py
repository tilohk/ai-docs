from functools import lru_cache
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, HTTPException, Query, UploadFile, status

from backend.config import get_settings
from backend.embeddings import Embedder
from backend.extraction import Chunk, chunk_pages, extract_pages
from backend.search import SearchHit, rank_chunks
from backend.storage import DocumentStorage, StoredDocument

MAX_UPLOAD_BYTES = 10 * 1024 * 1024

app = FastAPI()


@lru_cache
def get_storage() -> DocumentStorage:
    settings = get_settings()
    return DocumentStorage(settings.storage_account_url, settings.storage_container)


@lru_cache
def get_embedder() -> Embedder:
    settings = get_settings()
    return Embedder(
        settings.azure_openai_endpoint, settings.azure_openai_embedding_deployment
    )


StorageDep = Annotated[DocumentStorage, Depends(get_storage)]
EmbedderDep = Annotated[Embedder, Depends(get_embedder)]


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


def load_chunks(doc_id: UUID, storage: DocumentStorage) -> list[Chunk]:
    data = storage.download(str(doc_id))
    if data is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    chunks = chunk_pages(extract_pages(data))
    if not chunks:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "No extractable text (scanned PDF?)"
        )
    return chunks


@app.get("/documents/{doc_id}/chunks")
def get_chunks(doc_id: UUID, storage: StorageDep) -> list[Chunk]:
    return load_chunks(doc_id, storage)


@app.get("/documents/{doc_id}/search")
def search_document(
    doc_id: UUID,
    q: Annotated[str, Query(min_length=1, max_length=500)],
    storage: StorageDep,
    embedder: EmbedderDep,
) -> list[SearchHit]:
    chunks = load_chunks(doc_id, storage)
    query_vector, *chunk_vectors = embedder.embed(
        [q] + [chunk.text for chunk in chunks]
    )
    return rank_chunks(query_vector, chunks, chunk_vectors)
