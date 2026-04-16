from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    FRONTEND_URL: str = "http://localhost:5173"
    COSMOS_ENDPOINT: str = ""
    COSMOS_KEY: str = ""
    COSMOS_DATABASE: str = "impact-assessment"

    # Azure OpenAI / Foundry settings for multi-agent chat
    AZURE_OPENAI_ENDPOINT: str = "https://oai-tmzt46cyr5omq.openai.azure.com"
    AZURE_OPENAI_DEPLOYMENT: str = "gpt-4o-mini"
    AZURE_OPENAI_API_KEY: str = ""
    FOUNDRY_PROJECT_ENDPOINT: str = ""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
