# Agent Gateway Demo

一个面向 Agent 平台后端的 OpenAI-compatible 多模型 API 网关 Demo。

这个项目聚焦 AI Agent API 网关的核心后端能力：统一协议适配、Provider 路由、
Retry/Fallback、限流、响应缓存、成本统计、健康状态，以及轻量级 Skills 调度。

## 为什么做这个项目

OpenBot 是一个更完整的个人 AI Agent 项目。这个独立 Demo 把其中的网关能力抽出来，
做成一个更容易审阅和运行的小型服务：

- OpenAI-compatible `/v1/chat/completions`
- 多 Provider 抽象
- simple/complex 自动路由
- 上游可重试失败后的 retry 和 fallback
- 按 Provider 维度的滑动窗口限流
- TTL 响应缓存
- token 用量和估算成本统计
- Provider 健康降级与恢复
- 内置 Skills registry：calculator、datetime、text_stats

运行时代码没有内置假成功路径。聊天补全接口需要真实 Provider 配置和 API key。
测试里使用的是显式测试替身。

## 技术栈

- Python 3.12
- FastAPI
- Pydantic v2 和 pydantic-settings
- HTTPX AsyncClient
- pytest
- Ruff
- uv

## 项目结构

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

## 架构图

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

## 安装

```bash
git clone git@github.com:yutaoshao/agent-gateway-demo.git
cd agent-gateway-demo
uv sync --extra dev
cp .env.example .env
```

编辑 `.env`，把 `api_key_env` 指向的环境变量配置成真实 API key。

`AGENT_GATEWAY_PROVIDERS` 是一个 JSON 数组：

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

## 运行

```bash
uv run agent-gateway-demo
```

服务默认监听：

```text
http://127.0.0.1:8000
```

交互式 API 文档：

```text
http://127.0.0.1:8000/docs
```

## API 示例

健康检查：

```bash
curl http://127.0.0.1:8000/health
```

查看模型：

```bash
curl http://127.0.0.1:8000/v1/models
```

聊天补全：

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

网关状态：

```bash
curl http://127.0.0.1:8000/v1/gateway/status
```

Skills：

```bash
curl http://127.0.0.1:8000/v1/skills

curl http://127.0.0.1:8000/v1/skills/calculator/invoke \
  -H 'Content-Type: application/json' \
  -d '{"expression": "2 * (3 + 4)"}'
```

## 设计说明

这个网关刻意把不同职责拆开：

- `routing.py` 决定请求优先走 simple 还是 complex 路由。
- `rate_limit.py` 负责请求准入和限流。
- `cache.py` 负责确定性的 TTL 缓存。
- `health.py` 负责 Provider 健康降级状态。
- `cost.py` 负责 usage 和成本统计。
- `executor.py` 组合完整请求链路。

这种结构接近生产网关的职责拆分，同时保持项目足够小，方便快速阅读和理解。

## 验证

```bash
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
```

当前测试覆盖 settings、OpenAI schemas、routing、rate limiting、caching、health
tracking、cost tracking、retry/fallback execution、Skills 和 FastAPI routes。
