"""Escribe el esquema OpenAPI de la API en packages/api-types/openapi.json.

Uso (desde apps/api): uv run python -m scripts.export_openapi
"""

import json
import os
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[3] / "packages" / "api-types" / "openapi.json"


def main() -> None:
    # create_app exige estas variables; para exportar el esquema no se conecta a nada.
    os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://openapi:openapi@localhost/openapi")
    os.environ.setdefault("JWT_SECRET", "solo-para-exportar-el-esquema")

    from app.main import create_app

    schema = create_app().openapi()
    OUTPUT.write_text(json.dumps(schema, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Esquema OpenAPI escrito en {OUTPUT}")


if __name__ == "__main__":
    main()
