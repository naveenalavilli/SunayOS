"""Read-only checks for common desktop problems."""
from __future__ import annotations

import shutil
from subprocess import TimeoutExpired
from typing import Any

from ..system import CommandError
from .base import Plan, Result, Tool, ToolError
from .volume import Volume


class Diagnostics(Tool):
    name = "check_desktop"
    description = (
        "Check why sound or Wi-Fi stopped working, or how much disk space is left. "
        "Use for troubleshooting or checking status. This tool cannot change settings."
    )
    parameters = {
        "type": "object",
        "properties": {"area": {"type": "string", "enum": ["sound", "wifi", "storage"]}},
        "required": ["area"],
    }
    tier = "read"

    def plan(self, args: dict[str, Any]) -> Plan:
        return Plan(self.name, args, "Check desktop status", tier=self.tier)

    def apply(self, plan: Plan) -> Result:
        area = plan.args["area"]
        try:
            if area == "sound":
                return Result(self._sound())
            if area == "wifi":
                return Result(self._wifi())
            root = shutil.disk_usage("/")
            free_gib = root.free / 1024**3
            return Result(f"The system drive has {free_gib:.1f} GiB free.")
        except (CommandError, OSError, TimeoutExpired, ToolError):
            return Result(f"I couldn't check {area} right now. Try checking it in Settings.")

    def _sound(self) -> str:
        status = Volume(self.sys, self.settings).read_status()
        if status["muted"]:
            return "The default speakers are muted. You can ask me to unmute them."
        if status["percent"] == 0:
            return "The default speakers are at zero volume. You can ask me to turn them up."
        return (
            f"The default speakers are at {status['percent']}% and unmuted. "
            "Check that the correct speakers or headphones are selected in Sound Settings."
        )

    def _wifi(self) -> str:
        radio = self.sys.run(["nmcli", "radio", "wifi"])
        if radio == "disabled":
            return "Wi-Fi is off. You can ask me to turn it on."
        if radio != "enabled":
            raise ToolError("Unknown Wi-Fi status.")
        devices = self.sys.run(["nmcli", "-t", "-f", "TYPE,STATE", "device"]).splitlines()
        if "wifi:connected" in devices:
            return "Wi-Fi is connected to a network. This check does not test internet access."
        if any(row.startswith("wifi:") for row in devices):
            return "Wi-Fi is on, but no Wi-Fi connection is active. Check available networks in Settings."
        return "Wi-Fi is on, but NetworkManager did not report a Wi-Fi adapter."
