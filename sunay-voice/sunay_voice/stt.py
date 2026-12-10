"""Speech to text with whisper.cpp, fully offline."""
from __future__ import annotations

import json
import re
import subprocess
import urllib.request
import uuid
from pathlib import Path
from typing import Any

from .config import expand
from .local_http import loopback_opener


class STTError(RuntimeError):
    pass


# Whisper writes these for silence or noise; treat them as "nothing heard".
_NOISE = re.compile(r"^\s*[\[(][^\])]*[\])]\s*$")


def clean(text: str) -> str:
    text = " ".join(text.split())
    return "" if _NOISE.match(text) else text


class Transcriber:
    def __init__(self, cfg: dict[str, Any]):
        self.mode = cfg.get("mode", "server")
        self.server_url = cfg.get("server_url", "http://127.0.0.1:8178/inference")
        self.cli = expand(cfg.get("cli", "whisper-cli"))
        self.model = expand(cfg.get("model", ""))
        self.language = cfg.get("language", "en")

    def transcribe(self, wav: Path, *, local_only: bool = False) -> str:
        return clean(self._server(wav, local_only=local_only)
                     if self.mode == "server" else self._cli(wav))

    def _server(self, wav: Path, *, local_only: bool) -> str:
        open_url = urllib.request.urlopen
        if local_only:
            try:
                open_url = loopback_opener(self.server_url)
            except ValueError as exc:
                raise STTError("Dictation requires local speech recognition on 127.0.0.1 or ::1.") from exc
        boundary = uuid.uuid4().hex
        parts = []
        for name, value in (("response_format", "json"), ("temperature", "0.0"), ("language", self.language)):
            parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="speech.wav"\r\n'
                     f"Content-Type: audio/wav\r\n\r\n".encode() + wav.read_bytes() + b"\r\n")
        parts.append(f"--{boundary}--\r\n".encode())
        req = urllib.request.Request(self.server_url, data=b"".join(parts), method="POST",
                                     headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        try:
            with open_url(req, timeout=60) as resp:
                return json.loads(resp.read()).get("text", "")
        except (OSError, json.JSONDecodeError) as exc:
            raise STTError(f"Speech recognition is not answering at {self.server_url} ({exc}).") from exc

    def _cli(self, wav: Path) -> str:
        try:
            proc = subprocess.run([self.cli, "-m", self.model, "-f", str(wav), "-l", self.language,
                                   "-nt", "-np"], capture_output=True, text=True, timeout=120)
        except FileNotFoundError as exc:
            raise STTError(f"{self.cli} is not installed. Run scripts/install.sh.") from exc
        if proc.returncode != 0:
            raise STTError(proc.stderr.strip()[-300:])
        return proc.stdout
