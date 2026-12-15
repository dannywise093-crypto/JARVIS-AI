"""Deterministic task planner for the JARVIS control plane.

This module creates inspectable plans; it does not execute device actions.
Execution must go through registered, permission-checked adapters.
"""
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class PlanStep:
    id: str
    description: str
    capability: str
    requires_confirmation: bool = False


@dataclass(frozen=True)
class TaskPlan:
    goal: str
    status: str
    steps: tuple[PlanStep, ...]

    def to_dict(self) -> dict:
        return {"goal": self.goal, "status": self.status,
                "steps": [asdict(step) for step in self.steps]}


class TaskPlanner:
    """Turns common requests into safe, transparent plans."""

    def plan(self, goal: str) -> TaskPlan:
        clean = goal.strip()
        if not clean:
            raise ValueError("A task goal is required")
        text = clean.casefold()

        if any(term in text for term in ("remember", "what did i say", "conversation history")):
            steps = (
                PlanStep("read-memory", "Retrieve recent locally stored conversation entries.",
                         "memory.read"),
                PlanStep("summarize", "Present the relevant entries to the user.",
                         "response.compose"),
            )
        elif any(term in text for term in ("status", "online", "connected", "device health")):
            steps = (
                PlanStep("system-status", "Read the JARVIS control-plane status.",
                         "system.status"),
            )
        elif any(term in text for term in ("open app", "launch app")):
            steps = (
                PlanStep("resolve-app", "Resolve the requested app against the installed-app allowlist.",
                         "device.apps.list"),
                PlanStep("confirm-target", "Ask for clarification if the app target is ambiguous.",
                         "user.clarify"),
                PlanStep("launch-app", "Launch only the explicitly selected, authorized app.",
                         "device.apps.open"),
            )
        elif any(term in text for term in ("send message", "delete", "purchase", "payment")):
            steps = (
                PlanStep("prepare", "Prepare the requested operation without executing it.",
                         "task.prepare"),
                PlanStep("review", "Show the exact target and consequences for review.",
                         "user.review", True),
                PlanStep("authorize", "Require explicit confirmation before any supported adapter runs.",
                         "security.confirm", True),
            )
        else:
            steps = (
                PlanStep("understand", "Clarify the goal, constraints and expected result.",
                         "request.analyze"),
                PlanStep("plan", "Create a step-by-step plan without performing external actions.",
                         "task.plan"),
            )
        return TaskPlan(goal=clean, status="planned_not_executed", steps=steps)
