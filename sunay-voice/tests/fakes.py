"""A pretend desktop so the tools can be tested without GNOME, Xfce, PipeWire or Wi-Fi."""
from __future__ import annotations

import re

from sunay_voice.system import CommandError, System


class FakeSystem(System):
    def __init__(self, desktop: str = "gnome", audio: str = "wpctl"):
        self._desktop = desktop
        self.audio = audio
        self.calls: list[list[str]] = []
        self.spawned: list[list[str]] = []
        self.gsettings = {
            ("org.gnome.desktop.interface", "color-scheme"): "'default'",
            ("org.gnome.desktop.interface", "gtk-theme"): "'Yaru'",
            ("org.gnome.desktop.interface", "text-scaling-factor"): "1.0",
            ("org.gnome.settings-daemon.plugins.media-keys", "custom-keybindings"): "@as []",
        }
        self.xfconf = {("xsettings", "/Net/ThemeName"): "Greybird"}
        self.volume, self.muted = 0.40, False
        self.wifi, self.wifi_connected = True, True

    def desktop(self) -> str:
        return self._desktop

    def which(self, name: str):
        return f"/usr/bin/{name}" if name == self.audio else None

    def spawn(self, argv):
        self.spawned.append(list(argv))

    def run(self, argv, check=True):
        argv = list(argv)
        self.calls.append(argv)
        cmd = argv[0]
        if cmd == "gsettings":
            if argv[1] == "get":
                return self.gsettings[(argv[2], argv[3])]
            self.gsettings[(argv[2], argv[3])] = argv[4] if argv[4][:1] in "[@0123456789" else f"'{argv[4]}'"
            return ""
        if cmd == "xfconf-query":
            key = (argv[2], argv[4])
            if "-s" in argv:
                self.xfconf[key] = argv[argv.index("-s") + 1]
                return ""
            return self.xfconf.get(key, "")
        if cmd == "wpctl":
            if argv[1] == "get-volume":
                return f"Volume: {self.volume:.2f}" + (" [MUTED]" if self.muted else "")
            if argv[1] == "set-volume":
                self.volume = float(argv[3])
            if argv[1] == "set-mute":
                self.muted = argv[3] == "1"
            return ""
        if cmd == "pactl":
            if argv[1] == "get-sink-volume":
                return f"Volume: front-left: 1 / {round(self.volume * 100)}% / -1 dB"
            if argv[1] == "get-sink-mute":
                return "Mute: yes" if self.muted else "Mute: no"
            if argv[1] == "set-sink-volume":
                self.volume = int(re.sub(r"\D", "", argv[3])) / 100
            if argv[1] == "set-sink-mute":
                self.muted = argv[3] == "1"
            return ""
        if cmd == "nmcli":
            if argv[1:] == ["radio", "wifi"]:
                return "enabled" if self.wifi else "disabled"
            if argv[1:3] == ["radio", "wifi"]:
                self.wifi = argv[3] == "on"
                return ""
            if "device" in argv:
                state = "connected" if self.wifi and self.wifi_connected else "unavailable"
                return f"ethernet:unavailable\nwifi:{state}\nloopback:connected (externally)"
        raise CommandError(f"unexpected command {argv}")
