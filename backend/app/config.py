from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    FRONTEND_URL: str = "http://localhost:5173"
    COSMOS_ENDPOINT: str = ""
    COSMOS_KEY: str = ""
    COSMOS_DATABASE: str = "impact-assessments"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
