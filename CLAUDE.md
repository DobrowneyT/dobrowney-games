# Dobrowney Games: handoff for coding agents

Read this first. Original educational games for a family's kids, plus a launch pad that
starts them. Python + Pygame, fully offline, made for an old Linux laptop.

## Rules (keep these)

- **Original games only.** Genres and mechanics like classic games are fine (trail
  journeys, city builders, life sims, tycoon games); copies are not. Never reuse another
  game's name, characters, story text, art, music, levels or look, even renamed and even
  privately. Nothing from MECC or any other publisher's games goes in this repo.
- **Assets** are made for this project, public domain or CC0. Every file in `assets/` is
  listed in `CREDITS.md` with its source and licence *in the same commit*. No Google
  Maps / Google Earth imagery (their terms forbid it); for maps use public-domain sources
  (Library of Congress maps, NASA/USGS imagery, Natural Earth).
- **Offline.** Nothing may need the internet while playing. Ship assets in the repo.
- **Public repo.** No names, photos or details of the family or children, no addresses,
  no secrets. Playtesters are "the playtester" in issues and commits.
- **Kid-friendly**: Esc always offers *Save and quit*; the game saves itself after every
  move; nothing scary without a gentle framing; text a young reader can follow.
- **Target**: Linux Mint 22 (Ubuntu 24.04), Python 3.12, **Pygame 2.5.2 from apt**
  (`python3-pygame`); no other Python dependencies unless they are Ubuntu 24.04 apt
  packages (add them to `kidgames.game` `packages=`). Hardware: 2010 laptop, Intel
  Ironlake graphics (OpenGL 2.1), 1366x768 screen; games draw a 1280x720 surface with
  `pygame.SCALED`. Keep it light: no shaders, no huge images, no per-frame scaling of
  big surfaces.
- **Tests with everything.** Game rules live in plain Python (no pygame) and get unit
  tests; screens are tested with SDL's dummy video driver by clicking real buttons
  (see `tests/klondike/test_ui.py`). Run the full suite before every commit.

## Working with the owner

- Explicit, step-by-step instructions, saying which **machine** and **account** each
  command runs on, with the expected output.
- Unit tests in everything; commit at staged points; when a piece is done and tested,
  merge to `main` and push, then give the commands to try it.
- Track features and bugs as GitHub issues in this repo (labels below). Close issues
  from commits ("Fixes #12").
- Commits are signed automatically by the owner's git config; keep it that way.

## Layout

```
dobrowney/__main__.py       python3 -m dobrowney [GAME] [--window] [--list]
dobrowney/games/__init__.py GAMES: id, title, tagline, ages, subjects (the registry)
dobrowney/core/             shared: widgets.py (colours, fonts, Button, TextField, text),
                            saves.py (~/.local/share/dobrowney-games/GAME), assets.py
dobrowney/launchpad/app.py  the picker; runs each game as its own process
dobrowney/games/klondike/   world, people, events, engine, state, autoplay (rules) + ui/
assets/GAME/                icon.png (+ images, sounds); assets/launchpad/icon.png
tests/GAME/, tests/core/, tests/launchpad/, tests/test_registry.py
kidgames.game               packages=, run=, games= for kidgames (kept in sync by a test)
install.sh                  standalone install to /opt/dobrowney-games (non-kidgames)
docs/klondike-design.md     Klondike's design + flowchart; docs/ideas.md: future games
```

**Adding a game:** `dobrowney/games/<id>/__init__.py` with `main(window: bool)`, an entry
in `GAMES`, `assets/<id>/icon.png`, `tests/<id>/`, and `<id>` on the `games=` line of
`kidgames.game` (`tests/test_registry.py` checks all of this). Ids are kidgames short
names: lowercase letters, digits, `-`.

When something is useful to more than one game (sound player, dialogue box, mini-games,
map drawing), move it into `core/` with its tests.

## How it reaches the laptop

The kids' laptop installs games with `kidgames`, which lives in a separate private repo
(kidnet, `games/bin/kidgames`); that repo's own agent conversation handles kidgames.
Kind `dobrowney`: kidgames clones this repo once into `/opt/dos/dobrowney/src`, installs
the apt `packages=`, and writes `/opt/dos/games/<id>/play` per installed game
(`python3 -m dobrowney <id>`). The launch pad (`dobrowney`) gets
`DOBROWNEY_PLAY_DIR=/opt/dos/games`, so it starts games through those scripts and the
family's play-time tracking credits the right game. The owner updates with
`sudo kidgames update dobrowney` on the laptop (on the admin account). Nothing is
auto-deployed.

Commands on the laptop (machine: the kids' laptop; account: the admin account; terminal):

```bash
sudo kidgames update dobrowney     # after pushing to main
kidgames test klondike             # try it as the admin
```

## Klondike Bound: state (2026-11-29)

Playable start to finish: six routes from Winnipeg to Dawson (Skagway/White Pass,
Dyea/Chilkoot, Stikine, Ashcroft Trail, Edmonton overland, Mackenzie), seasons and ice,
relaying loads, the Mounties' year of food (summit trader), rapids choice, winter
cabins, hunting/resting on the trail, 33 people with stories (7 real, kept to the
historical record), diary with the player's own lines + text export, Easter eggs (Soapy
Smith's fake telegraph, the cat raft, a stray dog, northern lights), Dawson endings
(mine / wages / business) and score. `autoplay.py` plays every route; a careful robot
wins all of them with arrival dates close to history.

Playtester feedback (first session): liked it; wants music, sound effects (train
whistle leaving and arriving), pictures of people, animation; "too much text". Owner
wants mini-games (side-scrolling hunting with small and big game, fishing by casting
and reeling with the mouse, river rapids), short unskippable cut-scenes between places,
spoken dialogue. All of this is in the issues.

Open questions for the owner: can party members die (now: yes, "buried beside the
trail") or should they "go home sick"? Should the player choose the party size?

## Issue labels

`game:klondike`, `launchpad`, `core`, `new-game`, `feature`, `bug`, `art-sound`,
`playtester`, `question`.

## Next tasks, in order

See the issues (milestone order): sound + music (core audio, train whistle) → portraits
and simple animation → hunting mini-game → fishing → rapids → train interactions →
paper map from Library of Congress maps → cut-scenes → voices → next game.
