from typing import Any
from pydantic import BaseModel, Field, ConfigDict

class RetrievedChunk(BaseModel):
    
    model_config: ConfigDict(frozen = True)


    chunk_id: str
    content: str
    source_file: str
    doc_type: str = "unstructured"
    score: float = Field(ge=0.0, le=1.0, description="Normalized relevance score (0 to 1) ")
    metadata: dict[str, Any] = Field(default_factory=dict)