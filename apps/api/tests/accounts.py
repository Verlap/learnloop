"""Shared steps for the account tests."""

from typing import Any

from fastapi.testclient import TestClient
from httpx2 import Response

COOKIE = "session"
EMAIL = "ana@example.com"
PASSWORD = "correct horse battery"


def register(client: TestClient, **overrides: Any) -> Response:
    body = {"name": "Ana", "email": EMAIL, "password": PASSWORD} | overrides
    return client.post("/auth/register", json=body)


def login(client: TestClient, email: str = EMAIL, password: str = PASSWORD) -> Response:
    return client.post("/auth/login", json={"email": email, "password": password})
