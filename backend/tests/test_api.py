from pdfs import make_pdf

PDF_BYTES = b"%PDF-1.7\n%test document\n"


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_upload_pdf_and_list_it(client):
    response = client.post(
        "/documents",
        files={"file": ("Rechnung März.pdf", PDF_BYTES, "application/pdf")},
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
    response = client.post(
        "/documents", files={"file": ("big.pdf", too_large, "application/pdf")}
    )
    assert response.status_code == 413


def test_upload_without_file(client):
    response = client.post("/documents")
    assert response.status_code == 422


def test_chunks_of_uploaded_document(client):
    pdf = make_pdf(["Rechnung Nr. 4711", "Zahlungsziel 30 Tage"])
    doc = client.post(
        "/documents", files={"file": ("r.pdf", pdf, "application/pdf")}
    ).json()

    response = client.get(f"/documents/{doc['id']}/chunks")
    assert response.status_code == 200
    assert [(c["page"], c["text"]) for c in response.json()] == [
        (1, "Rechnung Nr. 4711"),
        (2, "Zahlungsziel 30 Tage"),
    ]


def test_chunks_of_unknown_document(client):
    response = client.get("/documents/00000000-0000-0000-0000-000000000000/chunks")
    assert response.status_code == 404


def test_chunks_reject_invalid_id(client):
    response = client.get("/documents/not-a-uuid/chunks")
    assert response.status_code == 422


def test_chunks_of_pdf_without_text(client):
    pdf = make_pdf([""])
    doc = client.post(
        "/documents", files={"file": ("scan.pdf", pdf, "application/pdf")}
    ).json()
    response = client.get(f"/documents/{doc['id']}/chunks")
    assert response.status_code == 422


def test_search_finds_matching_page(client):
    pdf = make_pdf(["Rechnung Nr. 4711", "Zahlungsziel 30 Tage"])
    doc = client.post(
        "/documents", files={"file": ("r.pdf", pdf, "application/pdf")}
    ).json()

    response = client.get(
        f"/documents/{doc['id']}/search", params={"q": "Zahlungsziel"}
    )
    assert response.status_code == 200
    assert response.json()[0]["chunk"]["page"] == 2


def test_search_requires_query(client):
    response = client.get("/documents/00000000-0000-0000-0000-000000000000/search")
    assert response.status_code == 422
