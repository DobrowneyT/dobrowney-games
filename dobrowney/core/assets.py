"""Files shipped with the games (images, sounds): in the repository / install folder, or
inside the bundle when running as a downloaded executable (PyInstaller, #40)."""
from __future__ import annotations

import sys
from pathlib import Path


def find_root() -> Path:
    bundle = getattr(sys, "_MEIPASS", None)          # set by PyInstaller's bootloader
    if getattr(sys, "frozen", False) and bundle:
        return Path(bundle)
    return Path(__file__).resolve().parents[2]


ROOT = find_root()
ASSETS = ROOT / "assets"


def asset(*parts: str) -> Path:
    return ASSETS.joinpath(*parts)
