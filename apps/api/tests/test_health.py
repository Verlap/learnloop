"""GET /health: estado de la API y de su conexión con PostgreSQL."""

from collections.abc import AsyncIterator

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

# Puerto 1 en localhost: la conexión se rechaza de inmediato.
UNREACHABLE_DATABASE_URL = "postgresql+asyncpg://learnloop:learnloop@127.0.0.1:1/learnloop"


async def test_health_responde_ok_si_postgres_responde(client: AsyncClient) -> None:
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "ok"}


async def test_health_responde_503_si_postgres_no_responde(api_app: FastAPI) -> None:
    from app.db import get_session

    engine = create_async_engine(
        UNREACHABLE_DATABASE_URL, poolclass=NullPool, connect_args={"timeout": 2}
    )

    async def unreachable_session() -> AsyncIterator[AsyncSession]:
        async with AsyncSession(engine) as session:
            yield session

    api_app.dependency_overrides[get_session] = unreachable_session
    try:
        transport = ASGITransport(app=api_app)
        async with AsyncClient(transport=transport, base_url="http://test") as http_client:
            response = await http_client.get("/health")
    finally:
        api_app.dependency_overrides.clear()
        await engine.dispose()

    assert response.status_code == 503
    assert response.json() == {"status": "error", "db": "down"}
