from pathlib import Path
from typing import Any

from backend.config import get_settings
from backend.rag.schemas import RetrievedChunk
from backend.rag.vector_rag.data_loader import load_unstructured_documents
from backend.rag.vector_rag.embedding import EmbeddingPipeline
from backend.rag.vector_rag.vector_store import ChromaVectorStore

class VectorRAGService:
    def __init__(self, collection_name: str = "argus_unstructured"):
        self.settings = get_settings()
        self.embedder = EmbeddingPipeline()
        self.store = ChromaVectorStore()

    def ingest_directory(self, directory: Path | None = None) -> int:
        target_dir = directory or (self.settings.data_dir / "raw" / "unstructured")
        docs = load_unstructured_documents(target_dir)
        if not docs:
            return self.store.collection.count()
        
        chunks = self.embedder.chunk_documents(docs)
        embeddings = self.embedder.embed_texts([c.page_content for c in chunks])
        return self.store.upsert_documents(chunks, embeddings)

    def retrieve(
        self,
        query: str,
        top_k: int = 4,
        min_score: float = 0.2,
        doc_type: str | None = None
    ):
        query_embedding = self.embedder.embed_texts([query])[0]
        where_filter: dict[str,Any] | None = {"doc_type": doc_type} if doc_type else None
        return self.store.query(
            query_embedding = query_embedding,
            top_k = top_k,
            min_score = min_score,
            where = where_filter
        )
        