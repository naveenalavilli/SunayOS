"""Open provider-owned coding sessions without accessing provider credentials."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

PROVIDERS = {
    "claude": ("Claude Code", ("auth", "status"), ("auth", "login"), ("--resume",)),
    "codex": ("Codex CLI", ("login", "status"), ("login",), ("resume",)),
}
PACKAGES = {"claude": "@anthropic-ai/claude-code", "codex": "@openai/codex"}


def install_prefix() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") \
        / "sunay-voice" / "coding-tools"


def install_command(provider: str) -> tuple[list[str], Path]:
    npm = shutil.which("npm")
    if npm is None:
        raise ValueError("Install Node.js 22 or newer and npm, then try again.")
    return [
        npm, "install", "--global", "--prefix", str(install_prefix()),
        "--engine-strict", "--registry=https://registry.npmjs.org", PACKAGES[provider],
    ], Path.home()


def executable(provider: str) -> str | None:
    path = shutil.which(provider, path=os.pathsep.join(
        [str(install_prefix() / "bin"), str(Path.home() / ".local/bin"), os.environ.get("PATH", "")]
    ))
    return str(Path(path).absolute()) if path else None


def connection_status(provider: str) -> str:
    name, status, _, _ = PROVIDERS[provider]
    path = executable(provider)
    if path is None:
        return f"{name} is not installed."
    try:
        result = subprocess.run([path, *status], cwd=Path.home(), stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8)
    except (OSError, subprocess.TimeoutExpired):
        return f"Could not check {name} sign-in."
    if result.returncode == 0:
        return f"{name} is signed in."
    return f"{name} sign-in could not be confirmed."


def session_command(provider: str, action: str, folder: str | None = None,
                    session: str | None = None) -> tuple[list[str], Path]:
    if action == "install":
        return install_command(provider)
    name, _, login, resume = PROVIDERS[provider]
    path = executable(provider)
    if path is None:
        raise ValueError(f"Install {name} from its official source first.")
    if action == "connect":
        return [path, *login], Path.home()
    directory = Path(folder or ".").expanduser().resolve(strict=True)
    if not directory.is_dir():
        raise ValueError("Choose a project folder.")
    if session:
        if session.startswith("-") or any(c.isspace() for c in session):
            raise ValueError("Enter a session ID without spaces or options.")
        return [path, *resume, session], directory
    return [path], directory


def terminal_command(command: list[str], directory: Path) -> list[str]:
    terminals = [
        ("ptyxis", "--new-window", f"--working-directory={directory}", "--"),
        ("gnome-terminal", f"--working-directory={directory}", "--"),
        ("xfce4-terminal", f"--working-directory={directory}", "--execute"),
    ]
    if "xfce" in os.environ.get("XDG_CURRENT_DESKTOP", "").lower():
        terminals.insert(0, terminals.pop())
    for executable_name, *options in terminals:
        if terminal := shutil.which(executable_name):
            return [terminal, *options, *command]
    raise ValueError("Open a terminal and use sunay-voice coding connect or coding open.")


def run_cli(args) -> int:
    if args.coding_action is None:
        from .coding_ui import show_connections

        return show_connections()
    if args.coding_action == "status":
        for provider in ([args.provider] if args.provider else PROVIDERS):
            print(connection_status(provider))
        return 0
    try:
        command, directory = session_command(
            args.provider, args.coding_action, getattr(args, "folder", None),
            getattr(args, "resume", None),
        )
        return subprocess.run(command, cwd=directory).returncode
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1
