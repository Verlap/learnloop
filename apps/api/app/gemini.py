import httpx2
from pydantic import BaseModel


class GeminiModel:
    def __init__(
        self, api_key: str, model: str, transport: httpx2.BaseTransport | None = None
    ) -> None:
        pass

    def generate[T: BaseModel](self, *, instructions: str, content: str, schema: type[T]) -> T:
        raise NotImplementedError
