from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "swim-video-engine"
    environment: str = "production"
    log_level: str = "INFO"

    tmp_root: Path = Path("/tmp/swim-video-engine")

    max_upload_size_mb: int = Field(default=200, ge=1, le=2048)
    min_duration_seconds: float = Field(default=1.0, ge=0.1)
    max_duration_seconds: float = Field(default=180.0, ge=1.0)
    allowed_extensions: tuple[str, ...] = (".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm")
    allowed_content_types: tuple[str, ...] = (
        "video/mp4",
        "video/quicktime",
        "video/x-msvideo",
        "video/x-matroska",
        "video/webm",
        "application/octet-stream",
    )

    default_frame_count: int = Field(default=8, ge=1)
    min_frame_count: int = Field(default=1, ge=1)
    max_frame_count: int = Field(default=24, ge=1)
    frame_extract_multiplier: int = Field(default=3, ge=1, le=10)
    max_extracted_frames: int = Field(default=72, ge=1)
    extracted_frame_width: int = Field(default=960, ge=256, le=1920)

    ffprobe_timeout_seconds: int = Field(default=30, ge=1)
    ffmpeg_timeout_seconds: int = Field(default=180, ge=1)

    openai_api_key: str | None = None
    openai_default_model: str = "gpt-5.6"
    openai_timeout_seconds: float = Field(default=90.0, ge=1.0)
    openai_max_output_tokens: int = Field(default=3000, ge=256)
    default_temperature: float = Field(default=0.2, ge=0.0, le=2.0)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()

