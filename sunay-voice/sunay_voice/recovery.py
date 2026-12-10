"""Private snapshots of Sunay's user configuration."""
import os
import re
import tempfile
import tomllib
from uuid import uuid4

from .config import config_home, state_home


def write_private(path, content):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as staged:
        temp = path.parent / os.path.basename(staged.name)
        try:
            staged.write(content)
            staged.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def save_configuration():
    config = config_home() / "config.toml"
    if not config.is_file():
        raise ValueError("Run Sunay setup before creating a configuration snapshot.")
    content = config.read_bytes()
    return store_snapshot(content)


def store_snapshot(content):
    snapshot = state_home() / "snapshots" / f"{uuid4().hex}.toml"
    write_private(snapshot, content)
    return snapshot.stem


def restore_configuration(snapshot_id):
    if not re.fullmatch("[0-9a-f]{32}", snapshot_id):
        raise ValueError("Enter a snapshot ID shown by sunay-voice recovery list.")
    snapshot = state_home() / "snapshots" / (snapshot_id + ".toml")
    content = snapshot.read_bytes()
    tomllib.loads(content.decode("utf-8"))
    config = config_home() / "config.toml"
    previous = store_snapshot(config.read_bytes()) if config.is_file() else None
    write_private(config, content)
    return previous


def run(action, snapshot_id=None):
    if action == "list":
        for path in sorted((state_home() / "snapshots").glob("*.toml"),
                           key=lambda item: item.stat().st_mtime, reverse=True):
            print(path.stem)
    elif action == "snapshot":
        print(save_configuration())
    else:
        previous = restore_configuration(snapshot_id)
        if previous:
            print(f"Previous configuration snapshot: {previous}")
        print("Sunay configuration restored. Sign out and back in to reload it.")
    return 0
