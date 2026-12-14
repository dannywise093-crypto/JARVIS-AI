"""Small deterministic conversation engine; model providers can be added later."""

from jarvis.brain.personality import ASSISTANT_NAME, OWNER_NAME, greeting


class ConversationEngine:
    def respond(self, message: str) -> str:
        text = message.strip()
        if not text:
            return "I didn't receive a message, Danny."
        normalized = text.casefold()
        if any(word in normalized for word in ("hello", "hi jarvis", "hey jarvis")):
            return greeting()
        if "your name" in normalized:
            return f"I am {ASSISTANT_NAME}, your personal assistant, {OWNER_NAME}."
        return (
            f"I heard you, {OWNER_NAME}: {text}. "
            "My starter intelligence core is active; connect an approved AI provider to enable richer reasoning."
        )
