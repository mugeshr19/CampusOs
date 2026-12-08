from __future__ import annotations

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
        except httpx.HTTPError as exc:
            raise LLMError(f"Ollama request failed: {exc}") from exc

        message = response.json().get("message", {})
        tool_calls = [
            ToolCall(
                name=call["function"]["name"],
                arguments=call["function"].get("arguments", {}),
            )
            for call in message.get("tool_calls", [])
        ]
        return LLMResponse(content=message.get("content", ""), tool_calls=tool_calls)

    async def aclose(self) -> None:
        await self._http.aclose()