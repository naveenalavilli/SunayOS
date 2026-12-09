"""Records the microphone with arecord (alsa-utils, on every Ubuntu flavour) until the person stops talking."""
from __future__ import annotations

import array
import math
import subprocess
import threading
import time
import wave
from pathlib import Path
from typing import Any, Callable


def rms(chunk: bytes) -> float:
    samples = array.array("h", chunk[: len(chunk) - len(chunk) % 2])
    if not samples:
        return 0.0
    return math.sqrt(sum(s * s for s in samples) / len(samples))


class Recorder:
    """Start with record(); a second press calls stop(). It also stops on its own after silence."""

    def __init__(self, cfg: dict[str, Any]):
        self.rate = int(cfg.get("sample_rate", 16000))
        self.max_seconds = float(cfg.get("max_seconds", 8))
        self.silence_seconds = float(cfg.get("silence_seconds", 1.0))
        self.start_timeout = float(cfg.get("start_timeout_s", 4))
        self.threshold = float(cfg.get("silence_threshold", 500))
        self._stop = threading.Event()

    def stop(self) -> None:
        self._stop.set()

    def record(self, out_path: Path, on_level: Callable[[float], None] | None = None) -> bool:
        """Returns True if speech was heard and saved to out_path."""
        self._stop.clear()
        proc = subprocess.Popen(
            ["arecord", "-q", "-f", "S16_LE", "-r", str(self.rate), "-c", "1", "-t", "raw"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        chunk_bytes = int(self.rate * 0.1) * 2          # 100 ms
        frames: list[bytes] = []
        heard_speech = False
        quiet_since: float | None = None
        started = time.monotonic()
        try:
            while not self._stop.is_set():
                chunk = proc.stdout.read(chunk_bytes) if proc.stdout else b""
                if not chunk:
                    break
                frames.append(chunk)
                level = rms(chunk)
                if on_level:
                    on_level(level)
                now = time.monotonic()
                if level >= self.threshold:
                    heard_speech, quiet_since = True, None
                elif heard_speech:
                    quiet_since = quiet_since or now
                    if now - quiet_since >= self.silence_seconds:
                        break
                elif now - started >= self.start_timeout:
                    break
                if now - started >= self.max_seconds:
                    break
        finally:
            proc.terminate()
            proc.wait(timeout=2)
        # A manual stop counts as "the person said something" even if it was quiet.
        if not (heard_speech or (self._stop.is_set() and frames)):
            return False
        with wave.open(str(out_path), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(self.rate)
            wav.writeframes(b"".join(frames))
        return True
