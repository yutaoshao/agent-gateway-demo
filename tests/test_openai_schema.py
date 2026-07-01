import pytest
from pydantic import ValidationError

from agent_gateway_demo.openai_schema import (
    ChatCompletionRequest,
    Usage,
    build_chat_completion_response,
)


def test_chat_completion_request_accepts_openai_messages() -> None:
    request = ChatCompletionRequest(
        model="auto",
        messages=[
            {"role": "system", "content": "Be concise."},
            {"role": "user", "content": "hello"},
        ],
        temperature=0.2,
        max_tokens=64,
    )

    assert request.model == "auto"
    assert request.messages[1].role == "user"
    assert request.messages[1].content == "hello"


def test_chat_completion_request_rejects_streaming_for_mvp() -> None:
    with pytest.raises(ValidationError, match="streaming is not implemented"):
        ChatCompletionRequest(
            model="auto",
            messages=[{"role": "user", "content": "hello"}],
            stream=True,
        )


def test_build_chat_completion_response_matches_openai_shape() -> None:
    response = build_chat_completion_response(
        model="demo-model",
        content="pong",
        usage=Usage(prompt_tokens=2, completion_tokens=3, total_tokens=5),
    )

    assert response.object == "chat.completion"
    assert response.model == "demo-model"
    assert response.choices[0].message.role == "assistant"
    assert response.choices[0].message.content == "pong"
    assert response.usage.total_tokens == 5
