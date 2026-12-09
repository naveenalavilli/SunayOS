"""Helpers for the two desktops we support: GNOME (Standard edition) and Xfce (Lite edition)."""
from __future__ import annotations

from ..system import System
from .base import ToolError


def gsettings_get(sys: System, schema: str, key: str) -> str:
    raw = sys.run(["gsettings", "get", schema, key])
    return raw.strip().strip("'")


def gsettings_set(sys: System, schema: str, key: str, value: str) -> None:
    sys.run(["gsettings", "set", schema, key, value])


def xfconf_get(sys: System, channel: str, prop: str) -> str | None:
    out = sys.run(["xfconf-query", "-c", channel, "-p", prop], check=False)
    return out or None


def xfconf_set(sys: System, channel: str, prop: str, kind: str, value: str) -> None:
    # -n creates the property if it does not exist yet, -t gives its type.
    sys.run(["xfconf-query", "-c", channel, "-p", prop, "-n", "-t", kind, "-s", value])


def require_desktop(sys: System) -> str:
    desk = sys.desktop()
    if desk == "unknown":
        raise ToolError("I only know how to change this on GNOME and Xfce desktops for now.")
    return desk
