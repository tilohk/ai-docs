from azure.core.credentials import TokenCredential
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    HnswAlgorithmConfiguration,
    SearchableField,
    SearchField,
    SearchFieldDataType,
    SearchIndex,
    SimpleField,
    VectorSearch,
    VectorSearchProfile,
)
from azure.search.documents.models import VectorizedQuery
from pydantic import BaseModel

from backend.extraction import Chunk

EMBEDDING_DIMENSIONS = 1536
VECTOR_PROFILE = "default-vector-profile"


class SearchResult(BaseModel):
    document_id: str
    filename: str
    page: int
    text: str
    score: float


class ChunkIndex:
    """Hybrid (keyword + vector) index over document chunks in Azure AI Search."""

    def __init__(
        self, endpoint: str, index_name: str, credential: TokenCredential
    ) -> None:
        self._index_name = index_name
        self._index_client = SearchIndexClient(endpoint, credential)
        self._search_client = SearchClient(endpoint, index_name, credential)

    def ensure_index(self) -> None:
        fields = [
            SimpleField(name="id", type=SearchFieldDataType.String, key=True),
            SimpleField(
                name="document_id", type=SearchFieldDataType.String, filterable=True
            ),
            SimpleField(name="filename", type=SearchFieldDataType.String),
            SimpleField(name="page", type=SearchFieldDataType.Int32),
            SimpleField(name="chunk_index", type=SearchFieldDataType.Int32),
            SearchableField(
                name="text", type=SearchFieldDataType.String, analyzer_name="de.lucene"
            ),
            SearchField(
                name="embedding",
                type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
                searchable=True,
                vector_search_dimensions=EMBEDDING_DIMENSIONS,
                vector_search_profile_name=VECTOR_PROFILE,
            ),
        ]
        vector_search = VectorSearch(
            algorithms=[HnswAlgorithmConfiguration(name="hnsw")],
            profiles=[
                VectorSearchProfile(
                    name=VECTOR_PROFILE, algorithm_configuration_name="hnsw"
                )
            ],
        )
        index = SearchIndex(
            name=self._index_name, fields=fields, vector_search=vector_search
        )
        self._index_client.create_or_update_index(index)

    def add_chunks(
        self,
        document_id: str,
        filename: str,
        chunks: list[Chunk],
        vectors: list[list[float]],
    ) -> None:
        documents = [
            {
                "id": f"{document_id}-{chunk.index}",
                "document_id": document_id,
                "filename": filename,
                "page": chunk.page,
                "chunk_index": chunk.index,
                "text": chunk.text,
                "embedding": vector,
            }
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        self._search_client.upload_documents(documents)

    def search(
        self,
        query: str,
        vector: list[float],
        top: int = 5,
        document_id: str | None = None,
    ) -> list[SearchResult]:
        results = self._search_client.search(
            search_text=query,
            vector_queries=[
                VectorizedQuery(
                    vector=vector, k_nearest_neighbors=top, fields="embedding"
                )
            ],
            filter=f"document_id eq '{document_id}'" if document_id else None,
            select=["document_id", "filename", "page", "text"],
            top=top,
        )
        return [
            SearchResult(
                document_id=r["document_id"],
                filename=r["filename"],
                page=r["page"],
                text=r["text"],
                score=r["@search.score"],
            )
            for r in results
        ]
