"""sunay-voice command line."""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from . import config


def _terminal_confirm(plan) -> bool:
    if plan.warning:
        print(f"  ! {plan.warning}")
    try:
        return input(f"  {plan.preview}? [y/N] ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def _print_outcome(outcome) -> None:
    print(f"Sunay: {outcome.message}" + ("  (say or type 'undo' to revert)" if outcome.can_undo else ""))


def cmd_try(cfg, args) -> int:
    """Type requests in the terminal; real tools, real changes, Yes/No in the terminal."""
    from .assistant import Assistant
    from .tts import Speaker

    assistant = Assistant(cfg)
    speaker = Speaker(cfg["tts"]) if args.speak else None
    lines = [" ".join(args.text)] if args.text else None
    if not lines:
        print("Type a request (Ctrl+D to quit). Example: make the text bigger")
    while True:
        if lines is not None:
            if not lines:
                return 0
            text = lines.pop()
        else:
            try:
                text = input("> ")
            except EOFError:
                print()
                return 0
        outcome = assistant.handle_text(text, _terminal_confirm)
        _print_outcome(outcome)
        if speaker:
            speaker.say(outcome.message, wait=True)


def cmd_listen(cfg, args) -> int:
    """One voice request without the window: record, transcribe, act."""
    from .assistant import Assistant
    from .audio import Recorder
    from .stt import Transcriber
    from .tts import Speaker

    assistant = Assistant(cfg)
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "speech.wav"
        print("Listening… (stops when you stop talking)")
        recorder = Recorder(cfg["audio"])
        assistant.history.log("microphone_started")
        try:
            heard = recorder.record(wav)
        finally:
            assistant.history.log("microphone_stopped")
        if not heard:
            print("I didn't hear anything. Check the microphone, or lower [audio] silence_threshold.")
            return 1
        started = time.monotonic()
        text = Transcriber(cfg["stt"]).transcribe(wav)
        print(f"Heard: {text!r}  ({time.monotonic() - started:.1f} s)")
    outcome = assistant.handle_text(text, _terminal_confirm)
    _print_outcome(outcome)
    Speaker(cfg["tts"]).say(outcome.message, wait=True)
    return 0


def cmd_client(command: str) -> int:
    from .daemon import send

    try:
        print(send(command))
        return 0
    except OSError:
        print("The Sunay assistant isn't running. Start it with: sunay-voice daemon")
        return 1


def cmd_undo(cfg, args) -> int:
    if cmd_client("undo") == 0:
        return 0
    from .assistant import Assistant
    _print_outcome(Assistant(cfg).undo())
    return 0


def cmd_history(cfg, args) -> int:
    from .history import History

    hist = History()
    if args.log:
        print(hist.log_file.read_text(encoding="utf-8", errors="replace")
              if hist.log_file.exists() else "No actions yet.")
        return 0
    items = hist.items()
    if not items:
        print("Nothing to undo.")
    for item in reversed(items):
        print(time.strftime("%H:%M", time.localtime(item["time"])), item["summary"])
    return 0


def _http_ok(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=3):
            return True
    except Exception:
        return False


def cmd_doctor(cfg, args) -> int:
    """Checks every piece and says what is missing."""
    import shutil
    from .system import System

    s = System()
    checks = []
    def check(label: str, ok: bool, fix: str = "") -> None:
        checks.append(ok)
        print(f"  [{'ok' if ok else '--'}] {label}" + ("" if ok else f"   -> {fix}"))

    print(f"Sunay voice doctor (profile: {cfg.get('profile')}, desktop: {s.desktop()})")
    check("Desktop is GNOME or Xfce", s.desktop() != "unknown", "settings tools need GNOME or Xfce")
    check("Microphone recorder (arecord)", bool(shutil.which("arecord")), "sudo apt install alsa-utils")
    check("Sound control (wpctl or pactl)", bool(shutil.which("wpctl") or shutil.which("pactl")),
          "sudo apt install wireplumber")
    check("Network control (nmcli)", bool(shutil.which("nmcli")), "sudo apt install network-manager")
    check("App launcher (gio)", bool(shutil.which("gio")), "sudo apt install libglib2.0-bin")
    try:
        import gi
        gi.require_version("Gtk", "3.0")
        from gi.repository import Gtk  # noqa: F401
        check("GTK 3 for the card", True)
    except Exception:
        check("GTK 3 for the card", False, "sudo apt install python3-gi gir1.2-gtk-3.0")
    base = cfg["llm"]["base_url"].rstrip("/")
    check(f"Language model at {base}", _http_ok(base + "/models"), "systemctl --user start sunay-llm")
    if cfg["stt"]["mode"] == "server":
        root = cfg["stt"]["server_url"].rsplit("/", 1)[0] + "/"
        check(f"Speech recognition at {root}", _http_ok(root), "systemctl --user start sunay-stt")
    else:
        check("whisper-cli", Path(config.expand(cfg["stt"]["cli"])).exists(), "run scripts/install.sh")
    check("Piper voice", Path(config.expand(cfg["tts"]["piper"])).exists(), "run scripts/install.sh")
    voice = Path(config.expand(cfg["tts"]["voice_dir"])) / f"{cfg['tts']['voice']}.onnx"
    check(f"Voice file {voice.name}", voice.exists(), "run scripts/install.sh")
    print("All good." if all(checks) else "Some pieces are missing (see the arrows).")
    return 0 if all(checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sunay-voice", description="Sunay OS voice settings assistant")
    parser.add_argument("--config", help="config file (default ~/.config/sunay-voice/config.toml)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("daemon", help="run the assistant in the background (with its window)")
    sub.add_parser("talk", help="start/stop listening (bind this to a key)")
    sub.add_parser("dictate", help="transcribe speech for review and copying")
    p = sub.add_parser("explain-window", help="explain text from the active window locally")
    p.add_argument("--delay", type=int, choices=range(0, 11), default=3,
                   metavar="SECONDS", help="time to focus the target window (0–10, default 3)")
    p = sub.add_parser("search", help="rank text files using a local embedding server")
    p.add_argument("folder")
    p.add_argument("query")
    p.add_argument("--endpoint", required=True, help="loopback OpenAI-compatible embeddings URL")
    p.add_argument("--model", required=True)
    recovery = sub.add_parser("recovery", help="snapshot or restore Sunay user configuration")
    recovery_actions = recovery.add_subparsers(dest="recovery_action", required=True)
    recovery_actions.add_parser("list")
    recovery_actions.add_parser("snapshot")
    p = recovery_actions.add_parser("restore")
    p.add_argument("snapshot_id")
    p = sub.add_parser("type", help="send a typed request to the running assistant")
    p.add_argument("text", nargs="+")
    sub.add_parser("undo", help="undo the last change")
    p = sub.add_parser("history", help="show what can be undone")
    p.add_argument("--log", action="store_true", help="show the full action log")
    sub.add_parser("privacy", help="open the local privacy dashboard")
    p = sub.add_parser("ai", help="enable, disable, or check Sunay AI")
    p.add_argument("action", choices=("on", "off", "status"))
    coding = sub.add_parser("coding", help="connect to Claude Code or Codex CLI")
    coding_actions = coding.add_subparsers(dest="coding_action")
    p = coding_actions.add_parser("status")
    p.add_argument("provider", choices=("claude", "codex"), nargs="?")
    p = coding_actions.add_parser("connect")
    p.add_argument("provider", choices=("claude", "codex"))
    p = coding_actions.add_parser("install")
    p.add_argument("provider", choices=("claude", "codex"))
    p = coding_actions.add_parser("open")
    p.add_argument("provider", choices=("claude", "codex"))
    p.add_argument("folder", nargs="?", default=".")
    p.add_argument("--resume", metavar="SESSION_ID")
    p = sub.add_parser("try", help="type requests in the terminal (no window, no microphone)")
    p.add_argument("text", nargs="*")
    p.add_argument("--speak", action="store_true", help="also speak the answer with Piper")
    sub.add_parser("listen", help="one voice request in the terminal (no window)")
    p = sub.add_parser("eval", help="score the model on the test phrasings (changes nothing)")
    p.add_argument("--phrases", default=str(Path(__file__).resolve().parent / "phrases.toml"),
                   help="test phrasings file (default: the built-in sunay_voice/phrases.toml)")
    p.add_argument("--gate", type=float, default=0.8)
    p.add_argument("-v", "--verbose", action="store_true")
    sub.add_parser("doctor", help="check that every piece is installed and running")
    p = sub.add_parser("gateway", help="serve the Ollama-compatible API in front of llama-server")
    p.add_argument("--port", type=int, default=11434)
    p = sub.add_parser("shortcut", help="bind the talk key on GNOME or Xfce")
    p.add_argument("--binding", help="e.g. '<Primary><Alt>v' (default from config)")
    sub.add_parser("config", help="print the settings in use")

    args = parser.parse_args(argv)
    from .power import disabled, set_power

    if args.cmd == "ai":
        return set_power(args.action)
    if args.cmd == "recovery":
        from .recovery import run

        try:
            return run(args.recovery_action, getattr(args, "snapshot_id", None))
        except (OSError, ValueError) as exc:
            print(f"Recovery could not finish: {exc}", file=sys.stderr)
            return 1
    if args.cmd == "coding":
        from .coding import run_cli
        return run_cli(args)
    if args.cmd in {"daemon", "gateway", "talk", "dictate", "type", "listen", "try", "eval",
                    "search", "explain-window"} and disabled():
        if args.cmd in {"daemon", "gateway"}:
            return 0
        print("Sunay AI is disabled. Run sunay-voice ai on to enable it.")
        return 1
    cfg = config.load(args.config)

    if args.cmd == "search":
        from .semantic_search import search

        try:
            for score, path in search(args.folder, args.query, args.endpoint, args.model):
                print(f"{score:.3f}  {str(path)!r}")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(f"Search could not finish: {exc}", file=sys.stderr)
            return 1
        return 0
    if args.cmd == "explain-window":
        from .llm import LLM, LLMError
        from .window_capture import read_window

        print(f"Focus the window to explain. Reading accessible text in {args.delay} seconds.",
              file=sys.stderr)
        time.sleep(args.delay)
        try:
            print(LLM(cfg["llm"]).explain(read_window()))
        except (OSError, ValueError, LLMError) as exc:
            print(exc, file=sys.stderr)
            return 1
        return 0

    if args.cmd == "daemon":
        from .daemon import Daemon
        Daemon(cfg).run()
        return 0
    if args.cmd == "talk":
        return cmd_client("talk")
    if args.cmd == "dictate":
        return cmd_client("dictate")
    if args.cmd == "type":
        return cmd_client("type " + " ".join(args.text))
    if args.cmd == "undo":
        return cmd_undo(cfg, args)
    if args.cmd == "history":
        return cmd_history(cfg, args)
    if args.cmd == "privacy":
        from .privacy import show_dashboard
        return show_dashboard(cfg)
    if args.cmd == "try":
        return cmd_try(cfg, args)
    if args.cmd == "listen":
        return cmd_listen(cfg, args)
    if args.cmd == "eval":
        from .evaluate import run_eval
        return 0 if run_eval(cfg, Path(args.phrases), args.gate, args.verbose) else 1
    if args.cmd == "doctor":
        return cmd_doctor(cfg, args)
    if args.cmd == "gateway":
        from .gateway import serve
        serve(port=args.port, upstream=cfg["llm"]["base_url"])
        return 0
    if args.cmd == "shortcut":
        from .shortcut import install_shortcut
        print(install_shortcut(args.binding or cfg["ui"]["shortcut"]))
        return 0
    if args.cmd == "config":
        if cfg["llm"].get("api_key"):
            cfg["llm"]["api_key"] = "[redacted]"
        print(json.dumps(cfg, indent=2))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
