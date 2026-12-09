import math
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient

from backend.audit import AuditEvent
from backend.extraction import Chunk
from backend.main import (
    app,
    get_audit_log,
    get_chat_limiter,
    get_daily_chat_limiter,
    get_daily_upload_limiter,
    get_embedder,
    get_generator,
    get_index,
    get_storage,
    get_upload_limiter,
)
from backend.ratelimit import RateLimiter
from backend.search_index import SearchResult
from backend.storage import StoredDocument


class FakeStorage:
    def __init__(self) -> None:
        self.documents: dict[str, StoredDocument] = {}
        self.blobs: dict[str, bytes] = {}

    def upload(self, doc_id: str, filename: str, data: bytes) -> StoredDocument:
        doc = StoredDocument(
            id=doc_id, filename=filename, size=len(data), uploaded_at=datetime.now(UTC)
        )
        self.documents[doc_id] = doc
        self.blobs[doc_id] = data
        return doc

    def list_documents(self) -> list[StoredDocument]:
        return list(self.documents.values())

    def download(self, doc_id: str) -> bytes | None:
        return self.blobs.get(doc_id)


class FakeEmbedder:
    """Letter counts as a crude but deterministic stand-in for real embeddings."""

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [
            [text.lower().count(letter) for letter in "abcdefghijklmnopqrstuvwxyz"]
            for text in texts
        ]


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


class FakeIndex:
    def __init__(self) -> None:
        self.entries: list[tuple[str, str, Chunk, list[float]]] = []

    def add_chunks(self, document_id, filename, chunks, vectors) -> None:
        for chunk, vector in zip(chunks, vectors, strict=True):
            self.entries.append((document_id, filename, chunk, vector))

    def search(self, query, vector, top=5, document_id=None) -> list[SearchResult]:
        hits = [
            SearchResult(
                document_id=doc_id,
                filename=filename,
                page=chunk.page,
                text=chunk.text,
                score=cosine(vector, chunk_vector),
            )
            for doc_id, filename, chunk, chunk_vector in self.entries
            if document_id is None or doc_id == document_id
        ]
        return sorted(hits, key=lambda h: h.score, reverse=True)[:top]


class FakeGenerator:
    def __init__(self, reply: str = "Das Zahlungsziel beträgt 30 Tage [1].") -> None:
        self.reply = reply
        self.prompts: list[tuple[str, str]] = []

    def complete(self, system: str, user: str) -> str:
        self.prompts.append((system, user))
        return self.reply


class FakeAudit:
    def __init__(self) -> None:
        self.events: list[AuditEvent] = []

    def record(self, event: str, client: str, **details: Any) -> AuditEvent:
        entry = AuditEvent(
            timestamp=datetime.now(UTC), event=event, client=client, details=details
        )
        self.events.append(entry)
        return entry

    def recent(self, limit: int = 50) -> list[AuditEvent]:
        return list(reversed(self.events[-limit:]))


class Fakes:
    def __init__(self) -> None:
        self.storage = FakeStorage()
        self.index = FakeIndex()
        self.generator = FakeGenerator()
        self.audit = FakeAudit()
        self.upload_limiter = RateLimiter(max_requests=100, window_seconds=60)
        self.chat_limiter = RateLimiter(max_requests=100, window_seconds=60)
        self.daily_upload_limiter = RateLimiter(max_requests=100, window_seconds=60)
        self.daily_chat_limiter = RateLimiter(max_requests=100, window_seconds=60)


@pytest.fixture
def fakes() -> Fakes:
    return Fakes()


@pytest.fixture
def client(fakes: Fakes):
    app.dependency_overrides[get_storage] = lambda: fakes.storage
    app.dependency_overrides[get_embedder] = FakeEmbedder
    app.dependency_overrides[get_index] = lambda: fakes.index
    app.dependency_overrides[get_generator] = lambda: fakes.generator
    app.dependency_overrides[get_audit_log] = lambda: fakes.audit
    app.dependency_overrides[get_upload_limiter] = lambda: fakes.upload_limiter
    app.dependency_overrides[get_chat_limiter] = lambda: fakes.chat_limiter
    app.dependency_overrides[get_daily_upload_limiter] = lambda: (
        fakes.daily_upload_limiter
    )
    app.dependency_overrides[get_daily_chat_limiter] = lambda: fakes.daily_chat_limiter
    yield TestClient(app)
    app.dependency_overrides.clear()
