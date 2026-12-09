"""Settings: packaged defaults merged with ~/.config/sunay-voice/config.toml."""
from __future__ import annotations

import os
import tomllib
from importlib import resources
from pathlib import Path
from typing import Any


def config_home() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "sunay-voice"


def state_home() -> Path:
    return Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "sunay-voice"


def runtime_dir() -> Path:
    base = os.environ.get("XDG_RUNTIME_DIR") or f"/tmp/sunay-voice-{os.getuid()}"
    path = Path(base)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _merge(base: dict, override: dict) -> dict:
    out = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def load(path: str | os.PathLike | None = None) -> dict[str, Any]:
    text = resources.files("sunay_voice").joinpath("default.toml").read_text()
    cfg = tomllib.loads(text)
    user_file = Path(path) if path else config_home() / "config.toml"
    if user_file.exists():
        cfg = _merge(cfg, tomllib.loads(user_file.read_text()))
    return cfg


def expand(path: str) -> str:
    return os.path.expandvars(os.path.expanduser(path))
