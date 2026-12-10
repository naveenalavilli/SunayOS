"""GTK launcher for interactive Claude Code and Codex CLI sessions."""
from __future__ import annotations

import subprocess
import threading

from .coding import PROVIDERS, connection_status, session_command, terminal_command


def show_connections() -> int:
    try:
        import gi

        gi.require_version("Gtk", "3.0")
        from gi.repository import GLib, Gtk
    except (ImportError, ValueError):
        print("Coding Connections needs a GTK 3 desktop session.")
        return 1
    if not Gtk.init_check()[0]:
        print("Open Coding Connections from your desktop session.")
        return 1

    window = Gtk.Window(title="Sunay Coding Connections")
    window.set_default_size(520, 290)
    window.connect("destroy", Gtk.main_quit)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=16)
    window.add(box)
    intro = Gtk.Label(label="Connect or open a coding tool in its own terminal.",
                      xalign=0, wrap=True)
    box.pack_start(intro, False, False, 0)
    folder = Gtk.FileChooserButton(title="Choose a trusted project folder",
                                   action=Gtk.FileChooserAction.SELECT_FOLDER)
    box.pack_start(folder, False, False, 0)

    statuses = {}
    feedback = Gtk.Label(xalign=0, wrap=True)

    def open_terminal(_button, provider, action):
        selected = folder.get_filename()
        if action == "open" and selected is None:
            feedback.set_text("Choose a project folder first.")
            return
        name = PROVIDERS[provider][0]
        try:
            command, directory = session_command(provider, action, selected)
            subprocess.Popen(terminal_command(command, directory), cwd=directory,
                             start_new_session=True)
            if action == "install":
                feedback.set_text(f"Installing {name} in the terminal. Refresh status when it finishes.")
            else:
                feedback.set_text(f"Opened {name}. Refresh status after signing in.")
        except (OSError, ValueError) as exc:
            feedback.set_text(str(exc))

    for provider, (name, *_commands) in PROVIDERS.items():
        row = Gtk.Box(spacing=8)
        status = Gtk.Label(label=name, xalign=0, wrap=True)
        statuses[provider] = status
        row.pack_start(status, True, True, 0)
        for action, caption in (("install", "Install"), ("connect", "Sign in"), ("open", "Open project")):
            button = Gtk.Button(label=caption)
            button.connect("clicked", open_terminal, provider, action)
            row.pack_start(button, False, False, 0)
        box.pack_start(row, False, False, 0)

    refresh_button = Gtk.Button(label="Refresh sign-in status")

    def refresh(*_args):
        refresh_button.set_sensitive(False)

        def apply_status(results):
            if window.get_visible():
                for provider, message in results.items():
                    statuses[provider].set_text(message)
                refresh_button.set_sensitive(True)
            return GLib.SOURCE_REMOVE

        def check():
            GLib.idle_add(apply_status, {provider: connection_status(provider)
                                        for provider in PROVIDERS})

        threading.Thread(target=check, daemon=True).start()

    refresh_button.connect("clicked", refresh)
    box.pack_start(refresh_button, False, False, 0)
    box.pack_start(feedback, False, False, 0)
    window.show_all()
    refresh()
    Gtk.main()
    return 0
