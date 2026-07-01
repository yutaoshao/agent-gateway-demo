import pytest
from pydantic import ValidationError

from agent_gateway_demo.settings import AppSettings, ProviderSettings


def provider(name: str, tier: str = "simple") -> dict[str, object]:
    return {
        "name": name,
        "base_url": "https://example.com/v1",
        "api_key_env": "EXAMPLE_API_KEY",
        "model": f"{name}-model",
        "tier": tier,
        "rpm_limit": 60,
        "timeout_seconds": 10,
        "pricing_input_per_million": 0.1,
        "pricing_output_per_million": 0.2,
    }


def test_provider_settings_normalizes_base_url() -> None:
    settings = ProviderSettings(
        **provider("primary") | {"base_url": "https://x.test/v1/"}
    )

    assert str(settings.base_url) == "https://x.test/v1"


def test_app_settings_rejects_duplicate_provider_names() -> None:
    with pytest.raises(ValidationError, match="provider names must be unique"):
        AppSettings(providers=[provider("primary"), provider("primary")])


def test_app_settings_requires_at_least_one_provider() -> None:
    with pytest.raises(ValidationError):
        AppSettings(providers=[])


def test_app_settings_selects_named_provider() -> None:
    settings = AppSettings(
        providers=[
            provider("cheap", "simple"),
            provider("smart", "complex"),
        ],
    )

    assert settings.provider_by_name("smart").model == "smart-model"
