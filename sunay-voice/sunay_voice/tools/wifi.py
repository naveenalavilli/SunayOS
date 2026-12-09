from __future__ import annotations

from typing import Any

from .base import Plan, Result, Tool


class WiFi(Tool):
    name = "set_wifi"
    description = ("Turn the Wi-Fi radio (wireless internet) on or off. Use for 'wifi off', "
                   "'disconnect wireless', 'turn on wifi'. Does not pick networks.")
    parameters = {
        "type": "object",
        "properties": {"enabled": {"type": "boolean"}},
        "required": ["enabled"],
    }

    def _read(self) -> bool:
        return self.sys.run(["nmcli", "radio", "wifi"]).strip() == "enabled"

    def _connected_over_wifi(self) -> bool:
        out = self.sys.run(["nmcli", "-t", "-f", "TYPE,STATE", "device"], check=False)
        return any(line.startswith("wifi:connected") for line in out.splitlines())

    def plan(self, args: dict[str, Any]) -> Plan:
        on = args["enabled"]
        current = self._read()
        warning = ""
        if not on and self._connected_over_wifi():
            warning = "You are online through Wi-Fi, so the internet will stop until you turn it back on."
        return Plan(self.name, args, "Turn Wi-Fi on" if on else "Turn Wi-Fi off",
                    warning=warning, no_op=current == on)

    def apply(self, plan: Plan) -> Result:
        before = self._read()
        on = plan.args["enabled"]
        self.sys.run(["nmcli", "radio", "wifi", "on" if on else "off"])
        return Result("Wi-Fi is on." if on else "Wi-Fi is off.", undo_state={"enabled": before})

    def restore(self, undo_state: dict[str, Any]) -> str:
        on = undo_state["enabled"]
        self.sys.run(["nmcli", "radio", "wifi", "on" if on else "off"])
        return "Wi-Fi is back on." if on else "Wi-Fi is back off."
