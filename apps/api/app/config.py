"""Configuración de la API, leída de variables de entorno."""

from pydantic import SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Si falta una variable obligatoria, instanciar Settings lanza ValidationError."""

    database_url: str
    jwt_secret: SecretStr
