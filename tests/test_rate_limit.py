from agent_gateway_demo.rate_limit import SlidingWindowRateLimiter


def test_rate_limiter_blocks_after_provider_limit() -> None:
    limiter = SlidingWindowRateLimiter(window_seconds=60)

    assert limiter.allow("primary", limit=2, now=100.0)
    assert limiter.allow("primary", limit=2, now=101.0)
    assert not limiter.allow("primary", limit=2, now=102.0)


def test_rate_limiter_expires_old_events() -> None:
    limiter = SlidingWindowRateLimiter(window_seconds=60)

    assert limiter.allow("primary", limit=1, now=100.0)
    assert limiter.allow("primary", limit=1, now=161.0)
