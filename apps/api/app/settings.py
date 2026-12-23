from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration read from the environment. A missing or empty required value stops startup."""

    model_config = SettingsConfigDict(extra="ignore")

    database_url: str = Field(min_length=1)
    jwt_secret: str = Field(min_length=1)
    gemini_api_key: str = Field(min_length=1)
    gemini_model: str = Field(default="gemini-3.5-flash-lite", min_length=1)
    # Calls to Gemini in 24 hours, for each person and for everybody together.
    ai_calls_per_user: int = Field(default=30, ge=1)
    ai_calls_total: int = Field(default=150, ge=1)
