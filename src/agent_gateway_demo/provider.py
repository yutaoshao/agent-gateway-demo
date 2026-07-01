"""OpenAI-compatible upstream provider clients."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Protocol

import httpx

from agent_gateway_demo.openai_schema import Usage
from agent_gateway_demo.settings import ProviderSettings


@dataclass(frozen=True)
class ProviderResponse:
    """Normalized response returned by an upstream provider."""

    content: str
    usage: Usage


class CompletionProvider(Protocol):
    """Provider contract used by the gateway executor."""

    name: str

    async def complete(self, payload: dict[str, object]) -> ProviderResponse:
        """Return one non-streaming chat completion."""


class HttpOpenAIProvider:
    """HTTP client for OpenAI-compatible chat completion APIs."""

    def __init__(self, settings: ProviderSettings, client: httpx.AsyncClient) -> None:
        self.name = settings.name
        self._settings = settings
        self._client = client

    async def complete(self, payload: dict[str, object]) -> ProviderResponse:
        api_key = os.getenv(self._settings.api_key_env)
        if not api_key:
            raise RuntimeError(
                f"Missing API key environment variable: {self._settings.api_key_env}",
            )
        response = await self._client.post(
            f"{self._settings.base_url}/chat/completions",
            json=payload,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=self._settings.timeout_seconds,
        )
        response.raise_for_status()
        body = response.json()
        return _parse_provider_response(body)


def _parse_provider_response(body: dict[str, object]) -> ProviderResponse:
    choices = body.get("choices")
    if not isinstance(choices, list) or not choices:
        raise RuntimeError("Upstream response did not include choices")
    first_choice = choices[0]
    if not isinstance(first_choice, dict):
        raise RuntimeError("Upstream response choice is not an object")
    message = first_choice.get("message")
    if not isinstance(message, dict):
        raise RuntimeError("Upstream response choice did not include message")
    content = message.get("content")
    if not isinstance(content, str):
        raise RuntimeError("Upstream response message content is not a string")

    usage_body = body.get("usage")
    usage = _parse_usage(usage_body if isinstance(usage_body, dict) else {})
    return ProviderResponse(content=content, usage=usage)


def _parse_usage(usage_body: dict[str, object]) -> Usage:
    prompt_tokens = _int_field(usage_body, "prompt_tokens")
    completion_tokens = _int_field(usage_body, "completion_tokens")
    total_tokens = _int_field(
        usage_body,
        "total_tokens",
        default=prompt_tokens + completion_tokens,
    )
    return Usage(
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
    )


def _int_field(
    values: dict[str, object],
    field_name: str,
    *,
    default: int = 0,
) -> int:
    value = values.get(field_name, default)
    if isinstance(value, int):
        return value
    return default


def build_http_providers(
    settings: list[ProviderSettings],
    client: httpx.AsyncClient,
) -> dict[str, CompletionProvider]:
    """Create HTTP providers keyed by provider name."""
    return {
        provider.name: HttpOpenAIProvider(provider, client) for provider in settings
    }
