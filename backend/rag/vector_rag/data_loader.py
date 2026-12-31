import logging
from datetime import datetime, timezone
from pathlib import Path

from langchain_core.documents import Document

logger = logging.getLogger("argus.vector_rag.loader")

SUPPORTED_EXTENSIONS = {".txt", ".md", ".log"}

def _infer_doc_type(filename: str) -> str:
    lower = filename.lower()
    if "incident" in lower or "log" in lower:
        return "incident_log"
    if "ticket" in lower or "support" in lower:
        return "support_ticket"
    if "email" in lower or "mail" in lower:
        return "email"
    return "unstructured_note"

def load_unstructured_documents(directory: Path) -> list[Document]:
    """ Loads all the unstructured text files into LangChain Document object """
    if not directory.exists():
        logger.warning("Directory does not exists : %s", directory)
        return []
    
    documents: list[Document] = []
    ingested_at = datetime.now(timezone.utc).isoformat()

    for file_path in sorted(directory.rglob("*")):
        if not file_path.is_file() or file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        
        text = file_path.read_text(encoding="utf-8", errors="replace").strip()

        if not text:
            continue
        
        doc = Document(
            page_content=text,
            metadata={
                "source_file": file_path.name,
                "file_path": str(file_path),
                "doc_type": _infer_doc_type(file_path.name),
                "ingested_at": ingested_at,
            }
        )
        documents.append(doc)
    
    logger.info("Loaded %d unstructured documents from %s",len(documents),directory)
    return documents

    