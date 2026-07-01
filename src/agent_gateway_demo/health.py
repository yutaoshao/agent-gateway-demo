"""Provider health tracking."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ProviderHealth:
    failures: int = 0
    degraded: bool = False


class HealthTracker:
    """Tracks provider degradation from consecutive failures."""

    def __init__(self, *, degrade_after_failures: int) -> None:
        self._degrade_after_failures = degrade_after_failures
        self._providers: dict[str, ProviderHealth] = {}

    def is_available(self, provider_name: str) -> bool:
        return not self._health(provider_name).degraded

    def record_success(self, provider_name: str) -> None:
        self._providers[provider_name] = ProviderHealth()

    def record_failure(self, provider_name: str) -> None:
        health = self._health(provider_name)
        failures = health.failures + 1
        self._providers[provider_name] = ProviderHealth(
            failures=failures,
            degraded=failures >= self._degrade_after_failures,
        )

    def snapshot(self) -> dict[str, dict[str, int | bool]]:
        return {
            provider_name: {
                "failures": health.failures,
                "degraded": health.degraded,
            }
            for provider_name, health in self._providers.items()
        }

    def _health(self, provider_name: str) -> ProviderHealth:
        return self._providers.setdefault(provider_name, ProviderHealth())
