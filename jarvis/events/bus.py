"""In-process event dispatcher backed by a durable event timeline."""
from threading import RLock


class SystemEventBus:
    """Persist events and notify registered in-process observers."""

    def __init__(self, event_store):
        self.store = event_store
        self._lock = RLock()
        self._subscribers = []

    def subscribe(self, callback):
        if not callable(callback):
            raise TypeError("Subscriber must be callable")
        with self._lock:
            self._subscribers.append(callback)
        return callback

    def unsubscribe(self, callback):
        with self._lock:
            self._subscribers = [item for item in self._subscribers if item is not callback]

    def publish(self, event_type: str, source: str, payload: dict) -> dict:
        event = self.store.append(event_type, source, payload)
        with self._lock:
            subscribers = tuple(self._subscribers)
        failures = 0
        for callback in subscribers:
            try:
                callback(dict(event))
            except Exception:
                failures += 1
        result = dict(event)
        result["subscriber_failures"] = failures
        return result
