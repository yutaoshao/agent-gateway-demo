from agent_gateway_demo.health import HealthTracker


def test_health_tracker_degrades_after_consecutive_failures() -> None:
    tracker = HealthTracker(degrade_after_failures=2)

    tracker.record_failure("primary")
    assert tracker.is_available("primary")

    tracker.record_failure("primary")
    assert not tracker.is_available("primary")


def test_health_tracker_recovers_on_success() -> None:
    tracker = HealthTracker(degrade_after_failures=1)

    tracker.record_failure("primary")
    tracker.record_success("primary")

    assert tracker.is_available("primary")
    assert tracker.snapshot()["primary"]["failures"] == 0
