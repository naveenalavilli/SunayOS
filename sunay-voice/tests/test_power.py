from subprocess import CompletedProcess

from sunay_voice import cli, power


def test_ai_off_persists_and_blocks_requests(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    calls = []
    monkeypatch.setattr(power, "send", lambda command: calls.append(command) or "stopping")
    monkeypatch.setattr(power.subprocess, "run", lambda argv, **kwargs: calls.append(argv))

    assert cli.main(["ai", "off"]) == 0
    assert power.disabled()
    assert calls == ["shutdown", ["systemctl", "--user", "stop", power.GATEWAY, *power.ENGINES]]
    assert cli.main(["daemon"]) == 0
    assert cli.main(["listen"]) == 1


def test_ai_on_respects_gateway_selection(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    folder = tmp_path / "sunay-voice"
    folder.mkdir()
    (folder / "disabled").touch()
    calls = []

    def run(argv, **kwargs):
        calls.append(argv[2:])
        return CompletedProcess(argv, returncode=1 if "is-enabled" in argv else 0)

    monkeypatch.setattr(power.subprocess, "run", run)
    assert cli.main(["ai", "on"]) == 0
    assert not power.disabled()
    assert calls == [["start", *power.ENGINES], ["is-enabled", "--quiet", power.GATEWAY]]
