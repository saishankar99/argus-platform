import hashlib
from pathlib import Path
import logging
from typing import Any

import chromadb
from langchain_core.documents import Document

from backend.config import get_settings
from backend.rag.schemas import RetrievedChunk

logger = logging.getLogger("argus.vector_rag.store")

def _deterministic_chunk_id(source_file: str, chunk_index: int, content: str) -> str:
    raw = f"{source_file}::{chunk_index}::{content}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]

class ChromaVectorStore:
    def __init__(
        self,
        collection_name: str = "argus_unstructured",
        persist_dir: Path | None = None
    ):
<<<<<<< HEAD
        settings = get_settings()
        self.persist_dir = persist_dir or settings.chroma_dir
=======
        settings = self.get_settings()
        self.persist_dir = self.persist_dir or settings.chroma_dir
>>>>>>> ced12524ac76037694eac0e0c6f655c71795d91e
        self.persist_dir.mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(path=str(self.persist_dir))
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info(
            "ChromaDB collection '%s' ready (%d existing chunks)",
            collection_name,
            self.collection.count(),
        )
    
    def upsert_documents(self, chunks: list[Document], embeddings: list[list[float]]) -> int:
        if not chunks:
            return 0
        if len(chunks)!=len(embeddings):
            raise ValueError("Mismatch between number of chunks and embeddings")
        
        ids: list[str] = []
        documents: list[str] = []
        metadatas: list[dict[str,Any]] = []

        for chunk in chunks:
            source_file = str(chunk.metadata.get("source_file","unknown"))
            chunk_index = int(chunk.metadata.get("chunk_index",0))
            chunk_id = _deterministic_chunk_id(source_file, chunk_index, chunk.page_content)

            ids.append(chunk_id)
            documents.append(chunk.page_content)
            metadatas.append({
                "source_file": source_file,
                "doc_type": str(chunk.metadata.get("doc_type", "unstructured")),
                "chunk_index": chunk_index,
                "ingested_at": str(chunk.metadata.get("ingested_at",""))
            })

        self.collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas
        )  
        logger.info("Upserted %d chunks. Total in collection: %d", len(ids), self.collection.count())
        return self.collection.count()

    def query(
        self,
        query_embedding: list[float],
        top_k: int = 4,
        min_score: float = 0.2,
        where: dict[str,Any] | None = None,
    ):
        if self.collection.count()==0:
            return []
        
        results = self.collection.query(
            query_embeddings = [query_embedding],
            n_results = min(top_k, self.collection.count()),
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        retrieved: list[RetrievedChunk] = []
        ids = results["ids"][0]
        docs = results["documents"][0]
        metas = results["metadatas"][0]
        distances = results["distances"][0]

        for chunk_id, content, meta, dist in zip(ids,docs,metas,distances):
            score = max(0.0, min(1.0, 1.0-float(dist)))
            if score<min_score:
                continue
            
            retrieved.append(
                RetrievedChunk(
                    chunk_id = chunk_id,
                    content = content,
                    source_file = str(meta.get("source_file","unknown")),
                    doc_type = str(meta.get("doc_type", "unstructured")),
                    score = round(score, 4),
                    metadata = meta,
                )
            )

        return retrieved
        