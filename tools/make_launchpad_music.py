"""Build assets/launchpad/music/*.ogg, the launch pad's tune (developer tool, like
make_klondike_sounds.py, whose music settings it shares: same loudness, fades, format).

    python3 tools/make_launchpad_music.py SOURCES

SOURCES/music/ holds the Wikimedia Commons recording named below (CREDITS.md links it).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_klondike_sounds import make_music  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "assets" / "launchpad" / "music"
MUSIC = {"title": ("Scott_Joplin_-_The_Entertainer_(1902).ogg", 0, 140)}

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    make_music(Path(sys.argv[1]), MUSIC, OUT)
