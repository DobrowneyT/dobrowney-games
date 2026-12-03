"""Where each game keeps the player's files, in each system's usual place:

    Linux     ~/.local/share/dobrowney-games/GAME/   ($XDG_DATA_HOME if set)
    Windows   %APPDATA%\\dobrowney-games\\GAME\\
    macOS     ~/Library/Application Support/dobrowney-games/GAME/

Saves live in the player's own home, never in the game folder, so updating or
reinstalling a game never touches them.
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

APP = "dobrowney-games"


def data_home(platform: str | None = None) -> Path:
    """The folder where programs keep their users' data on this system."""
    platform = platform or sys.platform
    home = Path(os.path.expanduser("~"))
    if platform.startswith("win"):
        return Path(os.environ.get("APPDATA") or home / "AppData" / "Roaming")
    if platform == "darwin":
        return home / "Library" / "Application Support"
    return Path(os.environ.get("XDG_DATA_HOME") or home / ".local" / "share")


def data_root(platform: str | None = None) -> Path:
    """Dobrowney Games' own folder: the settings file, and a folder for each game."""
    return data_home(platform) / APP


def game_dir(game: str, moved_from: str | None = None) -> Path:
    """The folder for GAME's saves. `moved_from` names an older folder in the data
    home whose files are moved here the first time (once)."""
    new = data_root() / game
    if moved_from and not new.exists():
        old = data_home() / moved_from
        if old.is_dir():
            new.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(old), str(new))
    return new
