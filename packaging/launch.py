"""Where the downloaded executable starts (PyInstaller, #40): the same as
`python3 -m dobrowney [GAME] [--window]`. The launch pad starts each game by running this
executable again with the game's id."""
import sys

from dobrowney.__main__ import main

if __name__ == "__main__":
    # old macOS versions add "-psn_..." when a program is opened from the Finder
    main([a for a in sys.argv[1:] if not a.startswith("-psn")])
