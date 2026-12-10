"""The background assistant: a GTK card plus a local socket that the keyboard shortcut pokes.

`sunay-voice talk` (bound to a shortcut) sends "talk": the first press starts listening, a second
press stops early. Listening also stops by itself when the person stops speaking.
"""
from __future__ import annotations

import os
import socket
import tempfile
import threading
from pathlib import Path
from typing import Any

from .assistant import Assistant
from .audio import Recorder
from .config import runtime_dir
from .llm import LLMError
from .stt import STTError, Transcriber
from .tts import Speaker


def socket_path() -> Path:
    return runtime_dir() / "sunay-voice.sock"


def send(command: str) -> str:
    """Client side, used by `sunay-voice talk`, `sunay-voice type`, `sunay-voice undo`."""
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(3)
        sock.connect(str(socket_path()))
        sock.sendall(command.encode() + b"\n")
        return sock.recv(1024).decode().strip()


class Daemon:
    def __init__(self, cfg: dict[str, Any]):
        from .ui import Card  # imported here so the rest of the package works without GTK

        self.cfg = cfg
        self.assistant = Assistant(cfg)
        self.recorder = Recorder(cfg["audio"])
        self.stt = Transcriber(cfg["stt"])
        self.speaker = Speaker(cfg["tts"])
        self.hide_after = float(cfg["ui"].get("done_hide_after_s", 8))
        self.busy = threading.Lock()
        self.recording = False
        self.card = Card(on_text=self.handle_text_async, on_talk=self.talk,
                         on_undo=self.undo_async, on_explain=self.explain_async,
                         on_dictate=self.dictate)

    # ---------- entry points (any thread) ----------
    def talk(self) -> str:
        return self._start_recording(dictation=False)

    def dictate(self) -> str:
        return self._start_recording(dictation=True)

    def _start_recording(self, *, dictation: bool) -> str:
        if self.recording:
            self.recorder.stop()
            return "stopping"
        if self.busy.locked():
            return "busy"
        threading.Thread(target=self._listen_and_act, kwargs={"dictation": dictation},
                         daemon=True).start()
        return "listening"

    def handle_text_async(self, text: str) -> None:
        threading.Thread(target=self._act_locked, args=(text,), daemon=True).start()

    def undo_async(self) -> None:
        threading.Thread(target=self._undo, daemon=True).start()

    def explain_async(self, text: str) -> None:
        if not self.busy.acquire(blocking=False):
            return
        threading.Thread(target=self._explain, args=(text,), daemon=True).start()

    def _explain(self, text: str) -> None:
        try:
            self.card.show_status("Explaining copied text…")
            message = self.assistant.llm.explain(text)
            self.card.show_result(message, False, 0)
            self.speaker.say(message)
        except LLMError as exc:
            self.card.show_result(str(exc), False, self.hide_after)
        except Exception:
            self._show_worker_error()
        finally:
            self.busy.release()

    # ---------- workers ----------
    def _listen_and_act(self, *, dictation: bool = False) -> None:
        if not self.busy.acquire(blocking=False):
            return
        try:
            with tempfile.TemporaryDirectory() as tmp:
                wav = Path(tmp) / "speech.wav"
                self.recording = True
                self.card.show_status("Dictating…" if dictation else "Listening…", listening=True)
                try:
                    self.assistant.history.log("microphone_started")
                    heard_something = self.recorder.record(wav, on_level=self.card.show_level)
                finally:
                    self.recording = False
                    self.assistant.history.log("microphone_stopped")
                if not heard_something:
                    self.card.show_result("I didn't hear anything.", False, 3)
                    return
                self.card.show_status("Working it out…")
                try:
                    text = self.stt.transcribe(wav, local_only=dictation)
                except STTError as exc:
                    self.assistant.history.log("error", stage="stt")
                    self.card.show_result(str(exc) if dictation else "Speech recognition isn't running.",
                                          False, self.hide_after)
                    return
            if dictation and text:
                self.card.show_dictation(text)
            elif not dictation:
                self._act(text)
            else:
                self.card.show_result("I couldn't transcribe that.", False, self.hide_after)
        except Exception:
            self._show_worker_error()
        finally:
            self.busy.release()

    def _act_locked(self, text: str) -> None:
        with self.busy:
            try:
                self._act(text)
            except Exception:
                self._show_worker_error()

    def _show_worker_error(self) -> None:
        self.card.show_result("Sunay couldn't finish that request. Please try again.", False, self.hide_after)

    def _act(self, text: str) -> None:
        if not text:
            self.card.show_result("Sorry, I didn't catch that.", False, 4)
            return
        self.card.show_status("Thinking…", heard=text)
        outcome = self.assistant.handle_text(text, confirm=lambda plan: self.card.ask(plan, text))
        self.card.show_result(outcome.message, outcome.can_undo, self.hide_after)
        if outcome.kind != "declined":
            self.speaker.say(outcome.message)

    def _undo(self) -> None:
        with self.busy:
            try:
                outcome = self.assistant.undo()
                self.card.show_result(outcome.message, False, self.hide_after)
                self.speaker.say(outcome.message)
            except Exception:
                self._show_worker_error()

    # ---------- socket ----------
    def _serve(self) -> None:
        path = socket_path()
        if path.exists():
            path.unlink()
        server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        server.bind(str(path))
        os.chmod(path, 0o600)   # only this user can talk to the assistant
        server.listen(4)
        while True:
            conn, _ = server.accept()
            with conn:
                try:
                    line = conn.recv(4096).decode(errors="replace").strip()
                    reply = self._command(line)
                except Exception as exc:  # never let one bad message kill the daemon
                    reply = f"error: {exc}"
                conn.sendall(reply.encode() + b"\n")

    def _command(self, line: str) -> str:
        cmd, _, rest = line.partition(" ")
        if cmd == "shutdown":
            from gi.repository import GLib, Gtk

            self.recorder.stop()
            GLib.idle_add(Gtk.main_quit)
            return "stopping"
        if cmd == "talk":
            return self.talk()
        if cmd == "dictate":
            return self.dictate()
        if cmd == "type" and rest:
            self.handle_text_async(rest)
            return "ok"
        if cmd == "undo":
            self.undo_async()
            return "ok"
        if cmd == "show":
            self.card.show_status("Hi! Press the talk button or type.")
            return "ok"
        if cmd == "ping":
            return "pong"
        return "unknown command"

    def run(self) -> None:
        import fcntl
        from gi.repository import Gtk

        with socket_path().with_suffix(".lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return
            threading.Thread(target=self._serve, daemon=True).start()
            self.card.hide()
            Gtk.main()
