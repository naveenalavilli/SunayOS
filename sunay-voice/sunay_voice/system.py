"""Thin wrapper around the commands the tools run, so tests can fake them."""
from __future__ import annotations

import os
import shutil
import subprocess
from typing import Sequence


class CommandError(RuntimeError):
    pass


class System:
    """Runs real commands. Tests swap in a fake with the same methods."""

    def run(self, argv: Sequence[str], check: bool = True) -> str:
        try:
            proc = subprocess.run(list(argv), capture_output=True, text=True, timeout=15,
                                  env={**os.environ, "LC_ALL": "C"})
        except FileNotFoundError as exc:
            raise CommandError(f"{argv[0]} is not installed") from exc
        if check and proc.returncode != 0:
            raise CommandError(f"{' '.join(argv)} failed: {proc.stderr.strip() or proc.returncode}")
        return proc.stdout.strip()

    def spawn(self, argv: Sequence[str]) -> None:
        """Start a program and let it run on its own (used to open apps)."""
        subprocess.Popen(list(argv), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)

    def which(self, name: str) -> str | None:
        return shutil.which(name)

    def desktop(self) -> str:
        """'gnome', 'xfce' or 'unknown', from XDG_CURRENT_DESKTOP."""
        value = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()
        if "xfce" in value:
            return "xfce"
        if "gnome" in value or "ubuntu" in value or "unity" in value:
            return "gnome"
        return "unknown"
