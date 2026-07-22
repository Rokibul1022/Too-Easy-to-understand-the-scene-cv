from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5vl:3b"
    ollama_timeout: int = 120

    # Video Processing
    default_fps: float = 1.0
    max_frame_width: int = 1280
    max_frame_height: int = 720
    frame_quality: int = 85
    batch_size: int = 16

    # Storage
    upload_dir: Path = Path("uploads")
    frames_dir: Path = Path("frames")
    cache_dir: Path = Path("cache")
    reports_dir: Path = Path("reports")

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # MCP Servers
    mcp_video_port: int = 8001
    mcp_vision_port: int = 8002
    mcp_timeline_port: int = 8003
    mcp_memory_port: int = 8004
    mcp_report_port: int = 8005

    # Logging
    log_level: str = "INFO"

    def ensure_dirs(self) -> None:
        for d in (self.upload_dir, self.frames_dir, self.cache_dir, self.reports_dir):
            d.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    s.ensure_dirs()
    return s
