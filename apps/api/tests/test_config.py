"""La API se niega a arrancar si falta una variable de entorno obligatoria."""

import pytest
from pydantic import ValidationError


@pytest.mark.parametrize("variable", ["DATABASE_URL", "JWT_SECRET"])
def test_la_api_no_arranca_sin_variable_obligatoria(
    monkeypatch: pytest.MonkeyPatch, variable: str
) -> None:
    from app.main import create_app

    monkeypatch.delenv(variable, raising=False)

    with pytest.raises(ValidationError) as exc_info:
        create_app()

    # El error nombra la variable que falta.
    assert variable.lower() in str(exc_info.value).lower()
