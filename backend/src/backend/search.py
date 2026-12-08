import math

from pydantic import BaseModel

from backend.extraction import Chunk


class SearchHit(BaseModel):
    chunk: Chunk
    score: float


def cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


def rank_chunks(
    query_vector: list[float],
    chunks: list[Chunk],
    chunk_vectors: list[list[float]],
    top_k: int = 3,
) -> list[SearchHit]:
    hits = [
        SearchHit(chunk=chunk, score=cosine_similarity(query_vector, vector))
        for chunk, vector in zip(chunks, chunk_vectors, strict=True)
    ]
    return sorted(hits, key=lambda hit: hit.score, reverse=True)[:top_k]
