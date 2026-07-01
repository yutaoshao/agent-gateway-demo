from fastapi.testclient import TestClient

from agent_gateway_demo.main import create_app
from agent_gateway_demo.openai_schema import Usage, build_chat_completion_response
from agent_gateway_demo.settings import AppSettings
from agent_gateway_demo.skills import create_skill_registry


class StubExecutor:
    async def complete(self, request):
        return build_chat_completion_response(
            model="primary-model",
            content=f"echo: {request.messages[-1].content}",
            usage=Usage(prompt_tokens=1, completion_tokens=2, total_tokens=3),
            provider="primary",
            route="simple",
        )

    def status(self):
        return {"health": {}, "costs": {}}


def provider(name: str) -> dict[str, object]:
    return {
        "name": name,
        "base_url": "https://example.com/v1",
        "api_key_env": "EXAMPLE_API_KEY",
        "model": f"{name}-model",
        "tier": "simple",
        "rpm_limit": 60,
        "timeout_seconds": 10,
        "pricing_input_per_million": 1.0,
        "pricing_output_per_million": 2.0,
    }


def client() -> TestClient:
    app = create_app(
        settings=AppSettings(providers=[provider("primary")]),
        executor=StubExecutor(),
        skills=create_skill_registry(),
    )
    return TestClient(app)


def test_health_route() -> None:
    response = client().get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_chat_completions_route() -> None:
    response = client().post(
        "/v1/chat/completions",
        json={"model": "auto", "messages": [{"role": "user", "content": "hello"}]},
    )

    body = response.json()
    assert response.status_code == 200
    assert body["object"] == "chat.completion"
    assert body["choices"][0]["message"]["content"] == "echo: hello"
    assert body["provider"] == "primary"


def test_models_route_lists_configured_providers() -> None:
    response = client().get("/v1/models")

    body = response.json()
    assert response.status_code == 200
    assert body["object"] == "list"
    assert body["data"][0]["id"] == "primary-model"


def test_gateway_status_route() -> None:
    response = client().get("/v1/gateway/status")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_skills_routes() -> None:
    api = client()

    listed = api.get("/v1/skills")
    invoked = api.post(
        "/v1/skills/calculator/invoke",
        json={"expression": "1 + 2"},
    )

    assert listed.status_code == 200
    assert invoked.status_code == 200
    assert invoked.json()["result"] == 3
