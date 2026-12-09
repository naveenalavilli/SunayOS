"""Undo list and a readable log of every action (plan: 'keeps a readable log of every action')."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from .config import state_home

MAX_UNDO = 20


class History:
    def __init__(self, folder: Path | None = None, *, detailed_logging: bool = False):
        self.folder = folder or state_home()
        self.folder.mkdir(parents=True, exist_ok=True)
        self.undo_file = self.folder / "undo.json"
        self.log_file = self.folder / "actions.log"
        self.detailed_logging = detailed_logging

    def _load(self) -> list[dict[str, Any]]:
        try:
            return json.loads(self.undo_file.read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def _save(self, items: list[dict[str, Any]]) -> None:
        tmp = self.undo_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(items[-MAX_UNDO:], indent=1))
        tmp.replace(self.undo_file)

    def push(self, tool: str, summary: str, undo_state: dict[str, Any]) -> None:
        items = self._load()
        items.append({"time": time.time(), "tool": tool, "summary": summary, "undo_state": undo_state})
        self._save(items)

    def pop(self) -> dict[str, Any] | None:
        items = self._load()
        if not items:
            return None
        item = items.pop()
        self._save(items)
        return item

    def peek(self) -> dict[str, Any] | None:
        items = self._load()
        return items[-1] if items else None

    def items(self) -> list[dict[str, Any]]:
        return self._load()

    def log(self, event: str, **fields: Any) -> None:
        if not self.detailed_logging:
            fields = {key: value for key, value in fields.items() if key in {"tool", "stage"}}
        line = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "event": event, **fields}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(line, ensure_ascii=False) + "\n")
