from backend.extraction import Chunk
from backend.search import cosine_similarity, rank_chunks


def test_cosine_similarity():
    assert cosine_similarity([1, 0], [1, 0]) == 1
    assert cosine_similarity([1, 0], [0, 1]) == 0
    assert cosine_similarity([1, 0], [-1, 0]) == -1


def test_rank_chunks_orders_by_similarity():
    chunks = [Chunk(page=1, index=0, text="a"), Chunk(page=2, index=1, text="b")]
    hits = rank_chunks([0, 1], chunks, [[1, 0], [0.6, 0.8]], top_k=1)
    assert [hit.chunk.page for hit in hits] == [2]
    assert round(hits[0].score, 2) == 0.8
