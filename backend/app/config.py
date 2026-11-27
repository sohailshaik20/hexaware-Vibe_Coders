"""Application settings, loaded from environment variables / .env files.

All secrets (JWT secret, Azure OpenAI key, DB password) live ONLY on the backend.
The frontend never receives them.
"""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_DIR / ".env"), str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "PromptForge - AI-Assisted Coding Assessment Platform"
    environment: str = "development"

    # Database
    database_url: str = "postgresql+psycopg://assess:assess@localhost:5432/ai_assessment"

    # Security
    jwt_secret_key: str = "CHANGE_ME_in_.env_this_is_only_for_local_dev"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # AI mode: "auto" (Azure if credentials present, else mock), "mock", or "azure"
    ai_mode: str = "auto"
    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = ""
    azure_openai_api_version: str = "2024-08-01-preview"
    azure_openai_deployment: str = ""  # your GPT-4o deployment name
    ai_max_output_tokens: int = 1500
    ai_temperature: float = 0.2

    # Code execution: "docker" (isolated, default) or "local" (UNSAFE, dev-only fallback)
    execution_mode: str = "docker"
    docker_binary: str = "docker"
    runner_image_python: str = "python:3.11-slim"
    runner_image_javascript: str = "node:20-slim"
    exec_timeout_seconds: float = 3.0
    exec_memory_mb: int = 256
    exec_cpus: float = 0.5
    exec_pids_limit: int = 64

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def azure_configured(self) -> bool:
        return bool(
            self.azure_openai_endpoint and self.azure_openai_api_key and self.azure_openai_deployment
        )

    @property
    def effective_ai_mode(self) -> str:
        mode = self.ai_mode.lower().strip()
        if mode == "azure":
            return "azure"
        if mode == "mock":
            return "mock"
        return "azure" if self.azure_configured else "mock"


@lru_cache
def get_settings() -> Settings:
    return Settings()
