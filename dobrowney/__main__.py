"""Start the launch pad or one game:

    python3 -m dobrowney              the launch pad
    python3 -m dobrowney klondike     one game
    python3 -m dobrowney --list       the games' ids
    add --window to play in a window instead of full screen
"""
from __future__ import annotations

import argparse
import os
import sys


def main(argv: list[str] | None = None) -> None:
    from . import games
    ap = argparse.ArgumentParser(prog="dobrowney", description="Dobrowney Games")
    ap.add_argument("game", nargs="?", default="launchpad",
                    help="launchpad (default) or a game id: " + ", ".join(g.id for g in games.GAMES))
    ap.add_argument("--window", action="store_true", help="play in a window, not full screen")
    ap.add_argument("--list", action="store_true", help="print the game ids and stop")
    ap.add_argument("--self-test", metavar="FILE", help=argparse.SUPPRESS)   # selftest.py
    ap.add_argument("--no-child", action="store_true", help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    if args.self_test:
        from .selftest import main as self_test
        sys.exit(self_test(args.self_test, child=not args.no_child))
    if args.list:
        for g in games.GAMES:
            print(f"{g.id}\t{g.title}")
        return
    from .core.settings_screen import start_in_window
    window = start_in_window(args.window)       # --window, or "Window" in Settings
    if args.game == "launchpad":
        from .launchpad.app import main as launchpad
        launchpad(window=window)
        return
    try:
        games.get(args.game)
    except KeyError:
        ap.error(f"no game called '{args.game}'")
    games.run(args.game, window=window)


if __name__ == "__main__":
    main(sys.argv[1:])
