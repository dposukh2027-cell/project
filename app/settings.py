from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    host: str = "127.0.0.1"
    port: int = 8000
    debug: bool = False
    reload: bool = False
    ai_enabled: bool = True
    cors_origins: str = "http://localhost:8000"

    provider_kind: str = "mock"
    model: str = "mock-study-helper-v1"
    openai_api_base: str = "https://api.openai.com/v1"
    openai_api_key: SecretStr | None = None
    openai_timeout_seconds: float = 30.0

    daily_budget_usd: float = 1.0
    daily_limit_requests: int = 100
    per_user_limit: int = 20
    per_user_window_seconds: int = 60
    db_path: str = "app.db"
    prompt_version: str = "1.5"
    schema_version: str = "1.0"

    @field_validator("provider_kind")
    @classmethod
    def validate_provider(cls, value: str) -> str:
        if value not in {"mock", "openai_compat", "recorded"}:
            raise ValueError("provider_kind must be mock, openai_compat, or recorded")
        return value
