"""Text to speech with Piper, offline. Speaking never blocks the assistant."""
from __future__ import annotations

import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Any

from .config import expand


class Speaker:
    def __init__(self, cfg: dict[str, Any]):
        self.enabled = bool(cfg.get("enabled", True))
        self.piper = expand(cfg.get("piper", "piper"))
        self.voice = cfg.get("voice", "en_US-lessac-medium")
        self.voice_dir = expand(cfg.get("voice_dir", "."))
        self.player = cfg.get("player", "aplay")
        self._lock = threading.Lock()

    def say(self, text: str, wait: bool = False) -> None:
        if not self.enabled or not text:
            return
        thread = threading.Thread(target=self._say, args=(text,), daemon=True)
        thread.start()
        if wait:
            thread.join()

    def _say(self, text: str) -> None:
        with self._lock, tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "say.wav"
            try:
                subprocess.run([self.piper, "-m", self.voice, "--data-dir", self.voice_dir, "-f", str(out),
                                "--", text], capture_output=True, timeout=60, check=True)
                subprocess.run([self.player, str(out)], capture_output=True, timeout=60)
            except (OSError, subprocess.SubprocessError):
                pass  # voice output is a bonus; the card on screen already shows the result
