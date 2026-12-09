from __future__ import annotations

import re
from typing import Any

from .base import Plan, Result, Tool, ToolError


class Volume(Tool):
    name = "set_volume"
    description = ("Change the speaker / sound volume: louder, quieter, set to a percent, mute or "
                   "unmute. Use for 'turn it up', 'too loud', 'silence', 'volume 30'.")
    parameters = {
        "type": "object",
        "properties": {
            "action": {"type": "string", "enum": ["up", "down", "set", "mute", "unmute"]},
            "percent": {"type": "integer", "minimum": 0, "maximum": 100,
                        "description": "only for action=set"},
        },
        "required": ["action"],
    }

    # Ubuntu 26.04 uses PipeWire, whose control tool is wpctl. pactl is the fallback.
    def _backend(self) -> str:
        if self.sys.which("wpctl"):
            return "wpctl"
        if self.sys.which("pactl"):
            return "pactl"
        raise ToolError("I can't find a sound control tool (wpctl or pactl).")

    def read_status(self) -> dict[str, Any]:
        if self._backend() == "wpctl":
            out = self.sys.run(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"])
            match = re.search(r"([\d.]+)", out)
            if not match:
                raise ToolError("I couldn't read the default sound output.")
            level = round(float(match.group(1)) * 100)
            return {"percent": level, "muted": "MUTED" in out}
        vol = self.sys.run(["pactl", "get-sink-volume", "@DEFAULT_SINK@"])
        match = re.search(r"(\d+)%", vol)
        mute = self.sys.run(["pactl", "get-sink-mute", "@DEFAULT_SINK@"])
        if not match:
            raise ToolError("I couldn't read the default sound output.")
        return {"percent": int(match.group(1)), "muted": "yes" in mute}

    def _write(self, percent: int, muted: bool) -> None:
        percent = max(0, min(100, percent))
        if self._backend() == "wpctl":
            self.sys.run(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{percent / 100:.2f}"])
            self.sys.run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1" if muted else "0"])
        else:
            self.sys.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{percent}%"])
            self.sys.run(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "1" if muted else "0"])

    def _target(self, args: dict[str, Any], cur: dict[str, Any]) -> dict[str, Any]:
        step = int(self.settings.get("volume_step", 10))
        action = args["action"]
        if action == "up":
            return {"percent": min(100, cur["percent"] + step), "muted": False}
        if action == "down":
            return {"percent": max(0, cur["percent"] - step), "muted": cur["muted"]}
        if action == "mute":
            return {"percent": cur["percent"], "muted": True}
        if action == "unmute":
            return {"percent": cur["percent"], "muted": False}
        if "percent" not in args:
            raise ToolError("What volume would you like? For example, say 40 percent.")
        return {"percent": args["percent"], "muted": False}

    def plan(self, args: dict[str, Any]) -> Plan:
        cur = self.read_status()
        tgt = self._target(args, cur)
        if tgt["muted"] and not cur["muted"]:
            preview = "Mute the sound"
        elif cur["muted"] and not tgt["muted"] and tgt["percent"] == cur["percent"]:
            preview = f"Unmute the sound ({cur['percent']}%)"
        else:
            preview = f"Change volume from {cur['percent']}% to {tgt['percent']}%"
        return Plan(self.name, {**args, "_target": tgt}, preview, no_op=tgt == cur)

    def apply(self, plan: Plan) -> Result:
        before = self.read_status()
        tgt = plan.args["_target"]
        self._write(tgt["percent"], tgt["muted"])
        msg = "Sound is muted." if tgt["muted"] else f"Volume is {tgt['percent']}%."
        return Result(msg, undo_state=before)

    def restore(self, undo_state: dict[str, Any]) -> str:
        self._write(undo_state["percent"], undo_state["muted"])
        return f"Volume is back to {undo_state['percent']}%."
