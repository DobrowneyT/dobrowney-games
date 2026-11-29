"""Where each game keeps the player's files: ~/.local/share/dobrowney-games/GAME/.

Saves live in the player's own home, never in the game folder, so updating or
reinstalling a game never touches them.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path


def data_home() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"))


def game_dir(game: str, moved_from: str | None = None) -> Path:
    """The folder for GAME's saves. `moved_from` names an older folder under
    ~/.local/share whose files are moved here the first time (once)."""
    new = data_home() / "dobrowney-games" / game
    if moved_from and not new.exists():
        old = data_home() / moved_from
        if old.is_dir():
            new.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(old), str(new))
    return new
