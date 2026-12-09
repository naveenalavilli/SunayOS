"""Local dashboard for inspecting the assistant's audit trail."""
from __future__ import annotations

import json
import subprocess
import sys
import threading
from collections import deque
from pathlib import Path
from urllib.parse import urlsplit

from .config import state_home
from .power import disabled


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
        from gi.repository import GLib, Gtk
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

    power_row = Gtk.Box(spacing=12)
    power_status = Gtk.Label(xalign=0)
    power_button = Gtk.Button()
    power_row.pack_start(power_status, True, True, 0)
    power_row.pack_end(power_button, False, False, 0)
    layout.pack_start(power_row, False, False, 0)
    feedback = Gtk.Label(xalign=0, wrap=True)
    layout.pack_start(feedback, False, False, 0)

    def sync_power():
        paused = disabled()
        power_status.set_text("Sunay AI is paused" if paused else "Sunay AI is enabled")
        power_button.set_label("Resume AI" if paused else "Pause AI")

    def change_power(_button):
        action = "on" if disabled() else "off"
        power_button.set_sensitive(False)
        feedback.set_text("Updating Sunay AI…")

        def finish(message):
            if window.get_visible():
                sync_power()
                power_button.set_sensitive(True)
                feedback.set_text(message)
            return False

        def worker():
            try:
                result = subprocess.run(
                    [sys.executable, "-m", "sunay_voice", "ai", action],
                    capture_output=True, text=True, timeout=90,
                )
                message = (result.stderr or result.stdout).strip()
            except (OSError, subprocess.TimeoutExpired):
                message = "Could not complete the change. Check the service status and try again."
            GLib.idle_add(finish, message)

        threading.Thread(target=worker, daemon=True).start()

    power_button.connect("clicked", change_power)
    sync_power()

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
