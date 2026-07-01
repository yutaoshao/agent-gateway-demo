import pytest

from agent_gateway_demo.cache import ResponseCache
from agent_gateway_demo.cost import CostTracker
from agent_gateway_demo.executor import GatewayExecutor, UpstreamError
from agent_gateway_demo.health import HealthTracker
from agent_gateway_demo.openai_schema import ChatCompletionRequest, Usage
from agent_gateway_demo.provider import ProviderResponse
from agent_gateway_demo.rate_limit import SlidingWindowRateLimiter
from agent_gateway_demo.settings import AppSettings


class ScriptedProvider:
    def __init__(
        self,
        name: str,
        responses: list[ProviderResponse | Exception],
    ) -> None:
        self.name = name
        self.calls = 0
        self._responses = responses

    async def complete(self, payload: dict[str, object]) -> ProviderResponse:
        self.calls += 1
        response = self._responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def provider(name: str, tier: str = "simple", rpm_limit: int = 60) -> dict[str, object]:
    return {
        "name": name,
        "base_url": "https://example.com/v1",
        "api_key_env": "EXAMPLE_API_KEY",
        "model": f"{name}-model",
        "tier": tier,
        "rpm_limit": rpm_limit,
        "timeout_seconds": 10,
        "pricing_input_per_million": 1.0,
        "pricing_output_per_million": 2.0,
    }


def request() -> ChatCompletionRequest:
    return ChatCompletionRequest(
        model="auto",
        messages=[{"role": "user", "content": "hello"}],
    )


def executor(
    settings: AppSettings,
    providers: dict[str, ScriptedProvider],
    cache: ResponseCache | None = None,
) -> GatewayExecutor:
    return GatewayExecutor(
        settings=settings,
        providers=providers,
        rate_limiter=SlidingWindowRateLimiter(),
        cache=cache or ResponseCache(ttl_seconds=60),
        health=HealthTracker(degrade_after_failures=1),
        costs=CostTracker(),
    )


@pytest.mark.asyncio
async def test_executor_returns_primary_provider_response() -> None:
    settings = AppSettings(providers=[provider("primary")])
    upstream = ScriptedProvider(
        "primary",
        [
            ProviderResponse(
                content="pong",
                usage=Usage(prompt_tokens=1, completion_tokens=1, total_tokens=2),
            ),
        ],
    )

    response = await executor(settings, {"primary": upstream}).complete(request())

    assert response.choices[0].message.content == "pong"
    assert response.provider == "primary"
    assert upstream.calls == 1


@pytest.mark.asyncio
async def test_executor_falls_back_after_retryable_failure() -> None:
    settings = AppSettings(
        providers=[provider("primary"), provider("fallback")],
        max_retries=0,
        degrade_after_failures=1,
    )
    primary = ScriptedProvider(
        "primary",
        [UpstreamError("bad gateway", retryable=True)],
    )
    fallback = ScriptedProvider(
        "fallback",
        [
            ProviderResponse(
                content="fallback",
                usage=Usage(prompt_tokens=1, completion_tokens=2, total_tokens=3),
            ),
        ],
    )

    response = await executor(
        settings,
        {"primary": primary, "fallback": fallback},
    ).complete(request())

    assert response.choices[0].message.content == "fallback"
    assert response.provider == "fallback"
    assert primary.calls == 1
    assert fallback.calls == 1


@pytest.mark.asyncio
async def test_executor_skips_rate_limited_provider() -> None:
    settings = AppSettings(
        providers=[provider("primary", rpm_limit=1), provider("fallback")],
    )
    primary = ScriptedProvider(
        "primary",
        [
            ProviderResponse(
                content="first",
                usage=Usage(prompt_tokens=1, completion_tokens=1, total_tokens=2),
            ),
        ],
    )
    fallback = ScriptedProvider(
        "fallback",
        [
            ProviderResponse(
                content="second",
                usage=Usage(prompt_tokens=1, completion_tokens=1, total_tokens=2),
            ),
        ],
    )
    gateway = executor(settings, {"primary": primary, "fallback": fallback})

    await gateway.complete(request())
    second_response = await gateway.complete(request())

    assert second_response.provider == "fallback"
    assert primary.calls == 1
    assert fallback.calls == 1


@pytest.mark.asyncio
async def test_executor_uses_cache_before_provider_call() -> None:
    settings = AppSettings(providers=[provider("primary")])
    upstream = ScriptedProvider(
        "primary",
        [
            ProviderResponse(
                content="cached",
                usage=Usage(prompt_tokens=1, completion_tokens=1, total_tokens=2),
            ),
        ],
    )
    gateway = executor(settings, {"primary": upstream})

    first_response = await gateway.complete(request())
    second_response = await gateway.complete(request())

    assert first_response.cached is False
    assert second_response.cached is True
    assert upstream.calls == 1
