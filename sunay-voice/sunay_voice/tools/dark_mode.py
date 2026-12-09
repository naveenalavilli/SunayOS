from __future__ import annotations

import os
from typing import Any

from .base import Plan, Result, Tool
from .desktop_settings import (gsettings_get, gsettings_set, require_desktop, xfconf_get,
                               xfconf_set)

THEME_DIRS = ["/usr/share/themes", os.path.expanduser("~/.themes"),
              os.path.expanduser("~/.local/share/themes")]


def _theme_exists(name: str) -> bool:
    return any(os.path.isdir(os.path.join(d, name)) for d in THEME_DIRS)


class DarkMode(Tool):
    name = "set_dark_mode"
    description = ("Turn dark mode (dark theme, night look) on or off for the whole desktop. "
                   "Use for requests like 'dark mode', 'make the screen darker theme', 'light mode'.")
    parameters = {
        "type": "object",
        "properties": {"enabled": {"type": "boolean", "description": "true for dark, false for light"}},
        "required": ["enabled"],
    }

    def _read(self) -> dict[str, Any]:
        desk = require_desktop(self.sys)
        if desk == "gnome":
            return {
                "desktop": "gnome",
                "color_scheme": gsettings_get(self.sys, "org.gnome.desktop.interface", "color-scheme"),
                "gtk_theme": gsettings_get(self.sys, "org.gnome.desktop.interface", "gtk-theme"),
            }
        return {"desktop": "xfce", "theme": xfconf_get(self.sys, "xsettings", "/Net/ThemeName") or "Greybird"}

    @staticmethod
    def _is_dark(state: dict[str, Any]) -> bool:
        if state["desktop"] == "gnome":
            return state["color_scheme"] == "prefer-dark"
        return state["theme"].lower().endswith("-dark")

    def plan(self, args: dict[str, Any]) -> Plan:
        on = args["enabled"]
        state = self._read()
        preview = "Turn on dark mode" if on else "Turn off dark mode (light look)"
        return Plan(self.name, args, preview, no_op=self._is_dark(state) == on)

    def apply(self, plan: Plan) -> Result:
        on = plan.args["enabled"]
        before = self._read()
        if before["desktop"] == "gnome":
            gsettings_set(self.sys, "org.gnome.desktop.interface", "color-scheme",
                          "prefer-dark" if on else "default")
            # Ubuntu's Yaru theme also has a -dark variant that older GTK3 apps follow.
            theme = before["gtk_theme"]
            if theme.startswith("Yaru"):
                base = theme.removesuffix("-dark")
                gsettings_set(self.sys, "org.gnome.desktop.interface", "gtk-theme",
                              f"{base}-dark" if on else base)
        else:
            theme = before["theme"]
            base = theme[:-5] if theme.lower().endswith("-dark") else theme
            if on:
                target = f"{base}-dark" if _theme_exists(f"{base}-dark") else "Adwaita-dark"
            else:
                target = base
            xfconf_set(self.sys, "xsettings", "/Net/ThemeName", "string", target)
        return Result("Dark mode is on." if on else "Dark mode is off.", undo_state=before)

    def restore(self, undo_state: dict[str, Any]) -> str:
        if undo_state["desktop"] == "gnome":
            gsettings_set(self.sys, "org.gnome.desktop.interface", "color-scheme", undo_state["color_scheme"])
            gsettings_set(self.sys, "org.gnome.desktop.interface", "gtk-theme", undo_state["gtk_theme"])
        else:
            xfconf_set(self.sys, "xsettings", "/Net/ThemeName", "string", undo_state["theme"])
        return "The theme is back to how it was."
