from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration read from the environment. A missing or empty required value stops startup."""

    model_config = SettingsConfigDict(extra="ignore")

    database_url: str = Field(min_length=1)
    jwt_secret: str = Field(min_length=1)
    gemini_api_key: str = Field(min_length=1)
    gemini_model: str = Field(default="gemini-3.8-flash", min_length=1)
