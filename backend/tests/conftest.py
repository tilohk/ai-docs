from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from backend.main import app, get_storage
from backend.storage import StoredDocument

class FakeStorage:
    def __init__(self) -> None:
        self.documents: dict[str, StoredDocument] = {}

    def upload(self, doc_id: str, filename: str, data: bytes) -> StoredDocument:
        doc = StoredDocument(
            id=doc_id, filename=filename, size=len(data), uploaded_at=datetime.now(timezone.utc)
        )
        self.documents[doc_id] = doc
        return doc

    def list_documents(self) -> list[StoredDocument]:
        return list(self.documents.values())


@pytest.fixture
def client():
    fake = FakeStorage()
    app.dependency_overrides[get_storage] = lambda: fake
    yield TestClient(app)
    app.dependency_overrides.clear()