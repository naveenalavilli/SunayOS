"""Exercise the real GTK privacy window in a disposable display."""
import sys
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sunay_voice.config import load
from sunay_voice.coding_ui import show_connections
from sunay_voice.privacy import show_dashboard
from sunay_voice.ui import Card


def labels(widget):
    if isinstance(widget, (Gtk.Button, Gtk.Label)):
        yield widget.get_label()
    if isinstance(widget, Gtk.Container):
        for child in widget.get_children():
            yield from labels(child)


def find_button(widget, label):
    if isinstance(widget, Gtk.Button) and widget.get_label() == label:
        return widget
    if isinstance(widget, Gtk.Container):
        for child in widget.get_children():
            button = find_button(child, label)
            if button is not None:
                return button
    return None


observed = set()


def inspect_window():
    for window in Gtk.Window.list_toplevels():
        if window.get_title() == "Sunay Privacy" and window.get_visible():
            observed.update(labels(window))
            window.destroy()
            return GLib.SOURCE_REMOVE
    return GLib.SOURCE_CONTINUE


GLib.timeout_add(100, inspect_window)
assert show_dashboard(load()) == 0
assert "Pause AI" in observed
assert "Refresh recent activity" in observed

clipboard_text = []

def receive_excerpt(text):
    clipboard_text.append(text)
    Gtk.main_quit()

card = Card(on_text=lambda text: None, on_talk=lambda: None,
            on_undo=lambda: None, on_explain=receive_excerpt)
button = find_button(card, "Explain copied text")
assert button is not None
clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
clipboard.set_text("Example error from another app", -1)
GLib.idle_add(button.clicked)
Gtk.main()
assert clipboard_text == ["Example error from another app"]
card.show_dictation("Example dictated text")

def copy_dictation():
    assert card.copy.get_visible()
    card.copy.clicked()
    Gtk.main_quit()
    return GLib.SOURCE_REMOVE


GLib.idle_add(copy_dictation)
Gtk.main()
assert clipboard.wait_for_text() == "Example dictated text"
card.destroy()

def inspect_connections():
    for window in Gtk.Window.list_toplevels():
        if window.get_title() == "Sunay Coding Connections" and window.get_visible():
            observed.update(labels(window))
            window.destroy()
            return GLib.SOURCE_REMOVE
    return GLib.SOURCE_CONTINUE


GLib.timeout_add(100, inspect_connections)
assert show_connections() == 0
assert {"Install", "Sign in", "Open project", "Refresh sign-in status"} <= observed
