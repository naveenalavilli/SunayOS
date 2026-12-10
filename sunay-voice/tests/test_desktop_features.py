from types import SimpleNamespace

import pytest

from sunay_voice import recovery, semantic_search, window_capture


def test_recovery_can_replace_a_broken_config(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    config = recovery.config_home() / "config.toml"
    config.parent.mkdir(parents=True)
    config.write_text('profile = "lite"')
    snapshot = recovery.save_configuration()
    config.write_text("[broken")
    previous = recovery.restore_configuration(snapshot)
    assert config.read_text() == 'profile = "lite"'
    assert (recovery.state_home() / "snapshots" / f"{previous}.toml").read_text() == "[broken"
    with pytest.raises(ValueError):
        recovery.restore_configuration("../../config")


def test_semantic_search_limits_scope_and_ranks_vectors(tmp_path, monkeypatch):
    (tmp_path / "trip.txt").write_text("Boarding passes and a hotel")
    (tmp_path / "notes.md").write_text("Paint and tiles")
    (tmp_path / ".hidden.txt").write_text("secret")
    (tmp_path / "image.png").write_text("ignored")

    def fake_embeddings(endpoint, model, values):
        assert "secret" not in " ".join(values)
        return [[1, 0] if "Paint" not in value else [0, 1] for value in values]

    monkeypatch.setattr(semantic_search, "embeddings", fake_embeddings)
    results = semantic_search.search(tmp_path, "travel arrangements", "unused", "fixture")
    assert [path.name for _, path in results] == ["trip.txt", "notes.md"]


def test_semantic_search_rejects_remote_endpoint():
    with pytest.raises(ValueError, match="local endpoint"):
        semantic_search.embeddings("https://example.invalid/v1/embeddings", "fixture", ["text"])


class Node:
    def __init__(self, name, role, states=(), children=()):
        self.name, self.role, self.states, self.children = name, role, states, children

    def get_state_set(self):
        return SimpleNamespace(contains=lambda state: state in self.states)

    def get_child_count(self):
        return len(self.children)

    def get_child_at_index(self, index):
        return self.children[index]

    def get_role(self):
        return self.role

    def get_text_iface(self):
        return None

    def get_name(self):
        return self.name


def test_capture_reads_only_active_visible_noneditable_nodes():
    password = Node("secret", "password", ("showing",))
    editable = Node("private draft", "label", ("showing", "editable"))
    label = Node("Connection error", "label", ("showing",))
    active = Node("Browser", "frame", ("active", "showing"), (password, editable, label))
    inactive = Node("Other window", "frame", ("showing",))
    app = Node("App", "app", children=(active, inactive))
    root = Node("Desktop", "desktop", children=(app,))
    atspi = SimpleNamespace(
        get_desktop=lambda _: root,
        Role=SimpleNamespace(FRAME="frame", WINDOW="window", DIALOG="dialog", PASSWORD_TEXT="password"),
        StateType=SimpleNamespace(ACTIVE="active", EDITABLE="editable", SHOWING="showing"),
    )
    assert window_capture.capture_active_window(atspi) == "Browser\nConnection error"
