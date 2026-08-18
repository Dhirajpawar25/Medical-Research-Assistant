"""
Core configuration for Medical Research Assistant.
Includes LangSmith setup, logging, and environment variables.
"""

import os
import logging
from functools import lru_cache
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class Settings:
    """Application settings loaded from environment variables."""
    
    # FastAPI
    APP_NAME: str = "Medical Research Assistant"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    
    # LangSmith Configuration
    LANGSMITH_API_KEY: str = os.getenv("LANGSMITH_API_KEY", "")
    LANGSMITH_PROJECT: str = os.getenv("LANGSMITH_PROJECT", "medical-research-assistant")
    LANGSMITH_ENDPOINT: str = os.getenv("LANGSMITH_ENDPOINT", "https://api.smith.langchain.com")
    LANGSMITH_ENABLED: bool = bool(LANGSMITH_API_KEY)
    
    # LLM Configuration
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "openai-compatible")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "llama-3.1-8b-instant")
    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", os.getenv("GROQ_API_KEY", ""))
    LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.2"))

    # Optional hosted worker support
    ENABLE_BACKGROUND_WORKER: bool = os.getenv("ENABLE_BACKGROUND_WORKER", "false").lower() == "true"
    
    # MongoDB Configuration
    MONGODB_URL: str = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
    MONGODB_DB_NAME: str = os.getenv("MONGODB_DB_NAME", "medical_research")
    
    # NCBI/PubMed Configuration
    NCBI_EMAIL: str = os.getenv("NCBI_EMAIL", "your.email@example.com")
    NCBI_API_KEY: str = os.getenv("NCBI_API_KEY", "")
    
    # API Configuration
    API_TIMEOUT: int = 120
    MAX_RETRY_ATTEMPTS: int = 3
    BATCH_SIZE: int = 10
    
    # CORS Configuration
    _default_origins = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000"
    ALLOWED_ORIGINS: list = [
        origin.strip()
        for origin in os.getenv("ALLOWED_ORIGINS", _default_origins).split(",")
        if origin.strip()
    ]


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


def configure_langsmith():
    """Configure LangSmith for agent tracing and observability."""
    settings = get_settings()
    
    if settings.LANGSMITH_ENABLED:
        os.environ["LANGSMITH_TRACING"] = "true"
        os.environ["LANGSMITH_API_KEY"] = settings.LANGSMITH_API_KEY
        os.environ["LANGSMITH_PROJECT"] = settings.LANGSMITH_PROJECT
        os.environ["LANGSMITH_ENDPOINT"] = settings.LANGSMITH_ENDPOINT
        logger.info(f"✅ LangSmith tracing enabled for project: {settings.LANGSMITH_PROJECT}")
    else:
        logger.warning("⚠️  LangSmith API key not configured. Tracing disabled.")


def log_startup_info():
    """Log startup configuration information."""
    settings = get_settings()
    logger.info(f"🏥 {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"🤖 LLM Provider: {settings.LLM_PROVIDER}")
    logger.info(f"🤖 LLM Model: {settings.LLM_MODEL}")
    logger.info(f"🗄️  MongoDB: {settings.MONGODB_DB_NAME}")
    logger.info(f"📚 LangSmith Enabled: {settings.LANGSMITH_ENABLED}")
    logger.info(f"🧵 Background Worker Enabled: {settings.ENABLE_BACKGROUND_WORKER}")
