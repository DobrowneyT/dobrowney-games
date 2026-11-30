# Credits

Dobrowney Games are original games. Their code, text, characters and drawings were made
for this project. It does not use anything from other games.

## Klondike Bound: history

The places, routes, dates and the real people in the stories (Sam Steele, Martha Black,
Jack London, Skookum Jim, Kate Carmack, Dawson Charlie, Chief Isaac, Belinda Mulrooney,
Soapy Smith) come from the public historical record of the Klondike Gold Rush. Game
numbers (prices, speeds, chances) are simplified for play.

## Art and sound

| File | Source | Licence |
| --- | --- | --- |
| `assets/klondike/icon.png`, `assets/launchpad/icon.png` | Drawn in code for these games | Same as the games |
| Map | Drawn in code from place coordinates | Same as the game |
| Font | DejaVu Serif, installed by the system (`fonts-dejavu-core`) | Bitstream Vera / public domain |
| `tests/core/data/tone.ogg` (test file, not in the games) | A 440 Hz tone made with ffmpeg's sine generator for these tests | Same as the games |

### Klondike Bound sounds (`assets/klondike/sounds/`)

Every sound is cut, mixed and levelled from the recordings below by
`tools/make_klondike_sounds.py` (which also says how to get the recordings). That
script also makes the water splashes and the steam hiss itself from noise ("made
here", same licence as the games). All the recordings are CC0 or public domain.

| File | Made from |
| --- | --- |
| `train_leave.ogg` | Whistle: A; chuffing: B |
| `train_arrive.ogg` | Whistle: A; steam hiss made here |
| `train.ogg` | B (loop) |
| `ship_leave.ogg`, `ship_arrive.ogg` | C |
| `steamer.ogg` | B slowed down (the engine), D (the water) |
| `riverboat_leave.ogg`, `riverboat_arrive.ogg` | E |
| `riverboat.ogg` | B slowed down, D, paddle splashes made here |
| `rowing.ogg` | D, oar creak from K1 (`creak1`), oar splashes made here |
| `walk.ogg` | K2 (`footstep_grass_000`–`004`), pack straps from K1 (`beltHandle1`, `2`) |
| `climb.ogg` | K1 (`footstep00`–`09`, `beltHandle1`, `2`) |
| `walk_snow.ogg` | K2 (`footstep_snow_000`–`004`), wind: F |
| `coins.ogg` | K1 (`handleCoins`) |
| `page.ogg` | K1 (`bookFlip2`) |
| `popup.ogg` | K3 (`maximize_009`) |

| | Recording | By | Licence |
| --- | --- | --- | --- |
| A | [Parovoz sound](https://commons.wikimedia.org/wiki/File:Parovoz_sound.ogg) (a steam locomotive whistle), Wikimedia Commons | Alex Alex Lep | Public domain |
| B | [Steam engine](https://commons.wikimedia.org/wiki/File:Steam_engine.ogg) (a narrow-gauge steam engine at Huntsville, Ontario, 2008), Wikimedia Commons, from pdsounds.org | aradlaw (David Lawrence) | Public domain |
| C | [Cruise ship Albatros ship horn](https://commons.wikimedia.org/wiki/File:Cruise_ship_Albatros_ship_horn.ogg), Wikimedia Commons | Tvabutzku1234 | CC0 |
| D | [Shallow small river with stony riverbed](https://commons.wikimedia.org/wiki/File:Shallow_small_river_with_stony_riverbed.ogg), Wikimedia Commons, from pdsounds.org | stephan | Public domain |
| E | [Blümlisalp Horn](https://commons.wikimedia.org/wiki/File:Bl%C3%BCmlisalp_Horn.ogg) (the paddle steamer Blümlisalp), Wikimedia Commons | Nachtbold | CC0 |
| F | [Howling wind](https://commons.wikimedia.org/wiki/File:Howling_wind.ogg), Wikimedia Commons | Tvabutzku1234 | CC0 |
| K1 | [RPG Audio](https://kenney.nl/assets/rpg-audio) | Kenney (kenney.nl) | CC0 |
| K2 | [Impact Sounds](https://kenney.nl/assets/impact-sounds) | Kenney (kenney.nl) | CC0 |
| K3 | [Interface Sounds](https://kenney.nl/assets/interface-sounds) | Kenney (kenney.nl) | CC0 |

Planned additions will be listed here with their source and licence before they are
committed: 1897–98 maps from the Library of Congress (public domain), period
photographs (public domain), public-domain music recordings.
