
from pydantic_settings import BaseSettings, SettingsConfigDict

#pydantic-settings is a Python library built on Pydantic that loads,
#parses, and validates application configuration from environment variables, .env files

class Settings(BaseSettings):

    API_KEYS: list[str]
    COURIER_TIMEOUT_SECONDS: int = 10
    WEBHOOK_SECRET: str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8"
    )


settings = Settings()
