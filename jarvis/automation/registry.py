"""Allowlisted automation registry. No arbitrary shell execution."""

from collections.abc import Callable


class CommandRegistry:
    def __init__(self) -> None:
        self._commands: dict[str, Callable[[], str]] = {}

    def register(self, name: str, handler: Callable[[], str]) -> None:
        if not name.isidentifier():
            raise ValueError("Command names must be valid identifiers")
        self._commands[name] = handler

    def run(self, name: str) -> str:
        handler = self._commands.get(name)
        if handler is None:
            raise KeyError(f"Command is not allowlisted: {name}")
        return handler()
