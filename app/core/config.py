from typing import Literal
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CAMPUSOS_",
        env_file=".env",
        extra="ignore",
    )

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b"
    llm_timeout_seconds: float = 60.0

    database_url: str = "postgresql://campusos:campusos@localhost:5433/campusos"
    data_source: Literal["postgres", "classroom"] = "postgres"

    google_client_secret_file: Path = Path("credentials/client_secret.json")
    google_token_file: Path = Path("token.json")


settings = Settings()