"""Gateway execution pipeline with routing, cache, retry, and fallback."""

from __future__ import annotations

from dataclasses import dataclass

import httpx

from agent_gateway_demo.cache import ResponseCache, cache_key
from agent_gateway_demo.cost import CostTracker
from agent_gateway_demo.health import HealthTracker
from agent_gateway_demo.openai_schema import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    build_chat_completion_response,
)
from agent_gateway_demo.provider import CompletionProvider
from agent_gateway_demo.rate_limit import SlidingWindowRateLimiter
from agent_gateway_demo.routing import (
    RouteRequest,
    ordered_providers,
    select_route_tier,
)
from agent_gateway_demo.settings import AppSettings


@dataclass(frozen=True)
class UpstreamError(Exception):
    """Explicit upstream failure with retry metadata."""

    message: str
    retryable: bool = True

    def __str__(self) -> str:
        return self.message


class GatewayExecutor:
    """Coordinates the complete chat-completion gateway flow."""

    def __init__(
        self,
        *,
        settings: AppSettings,
        providers: dict[str, CompletionProvider],
        rate_limiter: SlidingWindowRateLimiter,
        cache: ResponseCache,
        health: HealthTracker,
        costs: CostTracker,
    ) -> None:
        self._settings = settings
        self._providers = providers
        self._rate_limiter = rate_limiter
        self._cache = cache
        self._health = health
        self._costs = costs

    async def complete(self, request: ChatCompletionRequest) -> ChatCompletionResponse:
        route_tier = select_route_tier(
            RouteRequest(
                model=request.model,
                messages=[message.content for message in request.messages],
            ),
        )
        providers = ordered_providers(self._settings.providers, route_tier)
        last_error: Exception | None = None

        for provider_settings in providers:
            if not self._health.is_available(provider_settings.name):
                continue
            if not self._rate_limiter.allow(
                provider_settings.name,
                limit=provider_settings.rpm_limit,
            ):
                continue

            payload = request.provider_payload(provider_settings.model)
            payload_key = cache_key(
                {
                    "provider": provider_settings.name,
                    "payload": payload,
                    "route_tier": route_tier,
                },
            )
            cached = self._cache.get(payload_key)
            if cached is not None:
                return _cached_response(cached)

            provider = self._providers[provider_settings.name]
            try:
                response = await self._call_with_retries(provider, payload)
            except Exception as exc:
                last_error = exc
                self._health.record_failure(provider_settings.name)
                continue

            self._health.record_success(provider_settings.name)
            self._costs.record(provider_settings, response.usage)
            completion = build_chat_completion_response(
                model=provider_settings.model,
                content=response.content,
                usage=response.usage,
                provider=provider_settings.name,
                route=route_tier,
            )
            self._cache.set(payload_key, completion.model_dump())
            return completion

        if last_error is not None:
            message = f"All providers failed. Last error: {last_error}"
            raise RuntimeError(message) from last_error
        raise RuntimeError("No available providers for this request")

    def status(self) -> dict[str, object]:
        return {
            "providers": [
                provider.model_dump() for provider in self._settings.providers
            ],
            "health": self._health.snapshot(),
            "rate_limits": self._rate_limiter.snapshot(),
            "cache": self._cache.snapshot(),
            "costs": self._costs.snapshot(),
        }

    async def _call_with_retries(
        self,
        provider: CompletionProvider,
        payload: dict[str, object],
    ):
        attempts = self._settings.max_retries + 1
        for attempt in range(attempts):
            try:
                return await provider.complete(payload)
            except Exception as exc:
                if attempt == attempts - 1 or not _retryable(exc):
                    raise
        raise RuntimeError("unreachable retry state")


def _cached_response(values: dict[str, object]) -> ChatCompletionResponse:
    response = ChatCompletionResponse.model_validate(values)
    return response.model_copy(update={"cached": True})


def _retryable(exc: Exception) -> bool:
    if isinstance(exc, UpstreamError):
        return exc.retryable
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in {429, 500, 502, 503, 504}
    return isinstance(exc, httpx.TimeoutException | httpx.TransportError)
