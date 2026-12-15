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