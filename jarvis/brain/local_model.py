"""Optional no-license-fee local model adapter using the Ollama chat API.

The model server must be operated by the user and reachable from the JARVIS
backend. This adapter never downloads models or opens network ports itself.
"""
import os

import httpx


class LocalModelError(RuntimeError):
    """A local model request failed without exposing server details."""


class OllamaChatProvider:
    def __init__(self) -> None:
        self.base_url = os.getenv("JARVIS_OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
        self.model = os.getenv("JARVIS_OLLAMA_MODEL", "qwen2.5:0.5b")
        self.timeout = float(os.getenv("JARVIS_OLLAMA_TIMEOUT_SECONDS", "45"))

    @property
    def configured(self) -> bool:
        return os.getenv("JARVIS_LLM_PROVIDER", "deterministic").strip().casefold() == "ollama"

    def respond(self, message: str) -> str:
        if not self.configured:
            raise LocalModelError("Local model provider is not enabled")
        try:
            response = httpx.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": (
                            "You are JARVIS, a careful personal assistant. "
                            "You may explain and plan, but never claim to have "
                            "controlled a device or completed an action unless "
                            "an authorised JARVIS capability confirms it."
                        )},
                        {"role": "user", "content": message[:4000]},
                    ],
                    "stream": False,
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
            content = response.json().get("message", {}).get("content", "")
            if not isinstance(content, str) or not content.strip():
                raise LocalModelError("Local model returned an empty response")
            return content.strip()[:8000]
        except (httpx.HTTPError, ValueError, TypeError, AttributeError) as exc:
            raise LocalModelError("Local model is unavailable or returned an invalid response") from exc
