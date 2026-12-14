"""Safe Android companion request preparation; no shell or direct device control."""
import re

_PACKAGE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+$")


class AndroidAppRegistry:
    """An explicit package allowlist used to prepare, not execute, launch requests."""

    def __init__(self, allowed_packages: list[str] | tuple[str, ...] = ()) -> None:
        self._allowed: set[str] = set()
        for package in allowed_packages:
            package = package.strip()
            if not package:
                continue
            if not _PACKAGE.fullmatch(package):
                raise ValueError(f"Invalid Android package name: {package}")
            self._allowed.add(package)

    def available(self) -> list[str]:
        return sorted(self._allowed)

    def prepare_launch(self, package_name: str) -> dict[str, str]:
        if not _PACKAGE.fullmatch(package_name):
            raise ValueError("Invalid Android package name")
        if package_name not in self._allowed:
            raise KeyError(f"Android package is not allowlisted: {package_name}")
        return {
            "action": "android.intent.action.MAIN",
            "package_name": package_name,
            "status": "prepared_not_executed",
            "requires_companion_confirmation": True,
        }
