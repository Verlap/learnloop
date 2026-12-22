import pytest
from pydantic import ValidationError

from app.main import create_app


@pytest.mark.parametrize("missing", ["DATABASE_URL", "JWT_SECRET", "GEMINI_API_KEY"])
def test_api_refuses_to_start_without_required_variable(
    env: dict[str, str], monkeypatch: pytest.MonkeyPatch, missing: str
) -> None:
    monkeypatch.delenv(missing)

    with pytest.raises(ValidationError) as excinfo:
        create_app()

    assert missing.lower() in str(excinfo.value).lower()


@pytest.mark.parametrize("empty", ["DATABASE_URL", "JWT_SECRET", "GEMINI_API_KEY"])
def test_api_refuses_to_start_with_empty_required_variable(
    env: dict[str, str], monkeypatch: pytest.MonkeyPatch, empty: str
) -> None:
    monkeypatch.setenv(empty, "")

    with pytest.raises(ValidationError):
        create_app()


def test_api_starts_with_all_required_variables(env: dict[str, str]) -> None:
    app = create_app()

    assert app.title == "LearnLoop API"
