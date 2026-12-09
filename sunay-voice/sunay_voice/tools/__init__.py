"""The vetted tools. Adding a tool = one class here; the model can only call what is listed."""
from __future__ import annotations

from typing import Any

from ..system import System
from .base import Plan, Result, Tool, ToolError
from .dark_mode import DarkMode
from .diagnostics import Diagnostics
from .open_app import OpenApp
from .text_size import TextSize
from .volume import Volume
from .wifi import WiFi

TOOL_CLASSES = [DarkMode, TextSize, Volume, WiFi, OpenApp, Diagnostics]

# A pseudo-tool so "undo that" works by voice too. The pipeline handles it itself.
UNDO_SCHEMA = {
    "type": "function",
    "function": {
        "name": "undo_last",
        "description": "Undo / revert / put back the last change the assistant made.",
        "parameters": {"type": "object", "properties": {}, "required": []},
    },
}


def build_tools(system: System | None = None, settings: dict[str, Any] | None = None) -> dict[str, Tool]:
    system = system or System()
    return {cls.name: cls(system, settings) for cls in TOOL_CLASSES}


def tool_schemas(tools: dict[str, Tool]) -> list[dict[str, Any]]:
    return [t.schema() for t in tools.values()] + [UNDO_SCHEMA]


__all__ = ["Plan", "Result", "Tool", "ToolError", "build_tools", "tool_schemas", "TOOL_CLASSES"]
