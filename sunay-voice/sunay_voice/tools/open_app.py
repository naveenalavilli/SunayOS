from __future__ import annotations

import configparser
import difflib
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .base import Plan, Result, Tool, ToolError


@dataclass
class App:
    id: str
    name: str
    path: str
    generic: str = ""
    keywords: str = ""


def app_dirs() -> list[Path]:
    data_home = os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share"))
    data_dirs = os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":")
    extra = ["/var/lib/flatpak/exports/share", os.path.expanduser("~/.local/share/flatpak/exports/share"),
             "/var/lib/snapd/desktop"]
    return [Path(d) / "applications" for d in [data_home, *data_dirs, *extra]]


def installed_apps(dirs: list[Path] | None = None) -> list[App]:
    seen: dict[str, App] = {}
    for folder in dirs or app_dirs():
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.desktop")):
            if path.name in seen:
                continue  # earlier folders (the user's own) win
            parser = configparser.ConfigParser(interpolation=None, strict=False)
            try:
                parser.read(path, encoding="utf-8")
                entry = parser["Desktop Entry"]
            except (configparser.Error, KeyError, UnicodeDecodeError):
                continue
            if entry.get("Type") != "Application" or entry.get("NoDisplay", "").lower() == "true" \
                    or entry.get("Hidden", "").lower() == "true":
                continue
            seen[path.name] = App(path.stem, entry.get("Name", path.stem), str(path),
                                  entry.get("GenericName", ""), entry.get("Keywords", ""))
    return list(seen.values())


def _score(query: str, app: App) -> float:
    q = query.lower().strip()
    name = app.name.lower()
    if q == name or q == app.id.lower():
        return 1.0
    if q in name.split() or name.startswith(q):
        return 0.9
    if q in name:
        return 0.8
    generic = app.generic.lower()
    keywords = [k.strip().lower() for k in app.keywords.split(";") if k.strip()]
    if q == generic or q in keywords:
        return 0.75
    if q in generic:
        return 0.65
    return difflib.SequenceMatcher(None, q, name).ratio() * 0.7


def find_app(query: str, apps: list[App]) -> App | None:
    if not apps:
        return None
    best = max(apps, key=lambda a: _score(query, a))
    return best if _score(query, best) >= 0.5 else None


class OpenApp(Tool):
    name = "open_app"
    description = ("Open (launch, start, run) an installed application by name or kind, e.g. "
                   "'Firefox', 'calculator', 'text editor', 'files', 'terminal', 'settings'.")
    parameters = {
        "type": "object",
        "properties": {"name": {"type": "string", "description": "app name or kind of app"}},
        "required": ["name"],
    }
    # Opening an app changes nothing, so it runs straight away (plan's "read" tier). Confirmed by Naveen.
    tier = "read"

    def __init__(self, system, settings=None, apps: list[App] | None = None):
        super().__init__(system, settings)
        self._apps = apps

    def apps(self) -> list[App]:
        if self._apps is None:
            self._apps = installed_apps()
        return self._apps

    def plan(self, args: dict[str, Any]) -> Plan:
        if not args["name"].strip():
            raise ToolError("Which app would you like to open?")
        app = find_app(args["name"], self.apps())
        if not app:
            raise ToolError(f"I couldn't find an app called {args['name']}.")
        return Plan(self.name, {**args, "_path": app.path, "_app": app.name}, f"Open {app.name}", tier=self.tier)

    def apply(self, plan: Plan) -> Result:
        # gio ships with every GNOME and Xfce install and understands .desktop files.
        self.sys.spawn(["gio", "launch", plan.args["_path"]])
        return Result(f"Opening {plan.args['_app']}.")
