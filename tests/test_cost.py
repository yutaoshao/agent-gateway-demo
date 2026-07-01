from agent_gateway_demo.cost import CostTracker
from agent_gateway_demo.openai_schema import Usage
from agent_gateway_demo.settings import ProviderSettings


def test_cost_tracker_records_usage_and_cost() -> None:
    provider = ProviderSettings(
        name="primary",
        base_url="https://example.com/v1",
        api_key_env="EXAMPLE_API_KEY",
        model="demo",
        pricing_input_per_million=1.0,
        pricing_output_per_million=2.0,
    )
    tracker = CostTracker()

    tracker.record(
        provider,
        Usage(prompt_tokens=1000, completion_tokens=500, total_tokens=1500),
    )

    snapshot = tracker.snapshot()["primary"]
    assert snapshot["prompt_tokens"] == 1000
    assert snapshot["completion_tokens"] == 500
    assert snapshot["estimated_cost_usd"] == 0.002
