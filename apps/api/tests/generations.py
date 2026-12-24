"""Shared steps for the generation tests."""

from typing import Any

from fastapi.testclient import TestClient
from httpx2 import Response

from tests.fake_model import TEXT
from tests.materials import paste

STYLES = ["brief", "detailed", "simple", "study_guide"]


def new_material(client: TestClient, text: str = TEXT) -> str:
    response = paste(client, text)
    assert response.status_code == 201
    material_id: str = response.json()["id"]
    return material_id


def request_summary(
    client: TestClient, material_id: str, style: str = "brief", **extra: Any
) -> Response:
    body = {"kind": "summary", "options": {"style": style}} | extra
    return client.post(f"/materials/{material_id}/generations", json=body)


def result(client: TestClient, requested: Response) -> dict[str, Any]:
    """The generation once its background work is over."""
    assert requested.status_code == 202, requested.text
    response = client.get(f"/generations/{requested.json()['id']}")
    assert response.status_code == 200
    body: dict[str, Any] = response.json()
    return body


def material(client: TestClient, material_id: str) -> dict[str, Any]:
    body: dict[str, Any] = client.get(f"/materials/{material_id}").json()
    return body
