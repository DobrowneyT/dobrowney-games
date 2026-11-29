# Klondike Bound

An educational trail game set in the 1897–98 Klondike Gold Rush. Leave Winnipeg with
your party, choose your way north (the White Pass or Chilkoot from Skagway, the
all-Canadian Ashcroft Trail or Stikine River, or the long routes from Edmonton), keep a
diary, collect the stories of the people you meet, and try to strike it rich in Dawson
City (or die trying).

Python + Pygame. Runs fully offline on old hardware (made for a 2010 laptop with Linux
Mint).

- Design and flowchart: [docs/design.md](docs/design.md)
- Art, sound and sources: [CREDITS.md](CREDITS.md)

## Install with kidgames (the kid's laptop)

It's in the [kidgames](https://github.com/DobrowneyT/kidnet/tree/main/games) catalog as
`klondike` (kind `git`; `kidgames.game` here says what it needs and how to start it):

```bash
sudo kidgames install klondike    # download, install python3-pygame
kidgames test klondike            # try it (as yourself)
sudo kidgames publish klondike    # icon on the kid's desktop
sudo kidgames update klondike     # later: get the newest version
```

## Install on its own (Linux Mint / Ubuntu)

```bash
git clone https://github.com/DobrowneyT/klondike-bound.git
cd klondike-bound
sudo ./install.sh --desktop NAME     # --desktop USER is optional: adds a desktop icon
```

This installs `python3-pygame` from the distribution, copies the game to
`/opt/klondike-bound`, and adds a **Klondike Bound** entry to the Games menu. To update:
`git pull && sudo ./install.sh`.

Play: the menu entry or desktop icon (full screen), or `klondike-bound --window`.

- **Esc** opens the menu (Save and quit). **F11** switches between full screen and a window.
- The game saves itself after every move, to `~/.local/share/klondike-bound/save.json`.
- "Save diary as a text file" writes `~/Klondike Bound diary - NAME.txt`.

## Develop

```bash
python3 -m venv .venv && .venv/bin/pip install pygame==2.5.2 pytest
.venv/bin/python -m pytest -q                # rules, save files, every route, the screens
.venv/bin/python -m klondike_bound --window  # play
.venv/bin/python -m klondike_bound.autoplay  # balance check: a robot plays every route 200 times
```

The game logic (`world.py`, `engine.py`, `events.py`, `people.py`, `state.py`) has no
graphics and is tested on its own; `ui/` draws it. The tests drive the real screens with
SDL's dummy video driver, so they need no display.

Pygame 2.5.2 is the version in Ubuntu 24.04 (Linux Mint 22), the target.
