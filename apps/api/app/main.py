from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import auth, generations, health, materials, usage
from app.body_limit import BodyLimitMiddleware
from app.clock import Clock, utc_now
from app.db import create_db_engine
from app.errors import register_error_handlers
from app.gemini import GeminiModel
from app.generation_worker import fail_lost_on_startup
from app.llm import LanguageModel
from app.login_limit import LoginLimiter
from app.settings import Settings


def create_app(
    settings: Settings | None = None,
    clock: Clock = utc_now,
    model: LanguageModel | None = None,
) -> FastAPI:
    """Build the app. Run with `uvicorn app.main:create_app --factory`."""
    settings = settings or Settings()
    engine = create_db_engine(settings.database_url)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        fail_lost_on_startup(engine, clock())
        yield
        engine.dispose()

    app = FastAPI(title="LearnLoop API", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.engine = engine
    app.state.clock = clock
    app.state.model = model or GeminiModel(settings.gemini_api_key, settings.gemini_model)
    app.state.login_limiter = LoginLimiter(clock)
    app.add_middleware(BodyLimitMiddleware)
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(materials.router)
    app.include_router(generations.router)
    app.include_router(usage.router)
    return app
