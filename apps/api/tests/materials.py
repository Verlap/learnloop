"""Shared steps for the material tests."""

from typing import Any

from fastapi.testclient import TestClient
from httpx2 import Response


def upload(client: TestClient, name: str, content: bytes) -> Response:
    return client.post("/materials", files={"file": (name, content)})


def paste(client: TestClient, text: str, title: str = "Notes") -> Response:
    return client.post("/materials", json={"title": title, "text": text})


def detail(client: TestClient, created: Response) -> dict[str, Any]:
    assert created.status_code == 201, created.text
    response = client.get(f"/materials/{created.json()['id']}")
    assert response.status_code == 200
    body: dict[str, Any] = response.json()
    return body


def texts(client: TestClient, created: Response) -> list[str]:
    sections = detail(client, created)["sections"]
    assert [section["position"] for section in sections] == list(range(len(sections)))
    return [section["text"] for section in sections]
