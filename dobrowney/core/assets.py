"""Files shipped with the games (images, sounds), found relative to the repository."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]      # the repository / install folder
ASSETS = ROOT / "assets"


def asset(*parts: str) -> Path:
    return ASSETS.joinpath(*parts)
