"""JARVIS Intelligence Core: structured intent, context and safe planning.

This deterministic foundation converts natural-language requests into inspectable
intent records and plans. It never executes device operations or invents
capabilities; execution remains the responsibility of approved coordinators.
"""
from dataclasses import asdict, dataclass
import re

from jarvis.brain.planner import TaskPlanner
from jarvis.brain.decision import DecisionEngine


@dataclass(frozen=True)
class Intent:
    category: str
    goal: str
    confidence: float
    entities: dict
    requires_clarification: bool


class IntelligenceCore:
    """Interpret a request, retain bounded context and produce a safe plan."""

    def __init__(self, planner=None, context_limit: int = 12, decision_engine=None):
        if context_limit < 1:
            raise ValueError("context_limit must be positive")
        self.planner = planner or TaskPlanner()
        self.decision_engine = decision_engine or DecisionEngine()
        self.context_limit = context_limit
        self._context = []

    def _classify(self, text: str) -> Intent:
        normalized = text.casefold().strip()
        if not normalized:
            raise ValueError("A non-empty instruction is required")

        if any(term in normalized for term in ("hello", "hi jarvis", "hey jarvis")):
            return Intent("conversation", text, 0.99, {}, False)

        if any(term in normalized for term in ("remember", "what did i say",
                                                 "conversation history")):
            return Intent("memory_retrieval", text, 0.94, {}, False)

        if any(term in normalized for term in ("open app", "launch app")):
            match = re.search(r"(?:open app|launch app)\s+(.+)", text, re.I)
            app_name = match.group(1).strip(" .!?") if match else ""
            return Intent("application_control", text, 0.91,
                          {"application": app_name} if app_name else {},
                          not bool(app_name))

        if any(term in normalized for term in ("delete", "send message", "purchase",
                                                 "payment", "transfer")):
            return Intent("sensitive_operation", text, 0.96, {},
                          not any(term in normalized for term in ("delete", "send message",
                                                                   "purchase", "payment",
                                                                   "transfer")))

        if any(term in normalized for term in ("status", "online", "connected",
                                                 "device health")):
            return Intent("system_status", text, 0.88, {}, False)

        return Intent("general_task", text, 0.55, {}, True)

    def understand(self, message: str) -> dict:
        if not isinstance(message, str) or not message.strip():
            raise ValueError("A non-empty instruction is required")
        intent = self._classify(message.strip())
        self._context.append({"role": "user", "content": message.strip(),
                              "intent": intent.category})
        self._context = self._context[-self.context_limit:]

        plan = self.planner.plan(message.strip())
        decision = self.decision_engine.evaluate(asdict(intent), plan.to_dict())
        return {
            "intent": asdict(intent),
            "plan": plan.to_dict(),
            "decision": decision.to_dict(),
            "context": {
                "recent_user_turns": len(self._context),
                "limit": self.context_limit,
                "latest_intent": intent.category,
            },
            "execution": "not_started",
            "notice": "Intent classification is deterministic; ambiguous requests need clarification.",
        }

    def context(self) -> list[dict]:
        return [dict(item) for item in self._context]
