"""Enable or pause Sunay AI for this desktop account."""
from __future__ import annotations

import os
import subprocess
import sys

from .config import config_home
from .daemon import send

ENGINES = ("sunay-llm.service", "sunay-stt.service")
GATEWAY = "sunay-gateway.service"


def disabled() -> bool:
    return (config_home() / "disabled").exists()


def set_power(action: str) -> int:
    marker = config_home() / "disabled"
    if action == "status":
        print("Sunay AI is disabled for this account." if disabled()
              else "Sunay AI is enabled for this account.")
        return 0

    ctl = ["systemctl", "--user"]
    try:
        if action == "off":
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.touch()
            shutdown_error = None
            try:
                reply = send("shutdown")
                if reply not in {"stopping", ""}:
                    shutdown_error = "Sign out to close the running assistant."
            except (FileNotFoundError, ConnectionRefusedError):
                pass
            except OSError:
                shutdown_error = "The assistant did not respond. Sign out to close it."
            subprocess.run([*ctl, "stop", GATEWAY, *ENGINES], check=True)
            if shutdown_error:
                print(shutdown_error, file=sys.stderr)
                return 1
            print("Sunay AI is disabled for this account.")
            return 0

        marker.unlink(missing_ok=True)
        subprocess.run([*ctl, "start", *ENGINES], check=True)
        gateway = subprocess.run([*ctl, "is-enabled", "--quiet", GATEWAY], check=False)
        if gateway.returncode == 0:
            subprocess.run([*ctl, "start", GATEWAY], check=True)
        if os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"):
            subprocess.Popen([sys.executable, "-m", "sunay_voice", "daemon"],
                             start_new_session=True, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("Sunay AI is enabled for this account.")
        return 0
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"Sunay could not finish switching AI {action}: {exc}", file=sys.stderr)
        return 1
