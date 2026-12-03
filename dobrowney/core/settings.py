"""Settings shared by every game (sound volume, mute, ...), in one small JSON file:
settings.json in Dobrowney Games' data folder (saves.py: ~/.local/share/dobrowney-games
on Linux, %APPDATA%\\dobrowney-games on Windows, ~/Library/Application Support/dobrowney-games
on macOS). Turning the sound off in one game turns it off in all of them.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from . import saves


def default_path() -> Path:
    return saves.data_root() / "settings.json"


def load(path: Path | None = None) -> dict:
    """The saved settings; {} when there are none yet or the file is broken."""
    try:
        data = json.loads((path or default_path()).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save(changes: dict, path: Path | None = None) -> None:
    """Store `changes`, keeping every other setting already in the file."""
    path = path or default_path()
    data = load(path)
    data.update(changes)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1, sort_keys=True), encoding="utf-8")
        os.replace(tmp, path)
    except OSError:
        pass        # a read-only home must never stop a game
