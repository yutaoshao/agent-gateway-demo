# Agent Gateway Demo

An interview-ready OpenAI-compatible multi-model API gateway demo for Agent
platform backend roles.

The project focuses on the backend capabilities described in an AI Agent API
gateway job description: unified protocol adaptation, provider routing,
retry/fallback, rate limiting, response caching, cost accounting, health status,
and lightweight Skills scheduling.

## Why This Exists

OpenBot is a larger personal AI Agent project. This standalone demo extracts the
gateway concerns into a small service that is easier to review in an interview:

- OpenAI-compatible `/v1/chat/completions`
- Multi-provider abstraction
- Automatic simple/complex routing
- Retry and fallback on retryable upstream failures
- Per-provider sliding-window rate limiting
- TTL response cache
- Token and estimated cost tracking
- Provider health degradation and recovery
- Built-in Skills registry with calculator, datetime, and text stats

No fake success path is built into runtime code. Chat completions require real
provider configuration and API keys. Tests use explicit test doubles.

## Tech Stack

- Python 3.12
- FastAPI
- Pydantic v2 and pydantic-settings
- HTTPX AsyncClient
- pytest
- Ruff
- uv

## Project Layout

```text
src/agent_gateway_demo/
├── api.py             # FastAPI routes
├── cache.py           # TTL response cache
├── cost.py            # Usage and cost accounting
├── executor.py        # Routing, cache, retry, fallback orchestration
├── health.py          # Provider health state
├── main.py            # App factory and CLI entrypoint
├── openai_schema.py   # OpenAI-compatible request/response schemas
├── provider.py        # HTTP upstream provider client
├── rate_limit.py      # Sliding-window limiter
├── routing.py         # Simple/complex route selection
├── settings.py        # Environment-backed settings
└── skills.py          # Built-in Skills registry
```

## Architecture

```mermaid
flowchart LR
    client["OpenAI SDK / HTTP Client"]
    api["FastAPI /v1 API"]
    executor["GatewayExecutor"]
    router["routing.py\nsimple / complex"]
    limiter["rate_limit.py\nsliding window"]
    cache["cache.py\nTTL cache"]
    health["health.py\nprovider health"]
    cost["cost.py\nusage & cost"]
    provider["provider.py\nOpenAI-compatible upstream"]
    skills["skills.py\nSkills registry"]

    client --> api
    api --> executor
    executor --> router
    executor --> limiter
    executor --> cache
    executor --> health
    executor --> cost
    executor --> provider
    api --> skills
```

```mermaid
sequenceDiagram
    participant Client as Client
    participant API as FastAPI route
    participant Executor as GatewayExecutor
    participant Cache as ResponseCache
    participant Provider as Upstream Provider
    participant Health as HealthTracker
    participant Cost as CostTracker

    Client->>API: POST /v1/chat/completions
    API->>Executor: ChatCompletionRequest
    Executor->>Cache: cache lookup
    alt cache hit
        Cache-->>Executor: cached response
        Executor-->>API: ChatCompletionResponse
    else cache miss
        Executor->>Provider: OpenAI-compatible request
        alt upstream success
            Provider-->>Executor: content + usage
            Executor->>Health: record success
            Executor->>Cost: record usage
            Executor->>Cache: store response
            Executor-->>API: ChatCompletionResponse
        else retryable failure
            Provider-->>Executor: timeout / 429 / 5xx
            Executor->>Health: record failure
            Executor->>Provider: retry or fallback provider
        end
    end
    API-->>Client: OpenAI-compatible JSON
```

## Setup

```bash
cd /Users/yutaoshao/Project/vibecoding/agent-gateway-demo
uv sync --extra dev
cp .env.example .env
```

Edit `.env` and set real API keys referenced by `api_key_env`.

`AGENT_GATEWAY_PROVIDERS` is a JSON array:

```json
[
  {
    "name": "primary",
    "base_url": "https://api.openai.com/v1",
    "api_key_env": "OPENAI_API_KEY",
    "model": "gpt-4.1-mini",
    "tier": "complex",
    "rpm_limit": 60,
    "timeout_seconds": 30,
    "pricing_input_per_million": 0.4,
    "pricing_output_per_million": 1.6
  }
]
```

## Run

```bash
uv run agent-gateway-demo
```

The service listens on `http://127.0.0.1:8000`.

Interactive API docs are available at:

```text
http://127.0.0.1:8000/docs
```

## API Examples

Health:

```bash
curl http://127.0.0.1:8000/health
```

List models:

```bash
curl http://127.0.0.1:8000/v1/models
```

Chat completions:

```bash
curl http://127.0.0.1:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "auto",
    "messages": [
      {"role": "user", "content": "Explain retry and fallback in one sentence."}
    ],
    "temperature": 0.2
  }'
```

Gateway status:

```bash
curl http://127.0.0.1:8000/v1/gateway/status
```

Skills:

```bash
curl http://127.0.0.1:8000/v1/skills

curl http://127.0.0.1:8000/v1/skills/calculator/invoke \
  -H 'Content-Type: application/json' \
  -d '{"expression": "2 * (3 + 4)"}'
```

## Design Notes

The gateway intentionally keeps each concern isolated:

- `routing.py` decides the preferred route tier.
- `rate_limit.py` owns request admission.
- `cache.py` owns deterministic TTL caching.
- `health.py` owns provider degradation state.
- `cost.py` owns usage and cost accounting.
- `executor.py` composes the full request pipeline.

This mirrors production gateway architecture while staying small enough to read
quickly during an interview.

## Verification

```bash
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
```

Current test suite covers settings, OpenAI schemas, routing, rate limiting,
caching, health tracking, cost tracking, retry/fallback execution, Skills, and
FastAPI routes.
