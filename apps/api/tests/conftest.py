"""Fixtures comunes de la API.

Las pruebas corren contra un PostgreSQL real (la base `learnloop_test` de docker compose).
Cada prueba trabaja dentro de una transacción que se revierte al final, así ninguna deja
datos para la siguiente.
"""

import os
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://learnloop:learnloop@localhost:5433/learnloop_test",
)

# La API exige estas variables al arrancar; en pruebas apuntan a la base de pruebas.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ.setdefault("JWT_SECRET", "secreto-solo-para-pruebas")

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


def alembic_config() -> Config:
    """Configuración de Alembic para las pruebas, sin tocar el logging de pytest."""
    config = Config(str(ALEMBIC_INI))
    config.attributes["configure_logger"] = False
    return config


@pytest.fixture(scope="session", autouse=True)
def migrated_database() -> None:
    """Deja la base de pruebas en la última migración antes de correr cualquier prueba."""
    command.upgrade(alembic_config(), "head")


@pytest.fixture
async def db_session() -> AsyncIterator[AsyncSession]:
    """Sesión ligada a una transacción externa que se revierte al terminar la prueba."""
    engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
    async with engine.connect() as connection:
        transaction = await connection.begin()
        session = AsyncSession(
            bind=connection,
            join_transaction_mode="create_savepoint",
            expire_on_commit=False,
        )
        try:
            yield session
        finally:
            await session.close()
            await transaction.rollback()
    await engine.dispose()


@pytest.fixture
def api_app() -> FastAPI:
    from app.main import create_app

    return create_app()


@pytest.fixture
async def client(api_app: FastAPI, db_session: AsyncSession) -> AsyncIterator[AsyncClient]:
    """Cliente HTTP en proceso que usa la sesión con rollback en lugar de la real."""
    from app.db import get_session

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    api_app.dependency_overrides[get_session] = override_get_session
    transport = ASGITransport(app=api_app)
    async with AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client
    api_app.dependency_overrides.clear()
