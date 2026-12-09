"""Binds the talk key on GNOME or Xfce, using each desktop's own shortcut settings."""
from __future__ import annotations

import ast
import shutil

from .system import System

GNOME_LIST = ("org.gnome.settings-daemon.plugins.media-keys", "custom-keybindings")
GNOME_PATH = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/sunay-voice/"
GNOME_SCHEMA = "org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:" + GNOME_PATH


def talk_command() -> str:
    exe = shutil.which("sunay-voice") or "sunay-voice"
    return f"{exe} talk"


def install_shortcut(binding: str, system: System | None = None) -> str:
    sys = system or System()
    desk = sys.desktop()
    command = talk_command()
    if desk == "gnome":
        raw = sys.run(["gsettings", "get", *GNOME_LIST]).removeprefix("@as ").strip()
        paths = ast.literal_eval(raw) if raw.startswith("[") else []
        if GNOME_PATH not in paths:
            paths.append(GNOME_PATH)
            sys.run(["gsettings", "set", *GNOME_LIST, str(paths)])
        sys.run(["gsettings", "set", GNOME_SCHEMA, "name", "Sunay: talk"])
        sys.run(["gsettings", "set", GNOME_SCHEMA, "command", command])
        sys.run(["gsettings", "set", GNOME_SCHEMA, "binding", binding])
        return f"GNOME shortcut {binding} now runs '{command}'."
    if desk == "xfce":
        sys.run(["xfconf-query", "-c", "xfce4-keyboard-shortcuts", "-p", f"/commands/custom/{binding}",
                 "-n", "-t", "string", "-s", command])
        return f"Xfce shortcut {binding} now runs '{command}'."
    return (f"Unknown desktop. Bind a key to '{command}' in your keyboard settings by hand.")
