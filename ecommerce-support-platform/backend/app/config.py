"""Application settings, loaded from environment variables (see .env.example).

Secrets (database URL, JWT secret, API keys) have NO defaults on purpose: the
app refuses to start without them rather than silently using an insecure value.
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "E-Commerce Support Platform"
    environment: str = "development"

    database_url: str
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    cors_origins: str = "http://localhost:5173"

    # AI: "auto" -> OpenAI when a key is set, otherwise the local mock agent.
    ai_mode: str = "auto"  # auto | mock | openai
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    # Business rule: refunds above this amount (INR) need human approval.
    refund_escalation_threshold: float = 5000.0

    rate_limit_enabled: bool = True

    # Demo seed passwords (local evaluation only).
    seed_customer_password: str = ""
    seed_support_password: str = ""
    seed_admin_password: str = ""

    def model_post_init(self, __context) -> None:
        if self.environment == "production" and (len(self.jwt_secret) < 32 or self.jwt_secret.startswith("change-me")):
            raise ValueError("JWT_SECRET must be a long random value in production.")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]


settings = get_settings()
