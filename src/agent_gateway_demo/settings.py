"""Environment-backed settings for the gateway demo."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

RouteTier = Literal["simple", "complex"]


class ProviderSettings(BaseModel):
    """Configuration for one OpenAI-compatible upstream provider."""

    name: str = Field(min_length=1)
    base_url: str = Field(min_length=1)
    api_key_env: str = Field(min_length=1)
    model: str = Field(min_length=1)
    tier: RouteTier = "complex"
    rpm_limit: int = Field(default=60, gt=0)
    timeout_seconds: float = Field(default=30.0, gt=0)
    pricing_input_per_million: float = Field(default=0.0, ge=0)
    pricing_output_per_million: float = Field(default=0.0, ge=0)

    @field_validator("base_url")
    @classmethod
    def normalize_base_url(cls, value: str) -> str:
        return value.rstrip("/")


class AppSettings(BaseSettings):
    """Runtime settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_prefix="AGENT_GATEWAY_",
        env_file=".env",
        env_nested_delimiter="__",
        extra="ignore",
    )

    providers: list[ProviderSettings] = Field(min_length=1)
    cache_ttl_seconds: int = Field(default=60, ge=0)
    max_retries: int = Field(default=2, ge=0)
    degrade_after_failures: int = Field(default=2, gt=0)

    @model_validator(mode="after")
    def validate_unique_provider_names(self) -> AppSettings:
        provider_names = [provider.name for provider in self.providers]
        if len(provider_names) != len(set(provider_names)):
            raise ValueError("provider names must be unique")
        return self

    def provider_by_name(self, name: str) -> ProviderSettings:
        for provider in self.providers:
            if provider.name == name:
                return provider
        raise KeyError(name)
