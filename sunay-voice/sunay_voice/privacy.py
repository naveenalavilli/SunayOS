"""Local dashboard for inspecting the assistant's audit trail."""
from __future__ import annotations

import json
from collections import deque
from pathlib import Path
from urllib.parse import urlsplit

from .config import state_home


def recent_activity(path: Path) -> str:
    try:
        with path.open(encoding="utf-8", errors="replace") as source:
            lines = deque(source, maxlen=100)
    except FileNotFoundError:
        return "No activity recorded yet."
    except OSError:
        return "The activity log could not be read."

    entries = []
    for line in reversed(lines):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if not isinstance(entry, dict):
            continue
        timestamp = entry.get("time", "")
        event = str(entry.get("event", "unknown")).replace("_", " ")
        tool = str(entry.get("tool") or "").replace("_", " ")
        entries.append(f"{timestamp}  {event}" + (f" · {tool}" if tool else ""))
    return "\n".join(entries) or "No readable activity entries."


def show_dashboard(cfg: dict) -> int:
    try:
        import gi

        gi.require_version("Gtk", "3.0")
        from gi.repository import Gtk
    except (ImportError, ValueError):
        print("The privacy dashboard needs the GTK 3 desktop libraries.")
        return 1

    available, _ = Gtk.init_check()
    if not available:
        print("Open the privacy dashboard from your desktop session.")
        return 1

    window = Gtk.Window(title="Sunay Privacy")
    window.set_default_size(620, 420)
    window.connect("destroy", Gtk.main_quit)
    layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=16)
    window.add(layout)

    host = urlsplit(cfg["llm"]["base_url"]).hostname
    local = host in {"127.0.0.1", "::1", "localhost"}
    model = "This computer" if local else "External model endpoint"
    detailed = cfg.get("privacy", {}).get("detailed_logging") is True
    mode = "Detailed" if detailed else "Event metadata"
    summary = Gtk.Label(label=f"Configured language model: {model}\nAction log: {mode}", xalign=0)
    layout.pack_start(summary, False, False, 0)

    view = Gtk.TextView(editable=False, cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD_CHAR)
    scroll = Gtk.ScrolledWindow()
    scroll.add(view)
    layout.pack_start(scroll, True, True, 0)

    def refresh(*_args):
        view.get_buffer().set_text(recent_activity(state_home() / "actions.log"))

    button = Gtk.Button(label="Refresh recent activity")
    button.connect("clicked", refresh)
    layout.pack_start(button, False, False, 0)
    refresh()
    window.show_all()
    Gtk.main()
    return 0
