"""Application configuration loaded from environment variables."""

from functools import lru_cache
import json
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_BACKEND_ENV_FILE = _BACKEND_DIR / ".env"


class Settings(BaseSettings):
    """Runtime settings for the Odisha Road Intelligence backend."""

    APP_NAME: str = "Odisha Road Intelligence API"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    API_V1_PREFIX: str = "/api/v1"

    MONGODB_URI: str = "mongodb://localhost:27017"
    MONGODB_DB_NAME: str = "odisha_road_intelligence"

    JWT_SECRET_KEY: str = "replace-with-strong-secret"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    LOG_LEVEL: str = "INFO"
    SEED_DEMO_DATA: bool = True

    VIDEO_UPLOAD_MAX_SIZE_MB: int = 100
    VIDEO_OUTPUT_DIR: str = "outputs/annotated_videos"
    ACCIDENT_EVIDENCE_DIR: str = "outputs/accident_evidence"
    VIDEO_DETECTION_MODEL: str = "yolov8n.pt"
    VIDEO_TRACKER_CONFIG: str = "bytetrack.yaml"
    VIDEO_DEFAULT_CONF_THRESHOLD: float = 0.25
    OSRM_BASE_URL: str = "https://router.project-osrm.org"

    model_config = SettingsConfigDict(
        env_file=(str(_BACKEND_ENV_FILE), ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS_ORIGINS from a comma-separated string or JSON array."""
        raw = self.CORS_ORIGINS.strip()
        if not raw:
            return []
        if raw.startswith("["):
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    return [str(origin).strip() for origin in parsed if str(origin).strip()]
            except json.JSONDecodeError:
                pass
        return [origin.strip() for origin in raw.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()


settings = get_settings()
