"""
Settings — loaded from .env, validated at startup.
Uses pydantic-settings for type safety and clear error messages.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # WhatsApp / Meta
    whatsapp_phone_number_id: str = Field(..., description="From Meta Developer Portal")
    whatsapp_access_token: str = Field(..., description="Permanent system user token")
    whatsapp_webhook_verify_token: str = Field(..., description="Your chosen secret for webhook verification")

    # LLM
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-haiku-20240307"

    # Bot identity
    bot_name: str = "Layla"
    business_name: str = "Your Business"
    business_phone: str = ""
    business_email: str = ""
    business_address: str = "Dubai, UAE"

    # Storage
    redis_url: str = "redis://localhost:6379/0"
    storage_backend: str = "redis"  # redis | memory

    # App
    port: int = 8000
    log_level: str = "INFO"

    # Notifications
    lead_notify_number: str = ""

    @property
    def llm_provider(self) -> str:
        if self.openai_api_key:
            return "openai"
        if self.anthropic_api_key:
            return "anthropic"
        return "none"

    def validate_llm(self) -> None:
        if self.llm_provider == "none":
            raise ValueError(
                "No LLM API key configured. Set OPENAI_API_KEY or ANTHROPIC_API_KEY in .env"
            )


@lru_cache()
def get_settings() -> Settings:
    return Settings()
