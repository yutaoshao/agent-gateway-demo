from agent_gateway_demo.cache import ResponseCache


def test_response_cache_returns_unexpired_entry() -> None:
    cache = ResponseCache(ttl_seconds=60)

    cache.set("key", {"content": "pong"}, now=100.0)

    assert cache.get("key", now=120.0) == {"content": "pong"}


def test_response_cache_evicts_expired_entry() -> None:
    cache = ResponseCache(ttl_seconds=10)

    cache.set("key", {"content": "pong"}, now=100.0)

    assert cache.get("key", now=111.0) is None
