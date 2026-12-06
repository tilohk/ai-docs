from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Document(BaseModel):
    doc_id: int

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/documents/{doc_id}")
async def get_document(doc_id: int) -> Document:
    return Document(doc_id=doc_id)