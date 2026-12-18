from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
  model_config = SettingsConfigDict(
    env_file=PROJECT_ROOT / ".env",
    env_file_encoding="utf-8",
    extra="ignore",
    hide_input_in_errors=True,
  )

  database_url: SecretStr = Field(min_length=1)
  jwt_secret: SecretStr = Field(min_length=32)
  environment: Literal["development", "test", "production"] = "development"
  max_request_bytes: int = Field(default=1024 * 1024, gt=0)
  max_build_bytes: int = Field(default=512 * 1024 * 1024, gt=0)
  storage_root: Path = PROJECT_ROOT / ".local" / "storage"
  embedding_cache_dir: Path = PROJECT_ROOT / ".local" / "models"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
  return Settings()
