"""The small assistant card (GTK 3).

GTK 3 rather than 4 on purpose: Xfce is built on GTK 3, so on the 4 GB Lite machine the
libraries are already in memory, and it works the same on GNOME.

All GTK calls happen on the main thread. Worker threads talk to the window through
GLib.idle_add, and wait for Yes / No with a threading.Event.
"""
from __future__ import annotations

import threading
from typing import Callable

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk, Pango  # noqa: E402

from .tools import Plan  # noqa: E402

CSS = b"""
#card { padding: 16px; }
#status { font-size: 15px; font-weight: bold; }
#heard { font-style: italic; opacity: 0.8; }
#warning { color: #b45309; }
"""


class Card(Gtk.Window):
    def __init__(self, on_text: Callable[[str], None], on_talk: Callable[[], None],
                 on_undo: Callable[[], None], on_explain: Callable[[str], None] | None = None,
                 on_dictate: Callable[[], None] | None = None):
        super().__init__(title="Sunay")
        self.set_default_size(420, -1)
        self.set_keep_above(True)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_resizable(False)
        self.connect("delete-event", self._on_close)
        self._on_text, self._on_talk, self._on_undo = on_text, on_talk, on_undo
        self._answer: bool | None = None
        self._answered = threading.Event()
        self._hide_timer: int | None = None

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(self.get_screen(), provider,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, name="card")
        self.add(box)
        self.status = Gtk.Label(label="Hi! Press the talk button or type.", name="status", xalign=0)
        self.status.set_line_wrap(True)
        self.status.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        self.status.set_max_width_chars(58)
        self.heard = Gtk.Label(label="", name="heard", xalign=0)
        self.heard.set_line_wrap(True)
        self.warning = Gtk.Label(label="", name="warning", xalign=0)
        self.warning.set_line_wrap(True)
        self.level = Gtk.LevelBar(min_value=0, max_value=1)
        for widget in (self.status, self.heard, self.warning, self.level):
            box.pack_start(widget, False, False, 0)

        self.buttons = Gtk.Box(spacing=8)
        self.yes = Gtk.Button(label="Yes, do it")
        self.yes.get_style_context().add_class("suggested-action")
        self.no = Gtk.Button(label="No")
        self.undo = Gtk.Button(label="Undo")
        self.copy = Gtk.Button(label="Copy transcript")
        self.yes.connect("clicked", lambda *_: self._answer_with(True))
        self.no.connect("clicked", lambda *_: self._answer_with(False))
        self.undo.connect("clicked", lambda *_: self._on_undo())
        self.copy.connect("clicked", self._copy_transcript)
        for b in (self.no, self.yes, self.undo, self.copy):
            self.buttons.pack_end(b, False, False, 0)
        box.pack_start(self.buttons, False, False, 0)

        typing = Gtk.Box(spacing=8)
        self.entry = Gtk.Entry(placeholder_text="Or type: make the text bigger")
        self.entry.connect("activate", self._typed)
        talk = Gtk.Button(label="🎤 Talk")
        talk.connect("clicked", lambda *_: self._on_talk())
        typing.pack_start(self.entry, True, True, 0)
        typing.pack_start(talk, False, False, 0)
        if on_dictate is not None:
            dictate = Gtk.Button(label="Dictate")
            dictate.connect("clicked", lambda *_: on_dictate())
            typing.pack_start(dictate, False, False, 0)
        box.pack_start(typing, False, False, 0)
        if on_explain is not None:
            explain = Gtk.Button(label="Explain copied text")
            explain.connect("clicked", lambda *_: Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).request_text(
                lambda _clipboard, text, _data: on_explain(text or ""), None
            ))
            box.pack_start(explain, False, False, 0)
        self.show_all()
        self._buttons(yes_no=False, undo=False)
        self.level.hide()
        self.warning.hide()

    # ---------- helpers ----------
    def _on_close(self, *_):
        self._answer_with(False)
        self.hide()
        return True  # keep the daemon running; the shortcut brings the card back

    def _typed(self, entry):
        text = entry.get_text().strip()
        entry.set_text("")
        if text:
            self._on_text(text)

    def _buttons(self, yes_no: bool, undo: bool):
        self.yes.set_visible(yes_no)
        self.no.set_visible(yes_no)
        self.undo.set_visible(undo)
        self.copy.hide()

    def _copy_transcript(self, *_):
        Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(self.heard.get_text(), -1)
        self.status.set_text("Copied. Paste the transcript into your app.")

    def show_dictation(self, text: str):
        def update():
            self._cancel_hide()
            self.status.set_text("Review your transcript")
            self.heard.set_text(text)
            self.warning.hide()
            self.level.hide()
            self._buttons(False, False)
            self.copy.show()
            self.present()
        GLib.idle_add(update)

    def _answer_with(self, value: bool):
        self._answer = value
        self._answered.set()

    def _cancel_hide(self):
        if self._hide_timer:
            GLib.source_remove(self._hide_timer)
            self._hide_timer = None

    # ---------- called from worker threads ----------
    def show_status(self, status: str, heard: str = "", listening: bool = False):
        def update():
            self._cancel_hide()
            self.status.set_text(status)
            self.heard.set_text(f"“{heard}”" if heard else "")
            self.warning.hide()
            self.level.set_visible(listening)
            self._buttons(False, False)
            self.present()
        GLib.idle_add(update)

    def show_level(self, rms: float):
        GLib.idle_add(self.level.set_value, min(1.0, rms / 4000))

    def ask(self, plan: Plan, heard: str) -> bool:
        """Show the preview card and block the worker thread until Yes or No."""
        self._answered.clear()
        self._answer = None

        def update():
            self._cancel_hide()
            self.status.set_text(plan.preview + "?")
            self.heard.set_text(f"“{heard}”" if heard else "")
            self.warning.set_text(plan.warning)
            self.warning.set_visible(bool(plan.warning))
            self.level.hide()
            self._buttons(True, False)
            self.present()
            self.yes.grab_focus()
        GLib.idle_add(update)
        self._answered.wait(timeout=60)
        return bool(self._answer)

    def show_result(self, message: str, can_undo: bool, hide_after: float):
        def update():
            self._cancel_hide()
            self.status.set_text(message)
            self.warning.hide()
            self.level.hide()
            self._buttons(False, can_undo)
            self.present()
            if hide_after > 0:
                self._hide_timer = GLib.timeout_add(int(hide_after * 1000), self._auto_hide)
        GLib.idle_add(update)

    def _auto_hide(self):
        self._hide_timer = None
        self.hide()
        return False
