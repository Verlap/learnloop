import os

import pytest

REQUIRED_ENV = {
    "DATABASE_URL": os.environ.get(
        "TEST_DATABASE_URL",
        "postgresql+psycopg://learnloop:learnloop@localhost:5432/learnloop",
    ),
    "JWT_SECRET": "test-secret-that-is-long-enough-for-hs256",
    "GEMINI_API_KEY": "fake-key-tests-never-call-gemini",
}


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """Set every required variable to a test value; tests may remove or override them."""
    for name, value in REQUIRED_ENV.items():
        monkeypatch.setenv(name, value)
    return dict(REQUIRED_ENV)
