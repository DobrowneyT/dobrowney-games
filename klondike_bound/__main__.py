"""Start the game:  python3 -m klondike_bound [--window]"""
from __future__ import annotations

import argparse
import os
import sys


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="klondike-bound", description="Klondike Bound")
    ap.add_argument("--window", action="store_true", help="play in a window, not full screen")
    args = ap.parse_args(argv)
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    from .ui.app import App
    App(fullscreen=not args.window).run()


if __name__ == "__main__":
    main(sys.argv[1:])
