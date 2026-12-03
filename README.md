# Dobrowney Games

Original educational games for kids, and a launch pad that starts them. Python + Pygame,
made to run fully offline on an old Linux laptop.

| Game | | |
| --- | --- | --- |
| **Klondike Bound** | Winnipeg to the gold fields, 1897: choose your route north, keep a diary, collect stories, strike it rich (or not) | [design](docs/klondike-design.md) |

More are planned: [docs/ideas.md](docs/ideas.md) and the
[issues](https://github.com/DobrowneyT/dobrowney-games/issues).

## Play

```bash
python3 -m dobrowney              # the launch pad
python3 -m dobrowney klondike     # one game straight away
python3 -m dobrowney --list       # game ids
# add --window for a window instead of full screen
```

**Esc** always offers *Save and quit*; **F11** toggles full screen; **M** turns the
sound off and on (in every game). **Settings** (on the launch pad and in every game's Esc
menu) has the music and sound-effect volumes, large text, and full screen or window;
they're saved for every game. Saves go to
`~/.local/share/dobrowney-games/GAME/` (on Linux), never into the game folder.

## Downloads (Windows, macOS, Ubuntu)

Ready-to-run copies of the launch pad and every game, with nothing else to install, are on
the [Releases page](https://github.com/DobrowneyT/dobrowney-games/releases/latest):
a `.zip` for Windows, a `.zip` with the app for macOS (Apple chip or Intel), and a `.deb`
for Ubuntu 24.04 / Linux Mint 22 and newer. The release notes say how to open them the
first time (they aren't signed). They play offline; the launch pad only checks, once at
the start, whether a newer version is on that page.

Saves and settings go in each system's usual place: `~/.local/share/dobrowney-games`
(Linux), `%APPDATA%\dobrowney-games` (Windows), `~/Library/Application Support/dobrowney-games`
(macOS).

**Making a release** (the owner): tag a version and push the tag; GitHub Actions
(`.github/workflows/release.yml`) builds all of them with PyInstaller
(`packaging/dobrowney-games.spec`), runs each one's `--self-test`, and makes the Release.

```bash
git checkout main && git pull
git tag v1.0 && git push origin v1.0
```

## Install on the kids' laptop (kidgames)

[kidgames](https://github.com/DobrowneyT/kidnet) knows these games (kind `dobrowney`);
`kidgames.game` here tells it which packages they need, how to start them and which
games exist.

```bash
sudo kidgames install dobrowney    # the launch pad (and the shared download)
sudo kidgames install klondike     # each game can also get its own icon
kidgames test klondike
sudo kidgames publish dobrowney
sudo kidgames update dobrowney     # newest version of every Dobrowney game
```

Installed by kidgames, the launch pad also offers new versions itself: it asks kidgames
to check (by leaving a file in `/var/lib/kidgames/requests/`), and when there is one it
shows *New version: N changes. Update?* It never uses the network or runs anything as
root; kidgames does the update and the launch pad restarts.

Without kidgames: `sudo ./install.sh [--desktop USER]` installs to `/opt/dobrowney-games`.

## Develop

```bash
python3 -m venv .venv && .venv/bin/pip install pygame==2.5.2 pytest
.venv/bin/python -m pytest -q                              # everything, no display needed
.venv/bin/python -m dobrowney --window
.venv/bin/python -m dobrowney.games.klondike.autoplay      # Klondike balance check
```

```
dobrowney/
  __main__.py        python3 -m dobrowney [GAME]
  games/__init__.py  the list of games (GameInfo)
  core/              shared by every game: widgets (fonts, buttons, text), saves, assets,
                     audio (sound effects, loops, music), settings
  launchpad/         the game picker
  games/klondike/    one game: rules (no graphics) + ui/
assets/GAME/         images and sounds, one folder per game (CREDITS.md lists every file)
tests/GAME/          tests per game; tests/core, tests/launchpad
tools/               developer scripts, e.g. tools/make_klondike_sounds.py
packaging/           the downloads: PyInstaller spec, .deb script, release notes
```

Pygame 2.5.2 / Python 3.12 are the versions in Linux Mint 22 (Ubuntu 24.04), the target.
