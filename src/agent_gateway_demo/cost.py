"""Usage and cost accounting."""

from __future__ import annotations

from dataclasses import dataclass

from agent_gateway_demo.openai_schema import Usage
from agent_gateway_demo.settings import ProviderSettings


@dataclass
class ProviderCost:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0


class CostTracker:
    """Aggregates token usage and estimated provider cost."""

    def __init__(self) -> None:
        self._providers: dict[str, ProviderCost] = {}

    def record(self, provider: ProviderSettings, usage: Usage) -> float:
        estimated_cost = (
            usage.prompt_tokens * provider.pricing_input_per_million
            + usage.completion_tokens * provider.pricing_output_per_million
        ) / 1_000_000
        provider_cost = self._providers.setdefault(provider.name, ProviderCost())
        provider_cost.prompt_tokens += usage.prompt_tokens
        provider_cost.completion_tokens += usage.completion_tokens
        provider_cost.total_tokens += usage.total_tokens
        provider_cost.estimated_cost_usd += estimated_cost
        return round(estimated_cost, 8)

    def snapshot(self) -> dict[str, dict[str, float | int]]:
        return {
            provider_name: {
                "prompt_tokens": provider_cost.prompt_tokens,
                "completion_tokens": provider_cost.completion_tokens,
                "total_tokens": provider_cost.total_tokens,
                "estimated_cost_usd": round(provider_cost.estimated_cost_usd, 8),
            }
            for provider_name, provider_cost in self._providers.items()
        }
