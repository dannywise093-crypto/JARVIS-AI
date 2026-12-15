"""Platform-neutral lifecycle contract for managed JARVIS runtime hosts.

This module models lifecycle state only. OS service installation, process
supervision, and platform permissions belong to concrete host integrations.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from threading import RLock
from typing import Callable


class RuntimeState(str, Enum):
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    DEGRADED = "degraded"
    STOPPING = "stopping"
    FAILED = "failed"


@dataclass(frozen=True)
class RuntimeSnapshot:
    runtime_id: str
    platform: str
    version: str
    state: RuntimeState
    changed_at: str
    detail: str | None = None

    def as_dict(self) -> dict:
        return {
            "runtime_id": self.runtime_id,
            "platform": self.platform,
            "version": self.version,
            "state": self.state.value,
            "changed_at": self.changed_at,
            "detail": self.detail,
        }


class RuntimeLifecycle:
    """Thread-safe lifecycle state machine with explicit host callbacks."""

    _ALLOWED = {
        RuntimeState.STOPPED: {RuntimeState.STARTING},
        RuntimeState.STARTING: {RuntimeState.RUNNING, RuntimeState.FAILED, RuntimeState.STOPPING},
        RuntimeState.RUNNING: {RuntimeState.DEGRADED, RuntimeState.STOPPING, RuntimeState.FAILED},
        RuntimeState.DEGRADED: {RuntimeState.RUNNING, RuntimeState.STOPPING, RuntimeState.FAILED},
        RuntimeState.STOPPING: {RuntimeState.STOPPED, RuntimeState.FAILED},
        RuntimeState.FAILED: {RuntimeState.STOPPING, RuntimeState.STOPPED},
    }

    def __init__(
        self,
        runtime_id: str,
        platform: str,
        version: str,
        *,
        on_start: Callable[[], None] | None = None,
        on_stop: Callable[[], None] | None = None,
    ) -> None:
        if not runtime_id or not platform or not version:
            raise ValueError("runtime_id, platform, and version are required")
        self.runtime_id = runtime_id
        self.platform = platform
        self.version = version
        self._on_start = on_start
        self._on_stop = on_stop
        self._lock = RLock()
        self._state = RuntimeState.STOPPED
        self._detail = None
        self._changed_at = self._now()

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    def _transition(self, target: RuntimeState, detail: str | None = None) -> None:
        if target not in self._ALLOWED[self._state]:
            raise ValueError(f"Invalid runtime transition: {self._state.value} -> {target.value}")
        self._state = target
        self._detail = detail
        self._changed_at = self._now()

    def snapshot(self) -> RuntimeSnapshot:
        with self._lock:
            return RuntimeSnapshot(
                self.runtime_id, self.platform, self.version,
                self._state, self._changed_at, self._detail,
            )

    def start(self) -> RuntimeSnapshot:
        with self._lock:
            if self._state in (RuntimeState.RUNNING, RuntimeState.DEGRADED):
                return self.snapshot()
            self._transition(RuntimeState.STARTING)
            try:
                if self._on_start:
                    self._on_start()
                self._transition(RuntimeState.RUNNING)
            except Exception as exc:
                self._transition(RuntimeState.FAILED, f"{type(exc).__name__}: {exc}")
                raise
            return self.snapshot()

    def mark_degraded(self, detail: str) -> RuntimeSnapshot:
        if not detail:
            raise ValueError("A degradation reason is required")
        with self._lock:
            self._transition(RuntimeState.DEGRADED, detail)
            return self.snapshot()

    def stop(self) -> RuntimeSnapshot:
        with self._lock:
            if self._state == RuntimeState.STOPPED:
                return self.snapshot()
            if self._state != RuntimeState.STOPPING:
                self._transition(RuntimeState.STOPPING)
            try:
                if self._on_stop:
                    self._on_stop()
                self._transition(RuntimeState.STOPPED)
            except Exception as exc:
                self._transition(RuntimeState.FAILED, f"{type(exc).__name__}: {exc}")
                raise
            return self.snapshot()
