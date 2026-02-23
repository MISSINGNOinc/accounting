"""Application configuration. Load from env with defaults for local/dev."""
import json
from typing import Any

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """App settings; override via environment variables."""

    # Database (used as default when no multi-project list is set)
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/accounting"

    # Multi-project: JSON array of {"id": "...", "name": "...", "database_url": "..."}.
    # If empty or unset, a single project "default" with database_url is used.
    projects_json: str = ""

    # JWT (use a long random secret in production)
    jwt_secret: str = "change-me-in-production-use-env-ACCOUNTING_JWT_SECRET"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7  # 7 days

    # App
    app_name: str = "Film Production Accounting"
    base_path: str = "/accounting"
    debug: bool = False

    class Config:
        env_prefix = "ACCOUNTING_"
        env_file = ".env"

    def get_projects(self) -> list[dict[str, Any]]:
        """Return list of project dicts (id, name, database_url). At least one entry."""
        if not self.projects_json or self.projects_json.strip() == "":
            return [
                {"id": "default", "name": "Default", "database_url": self.database_url}
            ]
        raw = json.loads(self.projects_json)
        if not raw:
            return [
                {"id": "default", "name": "Default", "database_url": self.database_url}
            ]
        return raw


settings = Settings()
