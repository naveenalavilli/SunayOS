from sunay_voice.assistant import Assistant
from sunay_voice.history import History
from sunay_voice.llm import Decision, LLMError, parse_message
from sunay_voice.tools import build_tools

from .fakes import FakeSystem

CFG = {"llm": {"base_url": "http://x/v1"}, "ui": {"confirm_changes": True}, "tools": {}}


class ScriptedLLM:
    def __init__(self, *decisions):
        self.decisions = list(decisions)

    def decide(self, text, tools):
        d = self.decisions.pop(0)
        if isinstance(d, Exception):
            raise d
        return d


def make(tmp_path, *decisions, system=None):
    s = system or FakeSystem()
    return s, Assistant(CFG, tools=build_tools(s), llm=ScriptedLLM(*decisions), history=History(tmp_path))


def test_change_is_confirmed_applied_and_undone(tmp_path):
    s, a = make(tmp_path, Decision("set_dark_mode", {"enabled": True}), Decision("undo_last", {}))
    asked = []
    out = a.handle_text("dark mode please", confirm=lambda plan: asked.append(plan.preview) or True)
    assert out.kind == "done" and out.can_undo and asked == ["Turn on dark mode"]
    assert s.gsettings[("org.gnome.desktop.interface", "color-scheme")] == "'prefer-dark'"
    out = a.handle_text("undo that", confirm=lambda p: True)
    assert out.kind == "undone"
    assert s.gsettings[("org.gnome.desktop.interface", "color-scheme")] == "'default'"
    log = (tmp_path / "actions.log").read_text()
    assert '"event": "applied"' in log and '"event": "undone"' in log


def test_saying_no_changes_nothing(tmp_path):
    s, a = make(tmp_path, Decision("set_wifi", {"enabled": False}))
    out = a.handle_text("wifi off", confirm=lambda plan: False)
    assert out.kind == "declined" and s.wifi is True
    assert History(tmp_path).items() == []


def test_open_app_does_not_ask(tmp_path):
    s, a = make(tmp_path, Decision("open_app", {"name": "zzz-no-such-app"}))
    out = a.handle_text("open zzz", confirm=lambda plan: (_ for _ in ()).throw(AssertionError("asked")))
    assert out.kind == "error" and "couldn't find" in out.message


def test_reply_without_tool(tmp_path):
    _, a = make(tmp_path, Decision(None, {}, reply="I can help with dark mode, text size, volume, Wi-Fi and apps."))
    assert a.handle_text("tell me a joke", confirm=lambda p: True).kind == "reply"


def test_model_down(tmp_path):
    _, a = make(tmp_path, LLMError("down"))
    assert a.handle_text("dark mode", confirm=lambda p: True).kind == "error"


def test_already_set_is_no_op(tmp_path):
    _, a = make(tmp_path, Decision("set_wifi", {"enabled": True}))
    assert a.handle_text("wifi on", confirm=lambda p: True).kind == "no_op"


def test_nothing_to_undo(tmp_path):
    _, a = make(tmp_path)
    assert a.undo().kind == "error"


def test_parse_proper_tool_call():
    msg = {"tool_calls": [{"function": {"name": "set_volume", "arguments": '{"action": "up"}'}}]}
    d = parse_message(msg, {"set_volume"})
    assert (d.tool, d.args) == ("set_volume", {"action": "up"})


def test_parse_tool_call_in_text_qwen_style():
    msg = {"content": '<think>\n</think>\n<tool_call>\n{"name": "set_wifi", "arguments": {"enabled": false}}\n</tool_call>'}
    d = parse_message(msg, {"set_wifi"})
    assert (d.tool, d.args) == ("set_wifi", {"enabled": False})


def test_parse_rejects_unknown_tool():
    msg = {"tool_calls": [{"function": {"name": "run_shell", "arguments": '{"cmd": "rm -rf /"}'}}],
           "content": "ok"}
    d = parse_message(msg, {"set_wifi"})
    assert d.tool is None and d.reply == "ok"
