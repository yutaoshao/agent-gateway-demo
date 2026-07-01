"""Application factory and CLI entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

import httpx
import uvicorn
from fastapi import FastAPI

from agent_gateway_demo.api import router
from agent_gateway_demo.cache import ResponseCache
from agent_gateway_demo.cost import CostTracker
from agent_gateway_demo.executor import GatewayExecutor
from agent_gateway_demo.health import HealthTracker
from agent_gateway_demo.provider import build_http_providers
from agent_gateway_demo.rate_limit import SlidingWindowRateLimiter
from agent_gateway_demo.settings import AppSettings
from agent_gateway_demo.skills import SkillRegistry, create_skill_registry


def create_app(
    *,
    settings: AppSettings | None = None,
    executor: Any | None = None,
    skills: SkillRegistry | None = None,
) -> FastAPI:
    """Create the FastAPI app with injectable runtime services."""
    app_settings = settings or AppSettings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        http_client = httpx.AsyncClient()
        app.state.http_client = http_client
        if executor is None:
            providers = build_http_providers(app_settings.providers, http_client)
            app.state.executor = GatewayExecutor(
                settings=app_settings,
                providers=providers,
                rate_limiter=SlidingWindowRateLimiter(),
                cache=ResponseCache(ttl_seconds=app_settings.cache_ttl_seconds),
                health=HealthTracker(
                    degrade_after_failures=app_settings.degrade_after_failures,
                ),
                costs=CostTracker(),
            )
        yield
        await http_client.aclose()

    app = FastAPI(
        title="Agent Gateway Demo",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.state.settings = app_settings
    app.state.executor = executor
    app.state.skills = skills or create_skill_registry()
    app.include_router(router)
    return app


def run() -> None:
    """Run the demo app locally."""
    uvicorn.run(create_app(), host="127.0.0.1", port=8000)
