"""Request classification and provider routing."""

from __future__ import annotations

from dataclasses import dataclass

from agent_gateway_demo.settings import ProviderSettings, RouteTier

COMPLEX_KEYWORDS = {
    "agent",
    "architecture",
    "fallback",
    "monitoring",
    "multi-step",
    "route",
    "tool",
    "workflow",
}
SIMPLE_MESSAGE_CHAR_LIMIT = 120


@dataclass(frozen=True)
class RouteRequest:
    """Inputs used to select a route tier."""

    model: str
    messages: list[str]


def select_route_tier(request: RouteRequest) -> RouteTier:
    """Classify the request as simple or complex."""
    if request.model in {"simple", "complex"}:
        return request.model

    combined_text = " ".join(request.messages).lower()
    if len(combined_text) > SIMPLE_MESSAGE_CHAR_LIMIT:
        return "complex"
    if any(keyword in combined_text for keyword in COMPLEX_KEYWORDS):
        return "complex"
    return "simple"


def ordered_providers(
    providers: list[ProviderSettings],
    route_tier: RouteTier,
) -> list[ProviderSettings]:
    """Return preferred providers first for a route tier."""
    matching = [provider for provider in providers if provider.tier == route_tier]
    others = [provider for provider in providers if provider.tier != route_tier]
    return matching + others
