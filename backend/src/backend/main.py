from functools import lru_cache
from pathlib import Path
from typing import Annotated
from uuid import UUID, uuid4

from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient
from fastapi import Depends, FastAPI, HTTPException, Query, Request, UploadFile, status
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.audit import AuditEvent, AuditLog, mask_client
from backend.config import get_settings
from backend.embeddings import Embedder, create_openai_client
from backend.extraction import Chunk, InvalidPdfError, chunk_pages, extract_pages
from backend.rag import Answer, AnswerGenerator, answer_question
from backend.ratelimit import RateLimiter
from backend.search_index import ChunkIndex, SearchResult
from backend.storage import DocumentStorage, StoredDocument

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
STATIC_DIR = Path(__file__).parent / "static"
DAY_SECONDS = 24 * 3600
ALL_CLIENTS = "*"

app = FastAPI(title="ai_docs", description="KI-Assistent für Finanzdokumente")


@lru_cache
def get_upload_limiter() -> RateLimiter:
    return RateLimiter(get_settings().uploads_per_hour, window_seconds=3600)


@lru_cache
def get_chat_limiter() -> RateLimiter:
    return RateLimiter(get_settings().chat_requests_per_10_minutes, window_seconds=600)


@lru_cache
def get_daily_upload_limiter() -> RateLimiter:
    return RateLimiter(get_settings().uploads_per_day, window_seconds=DAY_SECONDS)


@lru_cache
def get_daily_chat_limiter() -> RateLimiter:
    return RateLimiter(get_settings().chat_requests_per_day, window_seconds=DAY_SECONDS)


@lru_cache
def get_credential() -> DefaultAzureCredential:
    return DefaultAzureCredential()


@lru_cache
def get_blob_service() -> BlobServiceClient:
    return BlobServiceClient(
        get_settings().storage_account_url, credential=get_credential()
    )


@lru_cache
def get_storage() -> DocumentStorage:
    container = get_blob_service().get_container_client(
        get_settings().storage_container
    )
    return DocumentStorage(container)


@lru_cache
def get_audit_log() -> AuditLog:
    return AuditLog(
        get_blob_service().get_container_client(get_settings().audit_container)
    )


@lru_cache
def get_openai_client():
    return create_openai_client(get_settings().azure_openai_endpoint)


@lru_cache
def get_embedder() -> Embedder:
    return Embedder(
        get_openai_client(), get_settings().azure_openai_embedding_deployment
    )


@lru_cache
def get_generator() -> AnswerGenerator:
    return AnswerGenerator(
        get_openai_client(), get_settings().azure_openai_chat_deployment
    )


@lru_cache
def get_index() -> ChunkIndex:
    settings = get_settings()
    index = ChunkIndex(
        settings.search_endpoint, settings.search_index_name, get_credential()
    )
    index.ensure_index()
    return index


StorageDep = Annotated[DocumentStorage, Depends(get_storage)]
EmbedderDep = Annotated[Embedder, Depends(get_embedder)]
GeneratorDep = Annotated[AnswerGenerator, Depends(get_generator)]
IndexDep = Annotated[ChunkIndex, Depends(get_index)]
AuditDep = Annotated[AuditLog, Depends(get_audit_log)]
UploadLimiterDep = Annotated[RateLimiter, Depends(get_upload_limiter)]
ChatLimiterDep = Annotated[RateLimiter, Depends(get_chat_limiter)]
DailyUploadLimiterDep = Annotated[RateLimiter, Depends(get_daily_upload_limiter)]
DailyChatLimiterDep = Annotated[RateLimiter, Depends(get_daily_chat_limiter)]


def client_id(request: Request) -> str:
    """The caller's IP as the Container Apps ingress saw it.

    The ingress appends the address it received the request from to
    X-Forwarded-For. Earlier entries come from the caller and can be forged,
    so only the last one is trusted.
    """
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"


def enforce_limits(
    client: str, per_client: RateLimiter, daily: RateLimiter, message: str
) -> None:
    """Per-client limit first, then a cap across all clients that bounds daily cost."""
    if not per_client.allow(client) or not daily.allow(ALL_CLIENTS):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, message)


def chunks_from_pdf(data: bytes) -> list[Chunk]:
    try:
        chunks = chunk_pages(extract_pages(data))
    except InvalidPdfError as error:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "File is not a readable PDF"
        ) from error
    if not chunks:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "No extractable text (scanned PDF?)"
        )
    return chunks


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/documents", status_code=status.HTTP_201_CREATED)
def upload_document(
    request: Request,
    file: UploadFile,
    storage: StorageDep,
    embedder: EmbedderDep,
    index: IndexDep,
    audit: AuditDep,
    limiter: UploadLimiterDep,
    daily_limiter: DailyUploadLimiterDep,
) -> StoredDocument:
    client = client_id(request)
    enforce_limits(client, limiter, daily_limiter, "Too many uploads")
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "File larger than 10 MB")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only PDF files are accepted"
        )
    chunks = chunks_from_pdf(data)

    filename = file.filename or "document.pdf"
    document = storage.upload(str(uuid4()), filename, data)
    vectors = embedder.embed([chunk.text for chunk in chunks])
    index.add_chunks(document.id, filename, chunks, vectors)
    audit.record(
        "document.uploaded",
        client,
        document_id=document.id,
        filename=filename,
        size=document.size,
        chunks=len(chunks),
    )
    return document


@app.get("/documents")
def list_documents(storage: StorageDep) -> list[StoredDocument]:
    return sorted(storage.list_documents(), key=lambda d: d.uploaded_at, reverse=True)


def load_chunks(doc_id: UUID, storage: DocumentStorage) -> list[Chunk]:
    data = storage.download(str(doc_id))
    if data is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    return chunks_from_pdf(data)


@app.get("/documents/{doc_id}/chunks")
def get_chunks(doc_id: UUID, storage: StorageDep) -> list[Chunk]:
    return load_chunks(doc_id, storage)


@app.post("/documents/{doc_id}/reindex")
def reindex_document(
    request: Request,
    doc_id: UUID,
    storage: StorageDep,
    embedder: EmbedderDep,
    index: IndexDep,
    audit: AuditDep,
) -> dict[str, int]:
    chunks = load_chunks(doc_id, storage)
    filename = next(
        (d.filename for d in storage.list_documents() if d.id == str(doc_id)),
        f"{doc_id}.pdf",
    )
    index.add_chunks(
        str(doc_id), filename, chunks, embedder.embed([c.text for c in chunks])
    )
    audit.record("document.reindexed", client_id(request), document_id=str(doc_id))
    return {"chunks": len(chunks)}


@app.get("/search")
def search(
    q: Annotated[str, Query(min_length=1, max_length=500)],
    embedder: EmbedderDep,
    index: IndexDep,
    document_id: UUID | None = None,
) -> list[SearchResult]:
    vector = embedder.embed([q])[0]
    return index.search(
        q, vector, document_id=str(document_id) if document_id else None
    )


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    document_id: UUID | None = None


@app.post("/chat")
def chat(
    request: Request,
    body: ChatRequest,
    embedder: EmbedderDep,
    index: IndexDep,
    generator: GeneratorDep,
    audit: AuditDep,
    limiter: ChatLimiterDep,
    daily_limiter: DailyChatLimiterDep,
) -> Answer:
    client = client_id(request)
    enforce_limits(client, limiter, daily_limiter, "Too many questions")
    document_id = str(body.document_id) if body.document_id else None
    vector = embedder.embed([body.question])[0]
    results = index.search(body.question, vector, document_id=document_id)
    answer = answer_question(body.question, results, generator)
    audit.record(
        "chat.answered",
        client,
        question=body.question,
        document_id=document_id,
        cited=[f"{s.filename} S. {s.page}" for s in answer.sources],
        flagged_question=answer.flagged_question,
        flagged_sources=[s.number for s in answer.sources if s.flagged],
    )
    return answer


@app.get("/audit")
def recent_audit_events(audit: AuditDep) -> list[AuditEvent]:
    """Public view of the audit trail, with client IPs shortened (personal data)."""
    return [
        event.model_copy(update={"client": mask_client(event.client)})
        for event in audit.recent()
    ]


if STATIC_DIR.is_dir():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="frontend")
