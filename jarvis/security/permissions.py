"""Explicit permission gates for JARVIS capabilities."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ActionPolicy:
    name: str
    requires_confirmation: bool = True


DEFAULT_POLICIES = {
    "open_app": ActionPolicy("open_app", requires_confirmation=False),
    "delete_file": ActionPolicy("delete_file", requires_confirmation=True),
    "send_message": ActionPolicy("send_message", requires_confirmation=True),
    "purchase": ActionPolicy("purchase", requires_confirmation=True),
    "change_security_setting": ActionPolicy("change_security_setting", requires_confirmation=True),
    "system.status": ActionPolicy("system.status", requires_confirmation=False),
    "memory.read": ActionPolicy("memory.read", requires_confirmation=False),
    "response.compose": ActionPolicy("response.compose", requires_confirmation=False),
    "task.plan": ActionPolicy("task.plan", requires_confirmation=False),
    "device.apps.open": ActionPolicy("device.apps.open", requires_confirmation=True),
    "device.apps.list": ActionPolicy("device.apps.list", requires_confirmation=False),
    "task.prepare": ActionPolicy("task.prepare", requires_confirmation=True),
    "user.review": ActionPolicy("user.review", requires_confirmation=True),
    "security.confirm": ActionPolicy("security.confirm", requires_confirmation=True),
}


def is_action_allowed(action: str, confirmed: bool = False) -> bool:
    policy = DEFAULT_POLICIES.get(action)
    if policy is None:
        return False
    return not policy.requires_confirmation or confirmed
