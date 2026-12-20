from functools import lru_cache
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./linguamind.db"
    redis_url: str = "redis://localhost:6379/0"
    rate_limit_enabled: bool = False
    secret_key: str = "change-this-development-secret-before-deploying"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30
    frontend_url: str = "http://localhost:5173"
    backend_url: str = "http://localhost:8000"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_sender: str | None = None
    smtp_use_tls: bool = True
    smtp_use_ssl: bool = False
    object_storage_bucket: str | None = None
    object_storage_endpoint_url: str | None = None
    object_storage_region: str = "us-east-1"
    object_storage_access_key_id: str | None = None
    object_storage_secret_access_key: str | None = None
    speech_api_key: str | None = None
    speech_api_base_url: str | None = None
    demo_mode: bool = False
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False, extra="ignore")

    @field_validator("database_url", mode="before")
    @classmethod
    def use_psycopg_v3(cls, value: str) -> str:
        if value.startswith("postgres://"):
            return "postgresql+psycopg://" + value.removeprefix("postgres://")
        if value.startswith("postgresql://"):
            return "postgresql+psycopg://" + value.removeprefix("postgresql://")
        return value

    @model_validator(mode="after")
    def validate_smtp_transport(self):
        if self.smtp_use_tls and self.smtp_use_ssl:
            raise ValueError("Configure either SMTP STARTTLS or SMTP SSL, not both")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
