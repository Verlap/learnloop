"""Print the OpenAPI schema: `uv run python -m app.openapi > openapi.json`.

The web generates its types from that file, and CI fails if either one is stale.
"""

import json
import sys

from app.main import create_app
from app.settings import Settings

# The schema does not depend on configuration; these placeholders are never used to connect.
_PLACEHOLDER = Settings(
    database_url="postgresql+psycopg://openapi@localhost/openapi",
    jwt_secret="openapi",  # noqa: S106
    gemini_api_key="openapi",
)


def main() -> None:
    schema = create_app(_PLACEHOLDER).openapi()
    sys.stdout.write(json.dumps(schema, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
