"""OpenAI-compatible request and response schemas."""

from __future__ import annotations

import time
import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

MessageRole = Literal["system", "user", "assistant", "tool"]


class ChatMessage(BaseModel):
    """Chat message accepted by the OpenAI-compatible endpoint."""

    role: MessageRole
    content: str = Field(min_length=1)


class ChatCompletionRequest(BaseModel):
    """Subset of the OpenAI Chat Completions request shape."""

    model_config = ConfigDict(extra="allow")

    model: str = Field(min_length=1)
    messages: list[ChatMessage] = Field(min_length=1)
    temperature: float | None = Field(default=None, ge=0, le=2)
    max_tokens: int | None = Field(default=None, gt=0)
    stream: bool = False

    @field_validator("stream")
    @classmethod
    def reject_streaming(cls, value: bool) -> bool:
        if value:
            raise ValueError("streaming is not implemented in this MVP")
        return value

    def provider_payload(self, model: str) -> dict[str, object]:
        payload: dict[str, object] = {
            "model": model,
            "messages": [message.model_dump() for message in self.messages],
            "stream": False,
        }
        if self.temperature is not None:
            payload["temperature"] = self.temperature
        if self.max_tokens is not None:
            payload["max_tokens"] = self.max_tokens
        return payload


class Usage(BaseModel):
    """Token usage fields used by OpenAI Chat Completions."""

    prompt_tokens: int = Field(ge=0)
    completion_tokens: int = Field(ge=0)
    total_tokens: int = Field(ge=0)


class ChatCompletionChoiceMessage(BaseModel):
    """Assistant message inside a completion choice."""

    role: Literal["assistant"] = "assistant"
    content: str


class ChatCompletionChoice(BaseModel):
    """Single completion choice."""

    index: int = 0
    message: ChatCompletionChoiceMessage
    finish_reason: str = "stop"


class ChatCompletionResponse(BaseModel):
    """OpenAI-compatible chat completion response."""

    id: str
    object: Literal["chat.completion"] = "chat.completion"
    created: int
    model: str
    choices: list[ChatCompletionChoice]
    usage: Usage
    provider: str | None = None
    cached: bool = False
    route: str | None = None


class ModelItem(BaseModel):
    """Model item returned by ``GET /v1/models``."""

    id: str
    object: Literal["model"] = "model"
    owned_by: str
    tier: str


class ModelListResponse(BaseModel):
    """OpenAI-compatible model list response."""

    object: Literal["list"] = "list"
    data: list[ModelItem]


def build_chat_completion_response(
    *,
    model: str,
    content: str,
    usage: Usage,
    provider: str | None = None,
    cached: bool = False,
    route: str | None = None,
) -> ChatCompletionResponse:
    """Build a minimal OpenAI-compatible completion response."""
    return ChatCompletionResponse(
        id=f"chatcmpl-{uuid.uuid4().hex}",
        created=int(time.time()),
        model=model,
        choices=[
            ChatCompletionChoice(
                message=ChatCompletionChoiceMessage(content=content),
            ),
        ],
        usage=usage,
        provider=provider,
        cached=cached,
        route=route,
    )
