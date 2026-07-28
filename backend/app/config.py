import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load standard .env file if it exists
load_dotenv()

class Settings(BaseSettings):
    PROJECT_NAME: str = "DocQuery-AI"
    API_V1_STR: str = "/api/v1"
    
    # We allow the key to be read from env, defaulting to None (which will trigger validation errors or UI prompts)
    GEMINI_API_KEY: str | None = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    
    # Local storage configurations
    CHROMA_DB_DIR: str = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../db"))
    COLLECTION_NAME: str = "docquery_collection"
    
    # RAG Settings
    CHUNKER_PERCENTILE_THRESHOLD: float = 80.0
    CHUNKER_DEFAULT_MAX_TOKENS: int = 500
    
    class Config:
        case_sensitive = True

settings = Settings()
