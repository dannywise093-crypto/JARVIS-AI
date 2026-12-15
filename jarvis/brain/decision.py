"""JARVIS decision engine for safe routing of proposed plans.

This deterministic policy layer evaluates proposed capabilities and prerequisites.
It does not execute operations or claim that uninstalled adapters are available.
"""
from dataclasses import asdict, dataclass


READ_ONLY_CAPABILITIES = {
    "system.status",
    "memory.read",
    "response.compose",
    "task.plan",
}

SENSITIVE_CAPABILITIES = {
    "device.apps.open",
    "task.prepare",
    "user.review",
    "security.confirm",
    "delete_file",
    "send_message",
    "purchase",
    "payment",
}


@dataclass(frozen=True)
class Decision:
    route: str
    execution_allowed: bool
    requires_user_approval: bool
    unsupported_capabilities: tuple[str, ...]
    prerequisites: tuple[str, ...]
    rationale: tuple[str, ...]

    def to_dict(self) -> dict:
        return asdict(self)


class DecisionEngine:
    """Choose a safe next step using an explicit installed-capability inventory."""

    def __init__(self, installed_capabilities=()):
        self.installed_capabilities = frozenset(installed_capabilities)

    def evaluate(self, intent: dict, plan: dict) -> Decision:
        if not isinstance(intent, dict) or not isinstance(plan, dict):
            raise ValueError("Intent and plan must be objects")
        category = intent.get("category")
        steps = plan.get("steps")
        if not isinstance(steps, list):
            raise ValueError("Plan must contain a steps list")

        requested = {
            step.get("capability")
            for step in steps
            if isinstance(step, dict) and isinstance(step.get("capability"), str)
        }
        unsupported = tuple(sorted(
            capability for capability in requested
            if capability not in self.installed_capabilities
        ))
        approval = (
            category == "sensitive_operation"
            or any(
                isinstance(step, dict) and (
                    step.get("requires_confirmation") is True
                    or step.get("capability") in SENSITIVE_CAPABILITIES
                )
                for step in steps
            )
        )

        rationale = []
        prerequisites = []
        if intent.get("requires_clarification"):
            route = "clarify"
            rationale.append("The request is ambiguous; obtain missing details before planning execution.")
            prerequisites.append("Ask the user one focused clarification question.")
        elif unsupported:
            route = "capability_unavailable"
            rationale.append("At least one proposed capability is not installed in this system.")
            prerequisites.append("Install and test an authorized adapter for the missing capability.")
        elif approval:
            route = "approval_required"
            rationale.append("The proposed operation is sensitive and must be reviewed by the user.")
            prerequisites.append("Show the exact target and consequences, then obtain explicit approval.")
        elif requested and requested.issubset(READ_ONLY_CAPABILITIES):
            route = "read_only_candidate"
            rationale.append("The plan uses only explicitly installed read-only capabilities.")
        else:
            route = "planning_only"
            rationale.append("The plan is not eligible for execution under the current capability policy.")
            prerequisites.append("Resolve the plan into implemented, explicitly authorized capabilities.")

        return Decision(
            route=route,
            execution_allowed=False,
            requires_user_approval=approval,
            unsupported_capabilities=unsupported,
            prerequisites=tuple(prerequisites),
            rationale=tuple(rationale),
        )
