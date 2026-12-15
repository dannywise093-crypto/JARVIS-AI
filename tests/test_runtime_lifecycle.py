import pytest

from jarvis.runtime.lifecycle import RuntimeLifecycle, RuntimeState


def test_lifecycle_start_and_stop_are_idempotent():
    calls = []
    runtime = RuntimeLifecycle(
        "primary", "linux", "0.1",
        on_start=lambda: calls.append("start"),
        on_stop=lambda: calls.append("stop"),
    )
    assert runtime.snapshot().state is RuntimeState.STOPPED
    assert runtime.start().state is RuntimeState.RUNNING
    assert runtime.start().state is RuntimeState.RUNNING
    assert runtime.stop().state is RuntimeState.STOPPED
    assert runtime.stop().state is RuntimeState.STOPPED
    assert calls == ["start", "stop"]


def test_failed_start_is_reported_and_can_be_stopped():
    def fail():
        raise OSError("host unavailable")

    runtime = RuntimeLifecycle("primary", "windows", "0.1", on_start=fail)
    with pytest.raises(OSError):
        runtime.start()
    snapshot = runtime.snapshot()
    assert snapshot.state is RuntimeState.FAILED
    assert "host unavailable" in snapshot.detail
    assert runtime.stop().state is RuntimeState.STOPPED


def test_degraded_state_can_recover_or_stop():
    runtime = RuntimeLifecycle("primary", "macos", "0.1")
    runtime.start()
    assert runtime.mark_degraded("adapter heartbeat missed").state is RuntimeState.DEGRADED
    assert runtime.start().state is RuntimeState.DEGRADED
    assert runtime.stop().state is RuntimeState.STOPPED


def test_invalid_transition_is_rejected():
    runtime = RuntimeLifecycle("primary", "server", "0.1")
    with pytest.raises(ValueError, match="Invalid runtime transition"):
        runtime.mark_degraded("not started")


def test_snapshot_is_structured_and_platform_neutral():
    snapshot = RuntimeLifecycle("edge-1", "iot", "1.2.3").snapshot().as_dict()
    assert snapshot["runtime_id"] == "edge-1"
    assert snapshot["platform"] == "iot"
    assert snapshot["state"] == "stopped"
    assert snapshot["version"] == "1.2.3"
