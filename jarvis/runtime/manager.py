"""Safe dispatch through explicitly installed platform adapters."""
class RuntimeManager:
    def __init__(self, device_registry, runtime_registry) -> None:
        self.devices = device_registry
        self.runtimes = runtime_registry

    def inventory(self) -> dict:
        platforms = self.runtimes.inventory()
        return {
            "platforms": platforms,
            "installed_count": sum(1 for item in platforms if item["installed"]),
            "supported_platforms": [item["platform"] for item in platforms],
        }

    def invoke(self, *, device_id: str, capability: str, arguments: dict,
               confirmed: bool = False) -> dict:
        if not confirmed:
            raise PermissionError("Explicit user confirmation is required")
        device = self.devices.get(device_id)
        if not device or not device["paired"]:
            raise PermissionError("Target device is not paired")
        if device["connection_status"] != "online":
            raise ConnectionError("Target device is offline")
        if capability not in device["capabilities"]:
            raise PermissionError("Capability is not declared by the target device")
        adapter = self.runtimes.get(device["platform"])
        if adapter is None:
            raise RuntimeError(f"No runtime adapter is installed for {device['platform']}")
        if capability not in getattr(adapter, "capabilities", ()):
            raise PermissionError("Capability is not implemented by the installed adapter")
        result = adapter.invoke(device_id, capability, arguments)
        if not isinstance(result, dict):
            raise TypeError("Runtime adapters must return a structured dictionary")
        return result
