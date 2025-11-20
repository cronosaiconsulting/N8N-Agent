"""
Application configuration management.
Loads settings from environment variables.
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # LLM Configuration
    llm_provider: str = "openrouter"  # openrouter, moonshot, atlascloud, custom_openai
    llm_api_base: str = "https://openrouter.ai/api/v1"
    llm_api_key: str
    llm_model_name: str = "moonshotai/kimi-k2-thinking"

    # TOON Format (Token-Oriented Object Notation) for 30-60% token savings
    use_toon_format: bool = False  # Enable TOON formatting for structured data

    # n8n Integration
    n8n_base_url: str
    n8n_api_key: str

    # Database
    postgres_host: str = "postgres"
    postgres_port: int = 5432
    postgres_db: str = "n8n_workflow_builder"
    postgres_user: str = "workflow_user"
    postgres_password: str
    database_url: Optional[str] = None

    # Vector Database
    qdrant_host: str = "qdrant"
    qdrant_port: int = 6333
    qdrant_url: Optional[str] = None
    qdrant_collection_name: str = "n8n_docs"
    qdrant_api_key: Optional[str] = None

    # Application
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    enable_user_confirmation: bool = True
    log_level: str = "INFO"
    environment: str = "development"
    debug: bool = False

    # Optional
    sentry_dsn: Optional[str] = None

    class Config:
        env_file = ".env"
        case_sensitive = False

    @property
    def db_url(self) -> str:
        """Construct database URL if not explicitly provided."""
        if self.database_url:
            return self.database_url
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def qdrant_endpoint(self) -> str:
        """Construct Qdrant URL if not explicitly provided."""
        if self.qdrant_url:
            return self.qdrant_url
        return f"http://{self.qdrant_host}:{self.qdrant_port}"


# Global settings instance
settings = Settings()
