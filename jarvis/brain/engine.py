"""Conversation response routing with a deterministic zero-cost fallback."""

from jarvis.brain.personality import ASSISTANT_NAME, OWNER_NAME, greeting
from jarvis.brain.local_model import LocalModelError, OllamaChatProvider


class ConversationEngine:
    def __init__(self, provider=None):
        self.provider = provider or OllamaChatProvider()

    def respond(self, message: str) -> str:
        text = message.strip()
        if not text:
            return "I didn't receive an instruction."

        if self.provider.configured:
            try:
                return self.provider.respond(text)
            except LocalModelError:
                # Fail closed to the transparent deterministic fallback.
                pass

        normalized = text.casefold()
        if any(word in normalized for word in ("hello", "hi jarvis", "hey jarvis")):
            return greeting()
        if "your name" in normalized:
            return f"I am {ASSISTANT_NAME}, your personal assistant, {OWNER_NAME}."
        if any(word in normalized for word in ("status", "are you online", "system status")):
            return "JARVIS core is online. Local model intelligence is not connected."
        return (
            "I can process basic commands, but the free local model is not connected. "
            "The deterministic fallback is active; no external paid AI service was called."
        )
