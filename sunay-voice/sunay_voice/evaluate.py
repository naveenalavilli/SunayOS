"""The prototype's gate: 10 everyday phrasings per tool, does the model pick the right tool and arguments?

Only the model is tested here; nothing on the computer is changed.
"""
from __future__ import annotations

import time
import tomllib
from collections import defaultdict
from pathlib import Path
from typing import Any

from .llm import LLM, LLMError
from .tools import build_tools, tool_schemas
from .system import System


class _NoSystem(System):
    """Tools need a System to exist, but evaluation must never touch the real one."""

    def run(self, argv, check=True):  # pragma: no cover - never called during eval
        raise RuntimeError("eval does not run commands")


def matches(expected: dict[str, Any], tool: str | None, args: dict[str, Any]) -> bool:
    if expected.get("tool") != (tool or "none"):
        return False
    want = expected.get("args", {})
    for key, value in want.items():
        got = args.get(key)
        if isinstance(value, str) and isinstance(got, str):
            if value.lower() not in got.lower():
                return False
        elif isinstance(value, bool):
            if str(got).lower() not in (str(value).lower(), "1" if value else "0"):
                return False
        elif got != value:
            return False
    return True


def run_eval(cfg: dict[str, Any], phrases_file: Path, gate: float = 0.8, verbose: bool = False) -> bool:
    cases = tomllib.loads(phrases_file.read_text())["case"]
    llm = LLM(cfg["llm"])
    schemas = tool_schemas(build_tools(_NoSystem()))
    per_tool: dict[str, list[bool]] = defaultdict(list)
    failures = []
    started = time.monotonic()
    for case in cases:
        try:
            decision = llm.decide(case["text"], schemas)
            tool, args = decision.tool, decision.args
        except LLMError as exc:
            print(f"Model error: {exc}")
            return False
        ok = matches(case, tool, args)
        per_tool[case["tool"]].append(ok)
        if not ok:
            failures.append((case["text"], case, tool, args))
        if verbose:
            print(f"{'PASS' if ok else 'FAIL'}  {case['text']!r} -> {tool} {args}")
    elapsed = time.monotonic() - started

    print(f"\n{'tool':<16}{'right':>7}{'of':>5}{'score':>8}")
    all_pass = True
    for name, results in sorted(per_tool.items()):
        score = sum(results) / len(results)
        all_pass &= score >= gate
        print(f"{name:<16}{sum(results):>7}{len(results):>5}{score:>8.0%}{'' if score >= gate else '  < gate'}")
    total = sum(sum(r) for r in per_tool.values())
    count = sum(len(r) for r in per_tool.values())
    print(f"\nOverall {total}/{count} ({total / count:.0%}), {elapsed / count:.1f} s per request on average.")
    if failures and not verbose:
        print("\nMisses:")
        for text, case, tool, args in failures:
            print(f"  {text!r}: wanted {case['tool']} {case.get('args', {})}, got {tool} {args}")
    print(f"\nGate ({gate:.0%} per tool): {'PASSED' if all_pass else 'NOT YET'}")
    return all_pass
