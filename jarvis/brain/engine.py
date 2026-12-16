"""Conversation response routing with hosted or local AI providers."""
import os

from jarvis.brain.personality import ASSISTANT_NAME, OWNER_NAME, greeting
from jarvis.brain.local_model import (
    LocalModelError,
    OllamaChatProvider,
    GeminiChatProvider,
    CloudflareWorkersAIChatProvider,
)


class ConversationEngine:
    def __init__(self, provider=None):
        self.fallback_provider = None
        if provider is not None:
            self.provider = provider
        else:
            selected = os.getenv("JARVIS_LLM_PROVIDER", "deterministic").strip().casefold()
            if selected == "gemini":
                self.provider = GeminiChatProvider()
                self.fallback_provider = CloudflareWorkersAIChatProvider()
            elif selected == "cloudflare":
                self.provider = CloudflareWorkersAIChatProvider()
                self.fallback_provider = GeminiChatProvider()
            elif selected == "ollama":
                self.provider = OllamaChatProvider()
            else:
                self.provider = None

    def respond(self, message: str) -> str:
        text = message.strip()
        if not text:
            return "I didn't receive an instruction."

        if self.provider is not None and self.provider.configured:
            try:
                return self.provider.respond(text)
            except LocalModelError:
                if (
                    self.fallback_provider is not None
                    and self.fallback_provider.configured
                ):
                    try:
                        return self.fallback_provider.respond(text)
                    except LocalModelError:
                        pass
                return (
                    "I'm temporarily unable to reach my AI providers. "
                    "I haven't completed any external action. Please try again shortly."
                )

        normalized = text.casefold()
        if any(word in normalized for word in ("hello", "hi jarvis", "hey jarvis")):
            return greeting()
        if "your name" in normalized:
            return f"I am {ASSISTANT_NAME}, your personal assistant, {OWNER_NAME}."
        if any(word in normalized for word in ("status", "are you online", "system status")):
            return "JARVIS core is online. The AI provider is not connected."
        return (
            "My AI provider is not connected yet, so I can only handle basic responses. "
            "No external AI request was made."
        )
