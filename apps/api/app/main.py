"""Punto de entrada de la API: uvicorn --factory app.main:create_app."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import Settings
from app.errors import register_error_handlers
from app.routes import courses, health


def create_app() -> FastAPI:
    """Construye la app. Lanza ValidationError si falta DATABASE_URL o JWT_SECRET."""
    settings = Settings()
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await engine.dispose()

    app = FastAPI(title="LearnLoop API", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.session_factory = async_sessionmaker(engine, expire_on_commit=False)
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(courses.router)
    return app
