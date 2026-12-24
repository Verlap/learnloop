import os
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, make_url, text

from app.db import create_db_engine
from app.main import create_app
from tests.fake_model import FakeModel

# A database of its own: tests empty the tables, so they must never share the development one.
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://learnloop:learnloop@localhost:5432/learnloop_test",
)

REQUIRED_ENV = {
    "DATABASE_URL": TEST_DATABASE_URL,
    "JWT_SECRET": "test-secret-that-is-long-enough-for-hs256",
    "GEMINI_API_KEY": "fake-key-tests-never-call-gemini",
}

ALEMBIC_INI = Path(__file__).parent.parent / "alembic.ini"


class FakeClock:
    """A clock that only moves when a test says so."""

    def __init__(self) -> None:
        self.now = datetime(2026, 1, 15, 12, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, delta: timedelta) -> None:
        self.now += delta


def _create_database_if_missing(url: str) -> None:
    name = make_url(url).database
    admin_url = make_url(url).set(database="postgres").render_as_string(hide_password=False)
    engine = create_db_engine(admin_url)
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
        exists = connection.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": name}
        )
        if not exists:
            quoted = connection.dialect.identifier_preparer.quote(name or "")
            connection.execute(text(f"CREATE DATABASE {quoted}"))
    engine.dispose()


@pytest.fixture(scope="session")
def database() -> Iterator[Engine]:
    """The test database, created if needed and migrated to the latest version."""
    _create_database_if_missing(TEST_DATABASE_URL)
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = TEST_DATABASE_URL
    command.upgrade(config, "head")
    engine = create_db_engine(TEST_DATABASE_URL)
    yield engine
    engine.dispose()


@pytest.fixture
def env(database: Engine, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """Set every required variable to a test value; tests may remove or override them."""
    for name, value in REQUIRED_ENV.items():
        monkeypatch.setenv(name, value)
    return dict(REQUIRED_ENV)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def model() -> FakeModel:
    return FakeModel()


@pytest.fixture
def client(
    env: dict[str, str], database: Engine, clock: FakeClock, model: FakeModel
) -> Iterator[TestClient]:
    """A client over HTTPS (the session cookie is Secure) that starts with empty tables."""
    with database.begin() as connection:
        tables = connection.scalars(
            text(
                "SELECT quote_ident(tablename) FROM pg_tables"
                " WHERE schemaname = 'public' AND tablename <> 'alembic_version'"
            )
        ).all()
        if tables:
            connection.execute(text(f"TRUNCATE {', '.join(tables)} CASCADE"))
    app = create_app(clock=clock, model=model)
    with TestClient(app, base_url="https://testserver") as test_client:
        yield test_client
