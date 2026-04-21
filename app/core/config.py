from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    groq_api_key: str
    # Local sentence-transformers model for embeddings (no API key needed)
    embedding_model: str = "all-MiniLM-L6-v2"
    # Groq-hosted LLM
    llm_model: str = "llama-3.3-70b-versatile"
    chunk_size: int = 500
    chunk_overlap: int = 50
    top_k_results: int = 4
    faiss_index_path: str = "faiss_index"
    api_key: str = "secret-api-key"

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
