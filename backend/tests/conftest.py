from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from backend.main import app, get_embedder, get_storage
from backend.storage import StoredDocument


class FakeStorage:
    def __init__(self) -> None:
        self.documents: dict[str, StoredDocument] = {}
        self.blobs: dict[str, bytes] = {}

    def upload(self, doc_id: str, filename: str, data: bytes) -> StoredDocument:
        doc = StoredDocument(
            id=doc_id,
            filename=filename,
            size=len(data),
            uploaded_at=datetime.now(timezone.utc),
        )
        self.documents[doc_id] = doc
        self.blobs[doc_id] = data
        return doc

    def list_documents(self) -> list[StoredDocument]:
        return list(self.documents.values())

    def download(self, doc_id: str) -> bytes | None:
        return self.blobs.get(doc_id)


class FakeEmbedder:
    def embed(self, texts: list[str]) -> list[list[float]]:
        return [
            [text.lower().count(letter) for letter in "abcdefghijklmnopqrstuvwxyz"]
            for text in texts
        ]


@pytest.fixture
def client():
    fake = FakeStorage()
    app.dependency_overrides[get_storage] = lambda: fake
    app.dependency_overrides[get_embedder] = FakeEmbedder
    yield TestClient(app)
    app.dependency_overrides.clear()
