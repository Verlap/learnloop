"""The Gemini client, against a stand-in for its server: nothing leaves the computer."""

import json
from collections.abc import Callable

import httpx2
import pytest
from pydantic import BaseModel

from app.gemini import GeminiModel
from app.llm import ModelError


class Answer(BaseModel):
    text: str


class Server:
    def __init__(self, respond: Callable[[httpx2.Request], httpx2.Response]) -> None:
        self.requests: list[httpx2.Request] = []
        self._respond = respond

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        return self._respond(request)


def reply(text: str) -> Callable[[httpx2.Request], httpx2.Response]:
    body = {
        "candidates": [
            {"content": {"role": "model", "parts": [{"text": text}]}, "finishReason": "STOP"}
        ]
    }
    return lambda _request: httpx2.Response(200, json=body)


def timeout(request: httpx2.Request) -> httpx2.Response:
    raise httpx2.ReadTimeout("Too slow", request=request)


def ask(server: Server) -> Answer:
    model = GeminiModel("fake-key", "gemini-test", transport=httpx2.MockTransport(server))
    return model.generate(instructions="Summarize.", content="The material", schema=Answer)


def test_asks_with_instructions_apart_a_schema_and_no_tools() -> None:
    server = Server(reply('{"text": "Hello"}'))

    assert ask(server) == Answer(text="Hello")

    [request] = server.requests
    assert "gemini-test:generateContent" in str(request.url)
    body = json.loads(request.content)
    assert "Summarize." in json.dumps(body["systemInstruction"])
    assert "Summarize." not in json.dumps(body["contents"])
    assert "The material" in json.dumps(body["contents"])
    config = body["generationConfig"]
    assert config["responseMimeType"] == "application/json"
    assert config["responseJsonSchema"]["properties"]["text"]["type"] == "string"
    assert "tools" not in body
    assert request.extensions["timeout"]["read"] == 60


def test_asks_for_little_thinking_to_answer_in_time() -> None:
    server = Server(reply('{"text": "Hello"}'))

    ask(server)

    thinking = json.loads(server.requests[0].content)["generationConfig"]["thinkingConfig"]
    # Google's APIs take both spellings, and which one is sent depends on the SDK.
    assert (thinking.get("thinkingLevel") or thinking.get("thinking_level")) == "LOW"


@pytest.mark.parametrize(
    "respond",
    [
        pytest.param(timeout, id="timeout"),
        pytest.param(lambda _: httpx2.Response(500, json={}), id="server error"),
        pytest.param(lambda _: httpx2.Response(429, json={}), id="out of quota"),
        pytest.param(reply('{"text": "Hel'), id="cut answer"),
        pytest.param(reply('{"other": 1}'), id="another schema"),
        pytest.param(lambda _: httpx2.Response(200, json={}), id="blocked answer"),
    ],
)
def test_failures_are_model_errors_after_a_single_request(
    respond: Callable[[httpx2.Request], httpx2.Response],
) -> None:
    server = Server(respond)

    with pytest.raises(ModelError):
        ask(server)

    assert len(server.requests) == 1


@pytest.mark.parametrize(
    ("status", "name", "temporary"),
    [
        (503, "UNAVAILABLE", True),
        (504, "DEADLINE_EXCEEDED", True),
        (429, "RESOURCE_EXHAUSTED", True),
        (400, "INVALID_ARGUMENT", False),
    ],
)
def test_the_error_says_what_happened_and_whether_waiting_helps(
    status: int, name: str, temporary: bool
) -> None:
    body = {"error": {"code": status, "status": name, "message": "Details"}}
    server = Server(lambda _: httpx2.Response(status, json=body))

    with pytest.raises(ModelError, match=f"{status} {name}") as excinfo:
        ask(server)

    assert excinfo.value.temporary is temporary
