"""Exercise the real GTK privacy window in a disposable display."""
import sys
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sunay_voice.config import load
from sunay_voice.privacy import show_dashboard
from sunay_voice.ui import Card


def labels(widget):
    if isinstance(widget, (Gtk.Button, Gtk.Label)):
        yield widget.get_label()
    if isinstance(widget, Gtk.Container):
        for child in widget.get_children():
            yield from labels(child)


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

card = Card(on_text=lambda text: None, on_talk=lambda: None,
            on_undo=lambda: None, on_explain=lambda text: None)
assert "Explain copied text" in set(labels(card))
card.destroy()
