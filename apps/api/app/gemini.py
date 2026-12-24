import httpx2
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, ValidationError

from app.llm import MAX_CALL_SECONDS, ModelError


class GeminiModel:
    """Gemini with structured output. It has no tools: it can only answer with the schema."""

    def __init__(
        self, api_key: str, model: str, transport: httpx2.BaseTransport | None = None
    ) -> None:
        self._model = model
        # No retry options: the SDK makes one request, and the caller decides whether to repeat.
        self._client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=MAX_CALL_SECONDS * 1000,
                httpx_client=httpx2.Client(transport=transport) if transport else None,
            ),
        )

    def generate[T: BaseModel](self, *, instructions: str, content: str, schema: type[T]) -> T:
        try:
            response = self._client.models.generate_content(
                model=self._model,
                contents=content,
                config=types.GenerateContentConfig(
                    system_instruction=instructions,
                    response_mime_type="application/json",
                    response_json_schema=schema.model_json_schema(),
                    # Being faithful and complete matters more than being quick, but thinking even
                    # more could pass the time limit.
                    thinking_config=types.ThinkingConfig(thinking_level=types.ThinkingLevel.MEDIUM),
                ),
            )
            return schema.model_validate_json(response.text or "")
        except errors.APIError as exc:
            # Only the code and its name: the details could repeat part of the material.
            raise ModelError(
                f"Gemini failed: {exc.code} {exc.status}",
                temporary=exc.code == 429 or exc.code >= 500,
            ) from exc
        except httpx2.HTTPError as exc:
            raise ModelError(f"Gemini failed: {type(exc).__name__}", temporary=True) from exc
        except ValidationError as exc:
            raise ModelError("Gemini answered something that does not match the schema") from exc
