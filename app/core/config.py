from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    # Multi-LLM API Keys (at least one required)
    GROQ_API_KEY: str = ""  # Primary - Fastest
    GEMINI_API_KEY: str = ""  # Secondary - Reliable
    OPENAI_API_KEY: str = ""  # Backup - Most capable
    
    # Database
    DATABASE_URL: str = "postgresql://user:pass@localhost:5432/legal_db"
    
    # Environment
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"
    
    # Vector Store Settings
    VECTOR_STORE_PATH: str = "./app/data/vector_store"
    DATASETS_PATH: str = "./app/data/datasets"
    
    # LegalBERT Settings
    LEGALBERT_MODEL: str = "nlpaueb/legal-bert-base-uncased"
    EMBEDDING_DIMENSION: int = 768
    
    # Legal domain constants
    MIN_CLAIM_AMOUNT: int = 1000
    MAX_CLAIM_AMOUNT: int = 10000000
    
    # Strategy thresholds
    HIGH_SUCCESS_THRESHOLD: float = 0.75
    MEDIUM_SUCCESS_THRESHOLD: float = 0.50
    
    # RAG Settings
    TOP_K_PRECEDENTS: int = 5
    SIMILARITY_THRESHOLD: float = 0.7
    
    class Config:
        env_file = ".env"
        extra = "allow"  # Allow extra fields

@lru_cache()
def get_settings():
    return Settings()