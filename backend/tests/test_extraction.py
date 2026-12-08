from pdfs import make_pdf

from backend.extraction import Page, chunk_pages, extract_pages


def test_extract_pages_keeps_page_numbers():
    pdf = make_pdf(["Rechnung Nr. 4711\nBetrag: 1.234,56 EUR", "Zahlungsziel 30 Tage"])
    pages = extract_pages(pdf)
    assert [p.number for p in pages] == [1, 2]
    assert "1.234,56 EUR" in pages[0].text
    assert "Zahlungsziel" in pages[1].text


def test_chunks_overlap_and_stay_on_their_page():
    pages = [Page(number=1, text="a" * 2500), Page(number=2, text="kurz")]
    chunks = chunk_pages(pages, size=1000, overlap=200)
    assert [(c.page, len(c.text)) for c in chunks] == [
        (1, 1000),
        (1, 1000),
        (1, 900),
        (2, 4),
    ]
    assert [c.index for c in chunks] == [0, 1, 2, 3]


def test_empty_pages_produce_no_chunks():
    assert chunk_pages([Page(number=1, text="  \n ")]) == []
