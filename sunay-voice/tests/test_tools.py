import pytest

from sunay_voice.tools import ToolError, build_tools
from sunay_voice.tools.open_app import App, OpenApp, find_app, installed_apps

from .fakes import FakeSystem


def run(tool, **args):
    plan = tool.plan(tool.validate(args))
    return plan, tool.apply(plan)


def test_dark_mode_gnome_and_undo():
    s = FakeSystem("gnome")
    tool = build_tools(s)["set_dark_mode"]
    plan, result = run(tool, enabled=True)
    assert plan.preview == "Turn on dark mode" and not plan.no_op
    assert s.gsettings[("org.gnome.desktop.interface", "color-scheme")] == "'prefer-dark'"
    assert s.gsettings[("org.gnome.desktop.interface", "gtk-theme")] == "'Yaru-dark'"
    assert tool.plan({"enabled": True}).no_op
    tool.restore(result.undo_state)
    assert s.gsettings[("org.gnome.desktop.interface", "color-scheme")] == "'default'"
    assert s.gsettings[("org.gnome.desktop.interface", "gtk-theme")] == "'Yaru'"


def test_dark_mode_xfce_falls_back_to_adwaita(monkeypatch):
    s = FakeSystem("xfce")
    tool = build_tools(s)["set_dark_mode"]
    monkeypatch.setattr("sunay_voice.tools.dark_mode._theme_exists", lambda name: False)
    _, result = run(tool, enabled="on")
    assert s.xfconf[("xsettings", "/Net/ThemeName")] == "Adwaita-dark"
    _, _ = run(tool, enabled=False)
    assert s.xfconf[("xsettings", "/Net/ThemeName")] == "Adwaita"
    tool.restore(result.undo_state)
    assert s.xfconf[("xsettings", "/Net/ThemeName")] == "Greybird"


def test_dark_mode_xfce_uses_matching_dark_theme(monkeypatch):
    s = FakeSystem("xfce")
    monkeypatch.setattr("sunay_voice.tools.dark_mode._theme_exists", lambda name: name == "Greybird-dark")
    run(build_tools(s)["set_dark_mode"], enabled=True)
    assert s.xfconf[("xsettings", "/Net/ThemeName")] == "Greybird-dark"


def test_text_size_gnome_steps_and_limits():
    s = FakeSystem("gnome")
    tool = build_tools(s, {"text_scale_step": 0.25, "text_scale_max": 2.0})["set_text_size"]
    plan, result = run(tool, action="bigger")
    assert plan.preview == "Change text size from 100% to 125%"
    assert s.gsettings[("org.gnome.desktop.interface", "text-scaling-factor")] == "1.25"
    run(tool, action="set", percent=500)          # clamped by the schema to 200
    assert s.gsettings[("org.gnome.desktop.interface", "text-scaling-factor")] == "2.00"
    tool.restore(result.undo_state)
    assert s.gsettings[("org.gnome.desktop.interface", "text-scaling-factor")] == "1.00"


def test_text_size_xfce_uses_dpi():
    s = FakeSystem("xfce")
    tool = build_tools(s)["set_text_size"]
    run(tool, action="bigger")
    assert s.xfconf[("xsettings", "/Xft/DPI")] == "120"
    run(tool, action="reset")
    assert s.xfconf[("xsettings", "/Xft/DPI")] == "96"


def test_text_size_set_needs_percent():
    tool = build_tools(FakeSystem())["set_text_size"]
    with pytest.raises(ToolError):
        tool.plan(tool.validate({"action": "set"}))


@pytest.mark.parametrize("backend", ["wpctl", "pactl"])
def test_volume(backend):
    s = FakeSystem(audio=backend)
    tool = build_tools(s)["set_volume"]
    plan, result = run(tool, action="up")
    assert plan.preview == "Change volume from 40% to 50%"
    assert round(s.volume, 2) == 0.5
    run(tool, action="mute")
    assert s.muted
    plan, _ = run(tool, action="unmute")
    assert plan.preview.startswith("Unmute") and not s.muted
    run(tool, action="set", percent=30)
    assert round(s.volume, 2) == 0.3
    tool.restore(result.undo_state)
    assert round(s.volume, 2) == 0.4 and not s.muted


def test_wifi_warns_when_online():
    s = FakeSystem()
    tool = build_tools(s)["set_wifi"]
    plan = tool.plan({"enabled": False})
    assert "internet will stop" in plan.warning
    result = tool.apply(plan)
    assert s.wifi is False
    tool.restore(result.undo_state)
    assert s.wifi is True
    assert tool.plan({"enabled": True}).no_op


def test_unknown_desktop_is_refused():
    tool = build_tools(FakeSystem("unknown"))["set_dark_mode"]
    with pytest.raises(ToolError):
        tool.plan({"enabled": True})


def test_validate_drops_unknown_args_and_rejects_bad_enum():
    tool = build_tools(FakeSystem())["set_volume"]
    assert tool.validate({"action": "up", "command": "rm -rf /"}) == {"action": "up"}
    with pytest.raises(ToolError):
        tool.validate({"action": "explode"})
    with pytest.raises(ToolError):
        tool.validate({})


APPS = [App("firefox_firefox", "Firefox", "/a/firefox.desktop", "Web Browser", "Internet;WWW;"),
        App("org.gnome.Calculator", "Calculator", "/a/calc.desktop", "", "calculation;arithmetic;"),
        App("org.gnome.TextEditor", "Text Editor", "/a/te.desktop", "Text Editor", "notepad;"),
        App("org.gnome.Nautilus", "Files", "/a/files.desktop", "File Manager", "folder;"),
        App("code", "Visual Studio Code", "/a/code.desktop", "Text Editor", "vscode;")]


@pytest.mark.parametrize("query,expected", [
    ("firefox", "Firefox"), ("calculater", "Calculator"), ("browser", "Firefox"),
    ("text editor", "Text Editor"), ("files", "Files"), ("notepad", "Text Editor"), ("vscode", "Visual Studio Code"),
])
def test_find_app(query, expected):
    assert find_app(query, APPS).name == expected


def test_find_app_none():
    assert find_app("photoshop", APPS) is None


def test_open_app_launches_with_gio():
    s = FakeSystem()
    tool = OpenApp(s, apps=APPS)
    plan, result = run(tool, name="calculator")
    assert plan.tier == "read" and result.undo_state is None
    assert s.spawned == [["gio", "launch", "/a/calc.desktop"]]


def test_installed_apps_reads_desktop_files(tmp_path):
    (tmp_path / "a.desktop").write_text("[Desktop Entry]\nType=Application\nName=Alpha\nExec=alpha\n")
    (tmp_path / "hidden.desktop").write_text("[Desktop Entry]\nType=Application\nName=H\nNoDisplay=true\n")
    (tmp_path / "broken.desktop").write_text("not an ini file")
    apps = installed_apps([tmp_path])
    assert [a.name for a in apps] == ["Alpha"]
