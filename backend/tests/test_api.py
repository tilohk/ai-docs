PDF_BYTES = b"%PDF-1.7\n%test document\n"

def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_upload_pdf_and_list_it(client):
    response = client.post(
        "/documents", files={"file": ("Rechnung März.pdf", PDF_BYTES, "application/pdf")}
    )
    assert response.status_code == 201
    doc = response.json()
    assert doc["filename"] == "Rechnung März.pdf"
    assert doc["size"] == len(PDF_BYTES)

    listed = client.get("/documents").json()
    assert [d["id"] for d in listed] == [doc["id"]]


def test_reject_non_pdf(client):
    response = client.post(
        "/documents", files={"file": ("invoice.pdf", b"not a pdf", "application/pdf")}
    )
    assert response.status_code == 415


def test_reject_too_large(client):
    too_large = b"%PDF-" + b"0" * (10 * 1024 * 1024)
    response = client.post("/documents", files={"file": ("big.pdf", too_large, "application/pdf")})
    assert response.status_code == 413


def test_upload_without_file(client):
    response = client.post("/documents")
    assert response.status_code == 422