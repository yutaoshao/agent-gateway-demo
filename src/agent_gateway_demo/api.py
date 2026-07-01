"""FastAPI routes for the gateway demo."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request

from agent_gateway_demo.openai_schema import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    ModelItem,
    ModelListResponse,
)
from agent_gateway_demo.skills import SkillNotFoundError

router = APIRouter()


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/v1/chat/completions", response_model=ChatCompletionResponse)
async def chat_completions(
    payload: ChatCompletionRequest,
    request: Request,
) -> ChatCompletionResponse:
    executor = request.app.state.executor
    try:
        return await executor.complete(payload)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/v1/models", response_model=ModelListResponse)
async def models(request: Request) -> ModelListResponse:
    settings = request.app.state.settings
    return ModelListResponse(
        data=[
            ModelItem(
                id=provider.model,
                owned_by=provider.name,
                tier=provider.tier,
            )
            for provider in settings.providers
        ],
    )


@router.get("/v1/gateway/status")
async def gateway_status(request: Request) -> dict[str, Any]:
    executor = request.app.state.executor
    return {"status": "ok", "gateway": executor.status()}


@router.get("/v1/skills")
async def skills(request: Request) -> dict[str, list[dict[str, str]]]:
    return {"data": request.app.state.skills.list_skills()}


@router.post("/v1/skills/{name}/invoke")
async def invoke_skill(
    name: str,
    payload: dict[str, Any],
    request: Request,
) -> dict[str, Any]:
    try:
        return request.app.state.skills.invoke(name, payload)
    except SkillNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"Unknown skill: {name}") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
