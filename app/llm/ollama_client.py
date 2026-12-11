from __future__ import annotations

import json
from typing import Any

import httpx

from app.core.config import settings
from app.llm.base import LLMResponse, ToolCall


class LLMError(RuntimeError):
    """Raised when the LLM provider cannot produce a usable response."""


class OllamaClient:
    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout_seconds: float | None = None,
    ) -> None:
        self._model = model or settings.ollama_model
        self._http = httpx.AsyncClient(
            base_url=(base_url or settings.ollama_base_url).rstrip("/"),
            timeout=timeout_seconds or settings.llm_timeout_seconds,
        )

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "stream": False,
        }
        if tools:
            payload["tools"] = tools

        try:
            response = await self._http.post("/api/chat", json=payload)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise LLMError(
                f"Ollama rejected the request ({exc.response.status_code}): {exc.response.text}"
            ) from exc
        except httpx.HTTPError as exc:
            raise LLMError(f"Ollama request failed: {exc}") from exc

        try:
            body = response.json()
        except ValueError as exc:
            raise LLMError(f"Ollama returned a non-JSON response: {response.text[:200]}") from exc

        message = body.get("message") or {}
        tool_calls = [self._parse_tool_call(raw) for raw in message.get("tool_calls") or []]
        return LLMResponse(content=message.get("content") or "", tool_calls=tool_calls)

    @staticmethod
    def _parse_tool_call(raw: dict[str, Any]) -> ToolCall:
        function = raw.get("function") or {}
        arguments: Any = function.get("arguments") or {}

        # Some Ollama versions return arguments as a JSON string instead of an object.
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments) if arguments.strip() else {}
            except json.JSONDecodeError as exc:
                raise LLMError(f"model produced invalid tool arguments: {arguments!r}") from exc

        return ToolCall(name=function.get("name", ""), arguments=arguments)

    async def aclose(self) -> None:
        await self._http.aclose()