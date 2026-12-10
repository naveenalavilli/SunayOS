from subprocess import CompletedProcess

import pytest

from sunay_voice import cli, coding


def test_status_uses_provider_command_and_discards_credential_output(monkeypatch, capsys):
    monkeypatch.setattr(coding, "executable", lambda provider: f"/test/{provider}")
    calls = []

    def run(command, **kwargs):
        calls.append((command, kwargs))
        return CompletedProcess(command, 0)

    monkeypatch.setattr(coding.subprocess, "run", run)
    assert cli.main(["coding", "status"]) == 0
    assert [command for command, _ in calls] == [
        ["/test/claude", "auth", "status"], ["/test/codex", "login", "status"],
    ]
    assert all(options["stdout"] == options["stderr"] == coding.subprocess.DEVNULL
               for _, options in calls)
    assert capsys.readouterr().out == "Claude Code is signed in.\nCodex CLI is signed in.\n"


@pytest.mark.parametrize(("provider", "resume"), [
    ("claude", "--resume"), ("codex", "resume"),
])
def test_resume_in_explicit_project_does_not_use_a_shell(tmp_path, monkeypatch, provider, resume):
    monkeypatch.setattr(coding, "executable", lambda _: f"/test/{provider}")
    project = tmp_path / "a project with spaces"
    project.mkdir()
    calls = []

    def run(command, **kwargs):
        calls.append((command, kwargs))
        return CompletedProcess(command, 0)

    monkeypatch.setattr(coding.subprocess, "run", run)
    assert cli.main(["coding", "open", provider, str(project), "--resume", "test-session"]) == 0
    assert calls == [([f"/test/{provider}", resume, "test-session"], {"cwd": project.resolve()})]
    with pytest.raises(ValueError, match="without spaces or options"):
        coding.session_command(provider, "open", str(project), "--invalid-option")


def test_xfce_terminal_keeps_folder_and_arguments_separate(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "XFCE")
    monkeypatch.setattr(coding.shutil, "which", lambda name: f"/test/{name}")
    assert coding.terminal_command(["/test/claude", "auth", "login"], tmp_path) == [
        "/test/xfce4-terminal", f"--working-directory={tmp_path}", "--execute",
        "/test/claude", "auth", "login",
    ]


def test_install_selects_official_package_and_separate_user_prefix(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setattr(coding.shutil, "which", lambda name: f"/test/{name}")
    for provider, package in (("claude", "@anthropic-ai/claude-code"),
                              ("codex", "@openai/codex")):
        command, folder = coding.session_command(provider, "install")
        assert command == ["/test/npm", "install", "--global", "--prefix",
                           str(tmp_path / "sunay-voice/coding-tools"),
                           "--engine-strict", "--registry=https://registry.npmjs.org", package]
        assert folder == coding.Path.home()
