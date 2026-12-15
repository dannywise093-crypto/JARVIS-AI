"""Platform-neutral runtime and adapter management for JARVIS."""
from jarvis.runtime.lifecycle import RuntimeLifecycle, RuntimeSnapshot, RuntimeState
from jarvis.runtime.manager import RuntimeManager
from jarvis.runtime.registry import RuntimeRegistry

__all__ = ["RuntimeLifecycle", "RuntimeSnapshot", "RuntimeState", "RuntimeManager", "RuntimeRegistry"]
