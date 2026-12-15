from jarvis.events.bus import SystemEventBus
from jarvis.events.store import EventStore


def test_event_bus_persists_and_notifies_subscribers(tmp_path):
    store = EventStore(str(tmp_path / "events.sqlite3"))
    bus = SystemEventBus(store)
    received = []
    bus.subscribe(received.append)
    event = bus.publish("task.created", "task_store", {"task_id": "task-1"})
    assert event["event_type"] == "task.created"
    assert received[0]["event_id"] == event["event_id"]
    assert store.recent(10)[0]["payload"]["task_id"] == "task-1"


def test_event_bus_isolates_subscriber_failure(tmp_path):
    bus = SystemEventBus(EventStore(str(tmp_path / "events.sqlite3")))
    bus.subscribe(lambda event: (_ for _ in ()).throw(RuntimeError("observer error")))
    received = []
    bus.subscribe(received.append)
    event = bus.publish("device.heartbeat", "device_registry", {"device_id": "dev-1"})
    assert event["subscriber_failures"] == 1
    assert len(received) == 1


def test_event_store_validates_payload_and_bounds_results(tmp_path):
    store = EventStore(str(tmp_path / "events.sqlite3"))
    try:
        store.append("task.created", "task_store", [])
    except ValueError:
        pass
    else:
        raise AssertionError("non-object payload must be rejected")
    for index in range(4):
        store.append("task.updated", "task_store", {"index": index})
    assert len(store.recent(0)) == 1
