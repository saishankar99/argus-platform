import logging
import numpy as np
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer

logger = logging.getLogger("argus.vector_rag.embedding")

class EmbeddingPipeline:
    def __init__(
        self,
        model: str = "all-MiniLM-L6-v2",
        chunk_size: int = 600,
        chunk_overlap: int = 100,
    ):
        self.model_name = model
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size = chunk_size,
            chunk_overlap = chunk_overlap,
            separators = ["\n\n", "\n", ". ", " ", ""]
        )
        self.model = SentenceTransformer(self.model_name)

    def chunk_documents(self, documents: list[Document]) -> list[Document]:
        chunks = self.splitter.split_documents(documents)
        for idx, chunk in enumerate(chunks):
            chunk.metadata["chunk_index"] = idx
        logger.info("Split %d documents into %d chunks", len(documents), len(chunks))
        return chunks
    
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        embeddings: np.ndarray = self.model.encode(
            texts,
            convert_to_numpy=True,
            normalize_embeddings = True,
            show_progress_bar = False,
        )
        return embeddings.tolist()