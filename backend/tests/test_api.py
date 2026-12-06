from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_get_document():
    response = client.get("/documents/1")
    assert response.status_code == 200
    assert response.json() == {"doc_id": 1}

def test_invalid_doc_id():
    response = client.get("/documents/abc")
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["path", "doc_id"]
