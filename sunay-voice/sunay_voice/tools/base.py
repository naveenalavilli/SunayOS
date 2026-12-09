"""The shape every vetted tool follows.

The plan's safety tiers:
  read   - looks something up or opens something; runs straight away
  change - shows a preview, runs after the user says yes, can be undone
  risky  - needs the admin password through polkit (no risky tools in this prototype)

A tool never runs anything the model typed. The model only picks a tool and fills in
its arguments, which are checked against a fixed schema before anything happens.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..system import System


class ToolError(RuntimeError):
    """Something the user should hear about, in plain words."""


@dataclass
class Plan:
    """What a tool is about to do, before it does it."""
    tool: str
    args: dict[str, Any]
    preview: str                 # shown on the card: "Turn on dark mode"
    tier: str = "change"
    warning: str = ""            # optional extra line, e.g. "You may lose internet"
    no_op: bool = False          # already in the requested state


@dataclass
class Result:
    message: str                 # spoken and shown: "Dark mode is on"
    undo_state: dict[str, Any] | None = None   # what restore() needs; None = nothing to undo
    extra: dict[str, Any] = field(default_factory=dict)


class Tool:
    name: str = ""
    description: str = ""
    parameters: dict[str, Any] = {"type": "object", "properties": {}, "required": []}
    tier: str = "change"

    def __init__(self, system: System, settings: dict[str, Any] | None = None):
        self.sys = system
        self.settings = settings or {}

    # ---- for the model ----
    def schema(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }

    # ---- argument checking ----
    def validate(self, args: dict[str, Any]) -> dict[str, Any]:
        props = self.parameters.get("properties", {})
        clean: dict[str, Any] = {}
        for key in self.parameters.get("required", []):
            if key not in args:
                raise ToolError(f"I need to know the {key} for {self.name}.")
        for key, value in args.items():
            if key not in props:
                continue  # ignore anything the schema does not allow
            spec = props[key]
            kind = spec.get("type")
            if kind == "boolean":
                if not isinstance(value, bool):
                    token = str(value).strip().lower()
                    if token not in ("true", "on", "yes", "1", "false", "off", "no", "0"):
                        raise ToolError(f"{key} should be on or off.")
                    value = token in ("true", "on", "yes", "1")
            elif kind == "integer":
                try:
                    value = int(float(value))
                except (TypeError, ValueError):
                    raise ToolError(f"{key} should be a number.")
                lo, hi = spec.get("minimum"), spec.get("maximum")
                if lo is not None:
                    value = max(lo, value)
                if hi is not None:
                    value = min(hi, value)
            elif kind == "number":
                try:
                    value = float(value)
                except (TypeError, ValueError):
                    raise ToolError(f"{key} should be a number.")
            elif kind == "string":
                value = str(value).strip()
                if "enum" in spec and value not in spec["enum"]:
                    raise ToolError(f"{key} must be one of {', '.join(spec['enum'])}.")
                if len(value) > 200:
                    raise ToolError(f"{key} is too long.")
            clean[key] = value
        return clean

    # ---- to implement ----
    def plan(self, args: dict[str, Any]) -> Plan:
        raise NotImplementedError

    def apply(self, plan: Plan) -> Result:
        raise NotImplementedError

    def restore(self, undo_state: dict[str, Any]) -> str:
        """Put things back. Returns a sentence for the user."""
        raise ToolError("This action can't be undone.")
