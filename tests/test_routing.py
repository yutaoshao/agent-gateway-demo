from agent_gateway_demo.routing import RouteRequest, select_route_tier


def test_select_route_tier_uses_simple_for_short_plain_requests() -> None:
    request = RouteRequest(model="auto", messages=["What is 2+2?"])

    assert select_route_tier(request) == "simple"


def test_select_route_tier_uses_complex_for_long_or_agentic_requests() -> None:
    request = RouteRequest(
        model="auto",
        messages=[
            "Plan a multi-step tool calling workflow with fallback and monitoring.",
        ],
    )

    assert select_route_tier(request) == "complex"


def test_select_route_tier_respects_explicit_model_tier() -> None:
    request = RouteRequest(model="complex", messages=["short"])

    assert select_route_tier(request) == "complex"
