from __future__ import annotations

from typing import Any

from .base import Plan, Result, Tool, ToolError
from .desktop_settings import (gsettings_get, gsettings_set, require_desktop, xfconf_get,
                               xfconf_set)

BASE_DPI = 96  # Xfce: text scale 1.0 == 96 DPI


class TextSize(Tool):
    name = "set_text_size"
    description = ("Make text (fonts, letters, writing) on screen bigger or smaller, set it to a "
                   "percentage, or reset it to normal. Use for 'I can't read this', 'larger font', "
                   "'zoom text', 'smaller text'.")
    parameters = {
        "type": "object",
        "properties": {
            "action": {"type": "string", "enum": ["bigger", "smaller", "reset", "set"],
                       "description": "bigger/smaller by one step, reset to normal, or set to percent"},
            "percent": {"type": "integer", "minimum": 75, "maximum": 200,
                        "description": "only for action=set, e.g. 150 for one and a half times"},
        },
        "required": ["action"],
    }

    def _read(self) -> float:
        desk = require_desktop(self.sys)
        if desk == "gnome":
            return float(gsettings_get(self.sys, "org.gnome.desktop.interface", "text-scaling-factor"))
        raw = xfconf_get(self.sys, "xsettings", "/Xft/DPI")
        dpi = int(raw) if raw and raw.lstrip("-").isdigit() and int(raw) > 0 else BASE_DPI
        return round(dpi / BASE_DPI, 2)

    def _write(self, scale: float) -> None:
        if self.sys.desktop() == "gnome":
            gsettings_set(self.sys, "org.gnome.desktop.interface", "text-scaling-factor", f"{scale:.2f}")
        else:
            xfconf_set(self.sys, "xsettings", "/Xft/DPI", "int", str(round(BASE_DPI * scale)))

    def _target(self, args: dict[str, Any], current: float) -> float:
        step = float(self.settings.get("text_scale_step", 0.25))
        lo = float(self.settings.get("text_scale_min", 0.75))
        hi = float(self.settings.get("text_scale_max", 2.0))
        action = args["action"]
        if action == "bigger":
            value = current + step
        elif action == "smaller":
            value = current - step
        elif action == "reset":
            value = 1.0
        else:
            if "percent" not in args:
                raise ToolError("How big should the text be? For example, say 150 percent.")
            value = args["percent"] / 100
        return round(min(hi, max(lo, value)), 2)

    def plan(self, args: dict[str, Any]) -> Plan:
        current = self._read()
        target = self._target(args, current)
        args = {**args, "_target": target}
        preview = f"Change text size from {current:.0%} to {target:.0%}"
        return Plan(self.name, args, preview, no_op=abs(target - current) < 0.01)

    def apply(self, plan: Plan) -> Result:
        before = self._read()
        target = plan.args["_target"]
        self._write(target)
        return Result(f"Text size is now {target:.0%}.", undo_state={"scale": before})

    def restore(self, undo_state: dict[str, Any]) -> str:
        self._write(undo_state["scale"])
        return f"Text size is back to {undo_state['scale']:.0%}."
