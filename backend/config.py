from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file = ".env",
        env_file_encoding = "utf-8",
        extra = "ignore",
    )

    # LLM Provider API Keys
    OPENAI_API_KEY: str
    GROQ_API_KEY: str
    gemini_api_key: str


    # Tools and Observability
    tavily_api_key: str
    langsmith_api_key: str
    langsmith_tracing: bool = False
    langsmith_project: str = "argus-due-diligence"

    # Infrastructure
    redis_host: str = "localhost"
    redis_port: int = 6379
    postgres_url: str = "postgresql://argus:argus_secret@localhost:5432/argus_db"

    # Data Paths
    
    base_dir: Path = Path(__file__).resolve().parent.parent
    data_dir: Path = base_dir / "data"
    chroma_dir: Path = data_dir / "chroma_db"
    trees_dir: Path = data_dir / "trees"
    reports_dir: Path = data_dir / "reports"

@lru_cache()
def get_settings() -> Settings:
    return Settings()

