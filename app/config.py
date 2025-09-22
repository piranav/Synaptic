from functools import lru_cache
from pathlib import Path
from typing import Annotated, List, Optional

from pydantic import AnyHttpUrl, Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables or .env files."""

    environment: str = Field(
        "local",
        description="Deployment environment identifier",
        validation_alias="ENVIRONMENT",
    )
    api_host: str = Field(
        "0.0.0.0",
        description="API bind address",
        validation_alias="API_HOST",
    )
    api_port: int = Field(
        8000,
        description="API bind port",
        validation_alias="API_PORT",
    )

    # OAuth / Google
    google_client_id: str = Field(..., validation_alias="GOOGLE_CLIENT_ID")
    google_client_secret: str = Field(..., validation_alias="GOOGLE_CLIENT_SECRET")
    google_redirect_uri: AnyHttpUrl = Field(
        ...,
        validation_alias="GOOGLE_REDIRECT_URI",
    )

    # Neo4j
    neo4j_uri: str = Field(..., validation_alias="NEO4J_URI")
    neo4j_user: str = Field(..., validation_alias="NEO4J_USER")
    neo4j_password: str = Field(..., validation_alias="NEO4J_PASSWORD")

    # Qdrant
    qdrant_host: str = Field(..., validation_alias="QDRANT_HOST")
    qdrant_port: int = Field(6333, validation_alias="QDRANT_PORT")

    # OpenAI
    openai_api_key: Optional[str] = Field(
        default=None,
        validation_alias="OPENAI_API_KEY",
    )
    openai_transcription_model: str = Field(
        default="gpt-4o-mini-transcribe",
        validation_alias="OPENAI_TRANSCRIPTION_MODEL",
    )
    youtube_cookies_file: Optional[str] = Field(
        default=None,
        validation_alias="YOUTUBE_COOKIES_FILE",
    )
    youtube_cookies_browser: Optional[str] = Field(
        default=None,
        validation_alias="YOUTUBE_COOKIES_BROWSER",
    )
    youtube_cookies_auto_export: bool = Field(
        default=False,
        validation_alias="YOUTUBE_COOKIES_AUTO_EXPORT",
    )
    youtube_cookies_yt_dlp: str = Field(
        default="yt-dlp",
        validation_alias="YOUTUBE_COOKIES_YT_DLP",
    )
    youtube_transcript_languages: List[str] = Field(
        default_factory=lambda: ["en"],
        validation_alias="YOUTUBE_TRANSCRIPT_LANGUAGES",
    )

    # Hugging Face / Embeddings
    huggingface_token: Optional[str] = Field(
        default=None,
        validation_alias="HUGGINGFACE_TOKEN",
    )
    gemma_query_prompt: str = Field(
        default="task: search result | query: ",
        validation_alias="GEMMA_QUERY_PROMPT",
    )
    gemma_document_prompt: str = Field(
        default="title: none | text: ",
        validation_alias="GEMMA_DOCUMENT_PROMPT",
    )

    # Redis
    redis_url: str = Field(..., validation_alias="REDIS_URL")
    redis_username: Optional[str] = Field(default=None, validation_alias="REDIS_USERNAME")
    redis_password: Optional[str] = Field(default=None, validation_alias="REDIS_PASSWORD")

    # Celery / RabbitMQ
    broker_url: str = Field(..., validation_alias="CELERY_BROKER_URL")
    result_backend: str = Field(..., validation_alias="CELERY_RESULT_BACKEND")

    # Embeddings / ML
    gemma_model: str = Field(
        "google/gemma-2b",
        validation_alias="GEMMA_MODEL",
    )
    embedding_dimension: int = Field(
        768,
        validation_alias="EMBEDDING_DIMENSION",
    )

    # Security
    token_encryption_key: str = Field(..., validation_alias="TOKEN_ENCRYPTION_KEY")

    # Observability
    prometheus_port: int = Field(
        9000,
        validation_alias="PROMETHEUS_PORT",
    )

    # Feature flags
    enable_mcp: bool = Field(True, validation_alias="ENABLE_MCP")
    enabled_platforms: Annotated[List[str], NoDecode()] = Field(
        default_factory=lambda: ["youtube"],
        validation_alias="ENABLED_PLATFORMS",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="allow",
        enable_decoding=False,
    )

    @field_validator("enabled_platforms", mode="before")
    @classmethod
    def _split_enabled_platforms(cls, value: str | List[str]) -> List[str]:
        if isinstance(value, list):
            return value
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        if value is None:
            return []
        raise TypeError(f"enabled_platforms expects string or list, got {type(value)!r}")

    @field_validator("redis_url", mode="before")
    @classmethod
    def _ensure_redis_scheme(cls, value: str | None) -> str | None:
        if isinstance(value, str) and value and "://" not in value:
            return f"redis://{value}"
        return value

    @field_validator("youtube_transcript_languages", mode="before")
    @classmethod
    def _split_languages(cls, value: str | List[str] | None) -> List[str]:
        if value is None:
            return ["en"]
        if isinstance(value, list):
            return value
        if isinstance(value, str):
            parts = [item.strip() for item in value.split(",") if item.strip()]
            return parts or ["en"]
        raise TypeError(
            f"youtube_transcript_languages expects string or list, got {type(value)!r}"
        )

    @property
    def root_path(self) -> Path:
        return Path(__file__).resolve().parents[1]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""

    return Settings()


settings = get_settings()
