from io import BytesIO

from pydantic import BaseModel
from pypdf import PdfReader
from pypdf.errors import PyPdfError


class Page(BaseModel):
    number: int
    text: str


class Chunk(BaseModel):
    page: int
    index: int
    text: str


class InvalidPdfError(ValueError):
    pass


def extract_pages(data: bytes) -> list[Page]:
    try:
        reader = PdfReader(BytesIO(data))
        return [
            Page(number=number, text=page.extract_text() or "")
            for number, page in enumerate(reader.pages, start=1)
        ]
    except PyPdfError as error:
        raise InvalidPdfError(str(error)) from error


def chunk_pages(pages: list[Page], size: int = 1000, overlap: int = 200) -> list[Chunk]:
    chunks: list[Chunk] = []
    step = size - overlap
    for page in pages:
        text = " ".join(page.text.split())
        for start in range(0, len(text), step):
            chunks.append(
                Chunk(
                    page=page.number, index=len(chunks), text=text[start : start + size]
                )
            )
            if start + size >= len(text):
                break
    return chunks
