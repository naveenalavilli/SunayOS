"""The core loop, independent of any window: words in, a safe and undoable action out."""
from __future__ import annotations

from dataclasses import dataclass
from subprocess import SubprocessError
from typing import Any, Callable

from .history import History
from .llm import LLM, LLMError
from .tools import Plan, Tool, ToolError, build_tools, tool_schemas

Confirm = Callable[[Plan], bool]


@dataclass
class Outcome:
    kind: str            # done | declined | no_op | reply | undone | error
    message: str
    plan: Plan | None = None
    can_undo: bool = False


class Assistant:
    def __init__(self, cfg: dict[str, Any], tools: dict[str, Tool] | None = None,
                 llm: LLM | None = None, history: History | None = None):
        self.cfg = cfg
        self.tools = tools or build_tools(settings=cfg.get("tools", {}))
        self.llm = llm or LLM(cfg["llm"])
        self.history = history or History(
            detailed_logging=cfg.get("privacy", {}).get("detailed_logging", False) is True
        )
        self.confirm_changes = bool(cfg.get("ui", {}).get("confirm_changes", True))

    def handle_text(self, text: str, confirm: Confirm) -> Outcome:
        text = text.strip()
        if not text:
            return Outcome("error", "I didn't hear anything.")
        self.history.log("heard", text=text)
        try:
            decision = self.llm.decide(text, tool_schemas(self.tools))
        except LLMError as exc:
            self.history.log("error", stage="llm", error=str(exc))
            return Outcome("error", "The assistant's brain isn't running. Try again in a moment.")
        self.history.log("decided", tool=decision.tool, args=decision.args)

        if decision.tool is None:
            return Outcome("reply", decision.reply)
        if decision.tool == "undo_last":
            return self.undo()

        tool = self.tools[decision.tool]
        try:
            args = tool.validate(decision.args)
            plan = tool.plan(args)
        except ToolError as exc:
            return Outcome("error", str(exc))
        except (RuntimeError, SubprocessError, OSError):
            self.history.log("error", stage="plan", tool=decision.tool)
            return Outcome("error", "I couldn't read the current desktop setting.")
        if plan.no_op:
            return Outcome("no_op", "Nothing to change, it's already set that way.", plan)

        needs_ok = plan.tier != "read" and self.confirm_changes
        if needs_ok and not confirm(plan):
            self.history.log("declined", tool=plan.tool, preview=plan.preview)
            return Outcome("declined", "Okay, I left it as it was.", plan)
        return self._apply(tool, plan)

    def _apply(self, tool: Tool, plan: Plan) -> Outcome:
        try:
            result = tool.apply(plan)
        except (ToolError, RuntimeError) as exc:
            self.history.log("error", stage="apply", tool=plan.tool, error=str(exc))
            return Outcome("error", f"That didn't work: {exc}", plan)
        if result.undo_state is not None:
            self.history.push(plan.tool, plan.preview, result.undo_state)
        self.history.log("applied", tool=plan.tool, preview=plan.preview)
        return Outcome("done", result.message, plan, can_undo=result.undo_state is not None)

    def undo(self) -> Outcome:
        item = self.history.peek()
        if not item:
            return Outcome("error", "There's nothing to undo.")
        tool = self.tools.get(item["tool"])
        if not tool:
            return Outcome("error", "I can't undo that one.")
        try:
            message = tool.restore(item["undo_state"])
        except (RuntimeError, OSError, SubprocessError) as exc:
            return Outcome("error", f"Undo didn't work: {exc}")
        self.history.pop()
        self.history.log("undone", tool=item["tool"], preview=item["summary"])
        return Outcome("undone", message)
