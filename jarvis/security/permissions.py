"""Explicit permission gates for future device actions."""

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
}


def is_action_allowed(action: str, confirmed: bool = False) -> bool:
    policy = DEFAULT_POLICIES.get(action)
    if policy is None:
        return False
    return not policy.requires_confirmation or confirmed
