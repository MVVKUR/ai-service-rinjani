from pydantic_settings import BaseSettings
from typing import List, Optional
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings"""

    # Application
    app_name: str = "AI Data Analysis API"
    app_version: str = "2.0.0"
    api_prefix: str = "/api/v1"
    debug: bool = True
    server_host: str = "0.0.0.0"
    server_port: int = 8000

    # Security
    api_key_enabled: bool = False
    api_key: Optional[str] = None

    # Ollama
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3:70b"
    ollama_timeout: int = 120  # seconds 

    # Redis
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: str = ""

    # Celery (for future use)
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/0"
    celery_task_track_started: bool = True
    celery_task_time_limit: int = 3600

    # Job settings
    job_ttl_hours: int = 24
    max_batch_size: int = 50
    max_concurrent_jobs: int = 3

    # File upload
    max_upload_size_mb: int = 100
    upload_dir: str = "./uploads"
    upload_ttl_hours: int = 24

    # Database (for future use)
    database_url: str = "postgresql://postgres:postgres@localhost:5432/ai_analysis"

    # CORS
    cors_origins: str = "http://localhost:3000,http://localhost:3001,http://localhost:8080"

    # Webhook
    webhook_timeout: int = 30
    webhook_retry_attempts: int = 3

    # Language
    default_language: str = "id"  # Indonesian

    class Config:
        env_file = ".env"
        case_sensitive = False

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins into list"""
        return [origin.strip() for origin in self.cors_origins.split(",")]

    @property
    def redis_url(self) -> str:
        """Get Redis URL"""
        if self.redis_password:
            return f"redis://:{self.redis_password}@{self.redis_host}:{self.redis_port}/{self.redis_db}"
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"

    @property
    def max_upload_size_bytes(self) -> int:
        """Get max upload size in bytes"""
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


settings = get_settings()
