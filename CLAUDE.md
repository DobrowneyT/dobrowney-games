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
                            saves.py (~/.local/share/dobrowney-games/GAME on Linux;
                            %APPDATA% on Windows, ~/Library/Application Support on
                            macOS), assets.py (repo, or the bundle's sys._MEIPASS),
                            audio.py (effects, loops, music, M = mute), settings.py
                            (~/.local/share/dobrowney-games/settings.json, all games),
                            settings_screen.py (the Settings panel: volumes, mute, text
                            size, full screen; opened from the launch pad and Esc menus),
                            hunting.py + hunt_scene.py, fishing.py + fish_scene.py (the
                            hunting and fishing mini-games: rules, and scenes drawn in code;
                            any trail game can use them), scenery.py (layers that
                            scroll for ever, rain/snow, day and night), panning.py +
                            pan_scene.py (panning for gold: swirl the pan with the mouse),
                            rapids.py + rapids_scene.py (steering a boat down rapids),
                            woodpile.py + stack_scene.py (stacking firewood against the clock),
                            serving.py + serve_scene.py (the busy hour: serving customers)
dobrowney/launchpad/app.py  the picker; runs each game as its own process (music, "New!"
                            badges, remembers the last game: launchpad/state.json)
dobrowney/launchpad/updates.py  offers new versions via kidgames' files in
                            /var/lib/kidgames (DOBROWNEY_UPDATE_DIR in tests)
dobrowney/launchpad/releases.py a downloaded copy only: asks GitHub for the latest
                            release once, in the background, silent on any failure
dobrowney/version.py        TAG (from _release.py, written by the release build only)
dobrowney/selftest.py       --self-test FILE: checks a build (games, assets, sound, font,
                            starting a copy of itself); CI runs it on every download
dobrowney/games/klondike/   world, people, events, engine, state, autoplay (rules) + ui/
assets/GAME/                icon.png, sounds/*.ogg, music/*.ogg, maps/*.jpg,
                            scenes/*.jpg; assets/launchpad/icon.png
tools/                      developer scripts (not run by the games): building the sounds,
                            music and old-map pictures from their public-domain sources
tests/GAME/, tests/core/, tests/launchpad/, tests/test_registry.py
kidgames.game               packages=, run=, games= for kidgames (kept in sync by a test)
install.sh                  standalone install to /opt/dobrowney-games (non-kidgames)
packaging/                  the downloads (#40): dobrowney-games.spec (PyInstaller, one
                            folder; macOS .app), build-deb.sh, release-notes.md;
                            .github/workflows/release.yml builds them on a v* tag
docs/klondike-design.md     Klondike's design + flowchart; docs/ideas.md: future games
```

**Adding a game:** `dobrowney/games/<id>/__init__.py` with `main(window: bool)`, an entry
in `GAMES`, `assets/<id>/icon.png`, `tests/<id>/`, and `<id>` on the `games=` line of
`kidgames.game` (`tests/test_registry.py` checks all of this). Ids are kidgames short
names: lowercase letters, digits, `-`.

**Downloads (#40):** a version tag builds Windows (.zip), macOS (Apple and Intel .app in a
.zip) and a .deb with PyInstaller (a build tool only, not a game dependency) and makes a
GitHub Release. The frozen launch pad starts games as `<its executable> GAME`. The games
must not use the network; only `launchpad/releases.py` does, and only in a frozen build
with a TAG. Fonts: DejaVu Serif on Linux, Georgia/Times on Windows and macOS
(`widgets.SERIFS`); don't bundle fonts that aren't CC0/public domain.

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

Playable start to finish, starting in Winnipeg on 20 July 1897 (#38: the week the
*Excelsior* and *Portland* brought the news; `world.START_DATE`; `Game.started` reads the
diary's first page, so older saves that began on 2 August still count right): six routes from Winnipeg to Dawson (Skagway/White Pass,
Dyea/Chilkoot, Stikine, Ashcroft Trail, Edmonton overland, Mackenzie), seasons and ice,
relaying loads, the Mounties' year of food (summit trader), rapids choice, winter
cabins, hunting/resting on the trail, 32 people with stories (6 real, kept to the
historical record), diary with the player's own lines + text export, Easter eggs (Soapy
Smith's fake telegraph, the cat raft, a stray dog, northern lights), Dawson endings
(mine / wages / business) and score. Sounds (`sounds.py` picks them, `core/audio.py`
plays them): train whistles leaving and arriving, ship and riverboat horns, a loop
while travelling (train, steamer, paddles, oars, footsteps, snow and wind), coins,
diary pages, pop-ups; M mutes. Music by region (`sounds.music_for`): title, prairie,
coast, passes, river, winter, Dawson, ending; public-domain recordings, fading between.
Travellers can die (owner's choice, #15): a gentle graveside pop-up (`ui/grave.py`,
drawn in code) with their name on a stone and the player's own words; graves are
saved and marked on the map.
The journey map (#10) shows a close-up of the region the party is in (`regions.py`:
prairie, coast, yukon, north, overland, or the whole journey) over two 1897 maps
(Stanford's, the Century Atlas) warped to the game's places by
`tools/make_klondike_maps.py`.
Hunting yourself (#6): "Hunt and fish" offers the mini-game (bullets: a store item, 20 per
traveller to start; 100 lb carried back per healthy traveller; animals by habitat and
season, `engine.hunt_habitat`) or the quick day of hunting. Fishing yourself (#7): cast, strike, reel with tension; fish
by basin, lake/river and season (`engine.fish_setup`), ice fishing in winter.
`ui/hunt.py` hosts both trips.
People speak (#12): each person's own words (`people.py` `says`, shown and spoken on
the Talk screen) and the quoted lines in pop-ups (`voices.LINES`), made with Piper
(public-domain/CC0 voices only, `voices.ALLOWED`) by `tools/make_klondike_voices.py`;
a test fails until changed words have new clips.
Portraits (#4): old photographs (and one painting) in the map's sepia, for the 32 people,
the cat man and 24 party faces (4 per gender and age group, `portraits.PER_SET`, chosen with
< > on the names screen); `portraits.py`, `ui/pictures.py`, built by
`tools/make_klondike_portraits.py` from `tools/klondike_portraits.json` (sources: download
the Commons files named there). Marie Lavallée is an 1886 Topley Studio portrait of a Métis
woman (LAC). Looks (#43): `--look sepia|painted|pixel` (`LOOK` = the game's, sepia for now)
and `--compare DIR` (every look + compare.html); the owner is choosing.
Variety (#39): each day's distance (±25% on foot and by boat), health (±2), meat per
animal, boat building (8-12 days), portages, store prices (±10%, not Winnipeg) and Dawson
wages vary; departures show "4 to 6 days"; all from the seeded rng.
Rapids (#8): "Run the rapids: steer the boat yourself" at Miles Canyon (canyon walls, a
whirlpool, then White Horse's waves) and Five Finger Rapids (four rock islands: only the
right-hand channel is safe): `core/rapids.py` rules, `ui/rapids.py`; knocks lose food
(`engine.rapids_outcome`), 4 wreck the boat (a riverman: 5, and steers better). Pilot,
portage and the quick run stay.
Travellers (#31): the names screen gives each traveller a profession (`professions.py`:
ten, each a party-wide perk that doesn't stack: carpenter, doctor, hunter, packer, cook,
riverman, prospector, shopkeeper, banker, reporter), age, gender (the picture follows),
hometown, and "Make for me". Savings depend on profession and age
(`professions.start_money`). Perks are checked with `professions.has(g, key)` in
engine/goldfields. Six invented companions wait in towns (Talk to people: they speak,
ask for money or food to join, and can be left in a town later; `engine.recruit/part`).
Gold claim (#35): "Work a gold claim" in Dawson opens the creeks (`goldfields.py` rules,
`ui/goldfields.py`): a map of Bonanza, Eldorado, Bear, Hunker, Sulphur and Dominion cut
into numbered claims (the bottoms staked, real first owners on Discovery; open: far up
the creeks and the benches). Hidden pay streaks (seeded per game, `Game.mine["seed"]`);
test holes panned yourself (`core/pan_scene.py`) or a quick test; stake one claim each
($15); a 12-week season (dig, sluice box, wash, town, rest, helpers; floods, nuggets,
offers to buy). Balance: `autoplay.mine_step`; a careful miner beats wages, a careless one
doesn't (`tests/klondike/test_goldfields.py`).
Travel scenes (#5): while travelling, a moving picture takes the map's place
(`ui/travelscene.py`, drawn in code): the train, the steamer, the sternwheeler, rowing,
walking with packs, horses and the dog, climbing the pass, and a cabin with smoke while
iced in; parallax, day and night, the day's rain or snow (`Game.weather`). It moves while
the travel sounds play. "Show the map" swaps back (remembered as `app.prefer_map`).
Cut-scenes (#11): six short (14-17 s), unskippable moving pictures: leaving Winnipeg,
into the Rockies, Skagway, the Golden Stairs, Lake Bennett, Dawson. Old photographs pan
in a frame with the narrator's words spoken (Piper, `voices.LINES["scene_<key>"]`) and
printed. `cutscenes.py` says when each is due (once per game, `Game.scenes`) and what
shows when; `ui/cutscene.py` plays it before that move's pop-ups (`app.after_turn`);
pictures are saved at display size by `tools/make_klondike_scenes.py`, so nothing scales.
The train west (#9): stops at Brandon, Regina and Medicine Hat on the way to Calgary
(places on the map, a day apart; an old save on the old Winnipeg-Calgary leg is moved onto
the right new leg in `state.py`). `train.py`: on board once per leg (`on_board`), the
conductor's ticket check, sights from the window, and a con man on the last stretch (saying
no is safe; buying: a reporter or older traveller may spot it, the conductor may stop him
if the party talked to him at Brandon, else he takes $40 and maybe a kit); at Regina a $1
guidebook quiz (good advice or nonsense, `Game.guide`). People at each stop speak; Clara
Holt, a reporter, waits at Regina as a companion.
Wages (#36): "Work for wages" in Dawson is a 12-week season (`wages.py`, `ui/wages.py`): a job
each week (shovel, firewood, freight, cabins, a week in town, rest), Dawson's weekly bill
(rent, and food once the party's own runs out: `dawson.bill`) out of the pay, a pay book on
screen. Firewood can be stacked yourself (`core/woodpile.py` rules, `core/stack_scene.py`).
`dawson.py` holds what the Dawson paths share (Report, Refused, health, the bill, the town
sights: Swiftwater Bill's eggs, the cat man, ...; also on the claim's town weeks).
`autoplay.wages_step` plays it; wages stay steady and below a careful miner.
Business (#37): "Open a business" offers a bakery, laundry, general store, roadhouse or
newspaper (`business.py`, `ui/business.py`), 12 weeks: set the price, buy stock (a store only
from steamboats), open (or serve the busy hour yourself: `core/serving.py` rules,
`core/serve_scene.py`, five looks), close a week, or close for good and work for wages.
Customers fall with the square of the price; the week's news says sold out / too dear / out
of stock. The bank lends what's short to set up. `autoplay.business_step` (careful) beats
wages and a careless one (`tests/klondike/test_business.py`). All three Dawson paths are
playable (#13 done).
The party is 2 to 5 travellers (#16); starting money is $150 + $350 each
(`world.start_money`), and the autoplayer (`autoplay.py 100 PARTY`) wins every route at every size. `autoplay.py` plays every route; a careful robot
wins all of them with arrival dates close to history.

Playtester feedback (first session): liked it; wants music, sound effects (train
whistle leaving and arriving), pictures of people, animation; "too much text". Owner
wants mini-games (side-scrolling hunting with small and big game, fishing by casting
and reeling with the mouse, river rapids), short unskippable cut-scenes between places,
spoken dialogue. All of this is in the issues.

## Issue labels

Workflow labels (every open issue has exactly one):

- `triage`: not fully specified yet. Don't start it; the open questions are listed below.
  When the owner answers, update the issue body, swap the label to `ready-for-agent`, and
  remove the question from this file.
- `ready-for-agent`: fully specified; pick these up (lowest number in the milestone order
  below first).
- `owner-action`: a hands-on step for the owner on a real machine; write the commands.

Topic labels: `game:klondike`, `launchpad`, `core`, `mini-game`, `new-game`, `feature`,
`bug`, `art-sound`, `playtester`, `question`.

## Waiting on the owner (`triage` issues, 2026-12-03)

Ask these when the owner is around; don't guess.

- **#43 portrait look**: sepia (as now), painted (hand-tinted) or pixel? The owner has
  the comparison page. When they pick: set `LOOK` in the tool, rebuild into
  `assets/klondike/portraits/`, say how they were made in CREDITS.md, close #43.
- **#18–#24 new games**: each needs a one-page design (`docs/<id>-design.md`: goal,
  what the kid learns, main screens, the first playable slice) agreed with the owner before
  code. Ask which game comes next.

## Next tasks, in order

See the issues (milestone order): next game.
Nothing else is ready: #43 waits for the owner's pick of a look.
